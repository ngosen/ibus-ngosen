# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""What each app has of its own, read from the files the engine keeps as the engine reads them,
and taking one thing off. The engine reads each file again when it changes."""

import os
from dataclasses import dataclass, field

from . import emoji_words, ini, store

MODE = "mode"
LANGUAGE = "language"
EMOJI = "emoji"
TEENCODE = "teencode"
SUGGEST = "suggest"
VIM = "vim"
LATEX = "latex"
ORDER = (MODE, LANGUAGE, EMOJI, TEENCODE, SUGGEST, VIM, LATEX)

VIM_APPS_HEADER = "# Apps where Ngó Sen follows Vim's normal-mode keys, one per line"
MODES_HEADER = "# The typing mode picked for each app: 0 = Off, 2 = Sen, 5 = Preedit\n"
SWITCHES = "Switches"
FILES = {
    MODE: "ngosen-app-rules.conf",
    LANGUAGE: "ngosen-app-switch.conf",
    EMOJI: "ngosen-emoji-apps.conf",
    TEENCODE: "ngosen-teencode-apps.conf",
    SUGGEST: "ngosen-suggest-apps.conf",
    VIM: "ngosen-vim-apps.conf",
    LATEX: "ngosen-latex-apps.conf",
}
LIST_HEADERS = {
    EMOJI: emoji_words.ON_APPS_HEADER,
    TEENCODE: emoji_words.TEENCODE_APPS_HEADER,
    SUGGEST: emoji_words.SUGGEST_APPS_HEADER,
    VIM: VIM_APPS_HEADER,
    LATEX: emoji_words.LATEX_APPS_HEADER,
}


@dataclass
class App:
    name: str
    # Per table, what the engine takes for the app: a mode, True for Vietnamese, or True for on.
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
    return emoji_words.app_name(app)


def modes(text):
    found = {}
    for line in ini.lines(text or ""):
        app = _app_of_line(line)
        mode = mode_of(line.partition("=")[2].strip())
        if app and mode:
            found[app] = mode
    return found


def switches(text):
    sections = ini.parse(text or "")[1]
    found = {}
    # The engine stops at the first missing index, as fcitx5 does.
    index = 0
    while (values := sections.get(f"{SWITCHES}/{index}")) is not None:
        app = emoji_words.app_name(values.get("App", ""))
        if app and values.get("Vietnamese") in ("True", "False"):
            found[app] = values["Vietnamese"] == "True"
        index += 1
    return found


def switches_text(found):
    """As the engine writes the file."""
    sections = "".join(
        f"[{SWITCHES}/{i}]\nApp={ini.escape(app)}\nVietnamese={value}\n\n"
        for i, (app, value) in enumerate((app, str(on)) for app, on in sorted(found.items()))
    )
    return f"[{SWITCHES}]\n{sections}"


def _path(folder, table):
    return os.path.join(folder, FILES[table])


def _values(table, text):
    if table == MODE:
        return modes(text)
    if table == LANGUAGE:
        return switches(text)
    return dict.fromkeys(emoji_words.parse_apps(text), True)


def read(folder):
    """The apps with something of their own, by name. Raises OSError when a file cannot be read,
    so nothing is ever written from a list taken for empty."""
    apps = {}
    for table in ORDER:
        for name, value in _values(table, store.read_text(_path(folder, table))).items():
            apps.setdefault(name, App(name)).values[table] = value
    return sorted(apps.values(), key=lambda app: app.name.casefold())


def remove(folder, table, name):
    """Takes the app off one file, from what the file holds now. Returns None when it was not
    there, else undo(): True when put back, "kept" when the keyboard set the app again since.
    Raises OSError."""
    path = _path(folder, table)
    text = store.read_text(path)
    values = _values(table, text)
    if name not in values:
        return None
    if table == MODE:
        lines = ini.lines(text or "")
        gone = [line + "\n" for line in lines if _app_of_line(line) == name]
        kept = "".join(line + "\n" for line in lines if _app_of_line(line) != name)
        store.write_text(path, kept or MODES_HEADER)
    elif table == LANGUAGE:
        store.write_text(path, switches_text({a: v for a, v in values.items() if a != name}))
    else:
        apps = [app for app in values if app != name]
        store.write_text(path, emoji_words.apps_text(apps, LIST_HEADERS[table]))
    value = values[name]
    mode_path = _path(folder, MODE)
    mode = modes(store.read_text(mode_path)).get(name)

    def undo():
        now = store.read_text(path)
        if name in _values(table, now):
            return "kept"
        # A mode picked from the menu since also forgot the language; it wins over Undo.
        if table == LANGUAGE and modes(store.read_text(mode_path)).get(name) != mode:
            return "kept"
        if table == MODE:
            now = now or MODES_HEADER
            store.write_text(path, now + ("" if now.endswith("\n") else "\n") + "".join(gone))
        elif table == LANGUAGE:
            store.write_text(path, switches_text({**switches(now), name: value}))
        else:
            apps = emoji_words.parse_apps(now) + [name]
            store.write_text(path, emoji_words.apps_text(apps, LIST_HEADERS[table]))
        return True

    return undo
