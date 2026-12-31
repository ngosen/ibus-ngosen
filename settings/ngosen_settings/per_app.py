# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""What each app has of its own, read from the files the engine keeps as the engine reads them,
and changing it. The engine reads each file again when it changes."""

import os
from dataclasses import dataclass, field

from . import app_lists, ini, store

MODE = "mode"
METHOD = "method"
CHARSET = "charset"
LANGUAGE = "language"
TEENCODE = "teencode"
VIM = "vim"
LATEX = "latex"
ORDER = (MODE, METHOD, CHARSET, LANGUAGE, TEENCODE, VIM, LATEX)

VIM_APPS_HEADER = "# Apps where Ngó Sen follows Vim's normal-mode keys, one per line"
MODES_HEADER = "# The typing mode picked for each app: 0 = Off, 2 = Sen, 5 = Preedit\n"
# As the engine writes them.
MODE_NUMBERS = {"Sen": "2", "Preedit": "5", "Off": "0"}
SWITCHES = "Switches"
CHOICES = "Apps"
FILES = {
    MODE: "ngosen-app-rules.conf",
    METHOD: "ngosen-input-method-apps.conf",
    CHARSET: "ngosen-charset-apps.conf",
    LANGUAGE: "ngosen-app-switch.conf",
    TEENCODE: "ngosen-teencode-apps.conf",
    VIM: "ngosen-vim-apps.conf",
    LATEX: "ngosen-latex-apps.conf",
}
LIST_HEADERS = {
    TEENCODE: app_lists.TEENCODE_APPS_HEADER,
    VIM: VIM_APPS_HEADER,
    LATEX: app_lists.LATEX_APPS_HEADER,
}


@dataclass
class App:
    name: str
    # Per table, what the engine takes for the app: a mode, an input method, a charset, True for
    # Vietnamese, or True for on.
    values: dict = field(default_factory=dict)


def mode_of(number):
    """The mode the engine reads from a rule's number, or None for one it skips."""
    if not (number.isascii() and number.isdigit() and len(number) <= 2):
        return None
    number = int(number)
    if number == 5:
        return "Preedit"
    if number == 0:
        return "Off"
    return "Sen" if number in (1, 2, 3, 4, 6, 8) else None


def _app_of_line(line):
    app, equals, _mode = line.partition("=")
    if not line or line.startswith("#") or not equals:
        return ""
    return app_lists.app_name(app)


def modes(text):
    found = {}
    for line in ini.lines(text or ""):
        app = _app_of_line(line)
        mode = mode_of(line.partition("=")[2].strip())
        if app and mode:
            found[app] = mode
    return found


def _rows(text, name):
    """The rows of an fcitx5 list by app; the engine stops at the first missing index too."""
    sections = ini.parse(text or "")[1]
    index = 0
    while (row := sections.get(f"{name}/{index}")) is not None:
        app = app_lists.app_name(row.get("App", ""))
        if app:
            yield app, row
        index += 1


def _rows_text(name, key, found):
    rows = "".join(
        f"[{name}/{i}]\nApp={ini.escape(app)}\n{key}={ini.escape(str(value))}\n\n"
        for i, (app, value) in enumerate(sorted(found.items()))
    )
    return f"[{name}]\n{rows}"


def switches(text):
    return {
        app: row["Vietnamese"] == "True"
        for app, row in _rows(text, SWITCHES)
        if row.get("Vietnamese") in ("True", "False")
    }


def switches_text(found):
    """As the engine writes the file."""
    return _rows_text(SWITCHES, "Vietnamese", found)


def choices(text):
    """The input method or charset of each app, a name the engine does not know included."""
    return {app: row["Value"] for app, row in _rows(text, CHOICES) if "Value" in row}


def choices_text(found):
    """As the fcitx5 edition writes the file."""
    return _rows_text(CHOICES, "Value", found)


def _path(folder, table):
    return os.path.join(folder, FILES[table])


def _values(table, text):
    if table == MODE:
        return modes(text)
    if table == LANGUAGE:
        return switches(text)
    if table in (METHOD, CHARSET):
        return choices(text)
    return dict.fromkeys(app_lists.parse_apps(text), True)


def read(folder):
    """The apps with something of their own, by name. Raises OSError when a file cannot be read,
    so nothing is ever written from a list taken for empty."""
    apps = {}
    for table in ORDER:
        for name, value in _values(table, store.read_text(_path(folder, table))).items():
            apps.setdefault(name, App(name)).values[table] = value
    return sorted(apps.values(), key=lambda app: app.name.casefold())


def _write(path, table, text, name, value, lines=()):
    """Writes text's table with name holding value, or without it for None. lines are the mode
    lines to put back, which may hold a number the engine reads as Sen but no longer writes."""
    if table == MODE:
        kept = [line for line in ini.lines(text or MODES_HEADER) if _app_of_line(line) != name]
        if value is not None:
            kept += lines or [f"{name}={MODE_NUMBERS[value]}"]
        store.write_text(path, "".join(line + "\n" for line in kept) or MODES_HEADER)
        return
    values = _values(table, text)
    values.pop(name, None)
    if value is not None:
        values[name] = value
    if table == LANGUAGE:
        store.write_text(path, switches_text(values))
    elif table in (METHOD, CHARSET):
        store.write_text(path, choices_text(values))
    else:
        store.write_text(path, app_lists.apps_text(values, LIST_HEADERS[table]))


def put(folder, table, name, value):
    """Gives the app a value on one table, or takes it off for None, from what the file holds now.
    Returns None when there is nothing to change, else undo(): True when put back, "kept" when the
    keyboard set the app again since. Raises OSError."""
    path = _path(folder, table)
    text = store.read_text(path)
    before = _values(table, text).get(name)
    if before == value:
        return None
    lines = [line for line in ini.lines(text or "") if _app_of_line(line) == name]
    _write(path, table, text, name, value)
    mode_path = _path(folder, MODE)
    mode = modes(store.read_text(mode_path)).get(name)

    def undo():
        now = store.read_text(path)
        if _values(table, now).get(name) != value:
            return "kept"
        # A mode picked from the menu since also forgot the language; it wins over Undo.
        if table == LANGUAGE and modes(store.read_text(mode_path)).get(name) != mode:
            return "kept"
        _write(path, table, now, name, before, lines)
        return True

    return undo


def remove(folder, table, name):
    return put(folder, table, name, None)


def change(folder, name, values):
    """Puts several values of one app, {table: value or None}, all of them or none. Returns undo(),
    as put() does, or None when nothing changed. Raises OSError."""
    undos = []
    try:
        for table, value in values.items():
            undo = put(folder, table, name, value)
            if undo is not None:
                undos.append(undo)
    except OSError:
        _take_back(undos)
        raise
    return (lambda: _take_back(undos)) if undos else None


def _take_back(undos):
    kept = False
    # The last first: a language comes back only over the mode it was forgotten for. One that fails
    # stays in the list, so another try continues there.
    while undos:
        kept = undos[-1]() == "kept" or kept
        undos.pop()
    return "kept" if kept else True
