# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""Reads and writes ~/.config/ngosen; the engine sees each write and reloads."""

import os
import subprocess
import tempfile

from . import app_lists, ini

MACRO_LIST = "Macro"
KEYMAP_LIST = "CustomKeymap"


def config_dir():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, "ngosen")


def read_text(path):
    try:
        with open(path, encoding="utf-8", errors="surrogateescape", newline="") as f:
            return f.read()
    except FileNotFoundError:
        return None


def write_text(path, text):
    """Writes through a temporary file, so the engine never reads half a file."""
    folder = os.path.dirname(path)
    os.makedirs(folder, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=folder, prefix=os.path.basename(path) + ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
    except BaseException:
        os.unlink(temp)
        raise


def restore_text(path, text):
    if text is not None:
        write_text(path, text)
    elif os.path.exists(path):
        os.unlink(path)


class Engine:
    """Asks the engine, so the window shows the defaults and names the engine types with."""

    def __init__(self, program):
        self.program = program

    def _run(self, command):
        result = subprocess.run(
            [self.program, command], capture_output=True, text=True, check=True, timeout=10
        )
        return result.stdout

    def settings(self):
        return ini.parse(self._run("--print-settings"))[0]

    def default_settings(self):
        return ini.parse(self._run("--print-default-settings"))[0]

    def input_methods(self):
        return self._run("--list-input-methods").splitlines()

    def charsets(self):
        return self._run("--list-charsets").splitlines()

    def convert_text(self, text, source, target, case, strip):
        """The text as the convert key would leave it; None for a charset the engine does not know."""
        args = [self.program, "--convert-text", source, target, str(case), str(strip)]
        result = subprocess.run(args, input=text, capture_output=True, text=True, timeout=10)
        return result.stdout if result.returncode == 0 else None

    def dictionary_paths(self):
        """The user's word list and the one that comes with the package."""
        paths = self._run("--print-dictionary-paths").split("\n")[:-1]
        if len(paths) != 2:
            # An older engine starts instead of answering.
            raise subprocess.SubprocessError("the engine did not print the dictionary paths")
        return paths[0], paths[1]

    def usable_toggle_keys(self, keys):
        """The keys the engine can switch with, out of keys in the fcitx5 format."""
        result = subprocess.run(
            [self.program, "--usable-toggle-keys", *keys],
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        )
        return set(result.stdout.split("\n")[:-1]) & set(keys)


# The typing a macro expands in; a row without a scope has the first.
SCOPES = ("Both", "Vietnamese", "English")
SYMBOLS_SCOPED = "SymbolMacrosScoped"


def read_scopes(sections):
    """The scope of each macro that has one, by its key."""
    scopes = {}
    for name, row in sections.items():
        if name.startswith(MACRO_LIST + "/") and row.get("Scope") in SCOPES[1:]:
            scopes[row.get("Key", "")] = row["Scope"]
    return scopes


def macro_text(macros, scopes):
    rows = []
    for i, (key, value) in enumerate(macros):
        scope = scopes.get(key)
        limit = f"Scope={scope}\n" if scope else ""
        rows.append(
            f"[{MACRO_LIST}/{i}]\nKey={ini.escape(key)}\nValue={ini.escape(value)}\n{limit}\n"
        )
    return "".join(rows)


def read_words(path):
    text = read_text(path)
    return [w for w in (line.strip() for line in (text or "").split("\n")) if w]


class Store:
    """The settings, the macro list, the keymap, the dictionary and the app lists, with one step
    of undo."""

    def __init__(self, engine, folder=None):
        self.folder = folder or config_dir()
        self.settings_file = os.path.join(self.folder, "ngosen.conf")
        self.macro_file = os.path.join(self.folder, "ngosen-macro-table.conf")
        self.values = engine.settings()
        macro_rows = ini.parse(read_text(self.macro_file) or "")[1]
        self.macros = ini.read_list(macro_rows, MACRO_LIST)
        self.macro_scopes = read_scopes(macro_rows)
        self.dictionary_file, self.bundled_dictionary = engine.dictionary_paths()
        own = os.path.exists(self.dictionary_file)
        self.words = read_words(self.dictionary_file if own else self.bundled_dictionary)
        self.keymap_file = os.path.join(self.folder, "ngosen-custom-keymap.conf")
        self.keymap = ini.read_list(ini.parse(read_text(self.keymap_file) or "")[1], KEYMAP_LIST)
        self.teencode_apps_file = os.path.join(self.folder, "ngosen-teencode-apps.conf")
        self.teencode_apps = app_lists.parse_apps(read_text(self.teencode_apps_file))
        self.latex_apps_file = os.path.join(self.folder, "ngosen-latex-apps.conf")
        self._undo = None

    def set(self, key, value):
        return self.set_values({key: value})

    def set_values(self, changes):
        """Saves several settings at once, so one Undo puts them all back."""
        changes = {key: value for key, value in changes.items() if self.values.get(key) != value}
        if not changes:
            return False
        before = read_text(self.settings_file)
        text = before or ""
        for key, value in changes.items():
            text = ini.set_value(text, key, value)
        write_text(self.settings_file, text)
        self._undo = (self.settings_file, before, "values", dict(self.values))
        self.values.update(changes)
        return True

    def scope_of(self, key):
        return self.macro_scopes.get(key, SCOPES[0])

    def set_macros(self, macros, scopes=None):
        """Saves the macros; without scopes each keeps the one it has."""
        before = read_text(self.macro_file)
        top, sections = ini.parse(before or "")
        # Asked for the settings, the engine has limited the symbol macros saved before scopes;
        # without the mark it would limit the ones added here too.
        top[SYMBOLS_SCOPED] = "True"
        scopes = self.macro_scopes if scopes is None else scopes
        kept = {key for key, _text in macros}
        scopes = {k: v for k, v in scopes.items() if k in kept and v in SCOPES[1:]}
        # Sections other than the list are not ours; keep them.
        others = "".join(
            f"[{name}]\n" + "".join(f"{k}={ini.escape(v)}\n" for k, v in keys.items()) + "\n"
            for name, keys in sections.items()
            if not name.startswith(MACRO_LIST + "/")
        )
        head = "".join(f"{k}={ini.escape(v)}\n" for k, v in top.items())
        write_text(self.macro_file, head + others + macro_text(macros, scopes))
        before_state = (list(self.macros), dict(self.macro_scopes))
        self.macros, self.macro_scopes = list(macros), scopes

        def undo():
            restore_text(self.macro_file, before)
            self.macros, self.macro_scopes = before_state

        self._undo = undo

    def set_words(self, words):
        before = read_text(self.dictionary_file)
        if sorted(words) == sorted(read_words(self.bundled_dictionary)):
            # A copy of the packaged list would hide later updates to it.
            restore_text(self.dictionary_file, None)
        else:
            write_text(self.dictionary_file, "".join(w + "\n" for w in words))
        self._undo = (self.dictionary_file, before, "words", list(self.words))
        self.words = list(words)

    def set_keymap(self, keymap):
        if list(keymap) == self.keymap:
            return False
        before = read_text(self.keymap_file)
        # The file may be a copy of the fcitx5 one; lines outside the list stay as they were.
        write_text(self.keymap_file, ini.replace_list(before or "", KEYMAP_LIST, keymap))
        self._undo = (self.keymap_file, before, "keymap", list(self.keymap))
        self.keymap = list(keymap)
        return True

    def teencode_off_in(self, app):
        """Restores the keys of teencode words in app again, starting from the file the engine may
        have changed since."""
        return self._drop_app("teencode_apps", app_lists.TEENCODE_APPS_HEADER, app)

    def _drop_app(self, field, header, app):
        path = getattr(self, field + "_file")
        app = app_lists.app_name(app)
        current = app_lists.parse_apps(read_text(path))
        apps = [a for a in current if a != app]
        if apps == current:
            setattr(self, field, current)
            return False
        write_text(path, app_lists.apps_text(apps, header))
        place = current.index(app)

        # Puts the app back where it was, keeping apps the engine added since.
        def undo():
            now = app_lists.parse_apps(read_text(path))
            if app not in now:
                now[place:place] = [app]
                write_text(path, app_lists.apps_text(now, header))
            setattr(self, field, now)

        self._undo = undo
        setattr(self, field, apps)
        return True

    def reload_app_lists(self):
        """The apps the engine switched from its menu while the window was open."""
        self.teencode_apps = app_lists.parse_apps(read_text(self.teencode_apps_file))

    def can_undo(self):
        return self._undo is not None

    def undo(self):
        if callable(self._undo):
            self._undo()
        else:
            path, text, field, value = self._undo
            restore_text(path, text)
            setattr(self, field, value)
        self._undo = None

    def reload(self, engine):
        """Reads every file again, after something other than this store wrote them."""
        self.__init__(engine, self.folder)
