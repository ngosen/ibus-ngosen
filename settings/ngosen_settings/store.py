# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""Reads and writes ~/.config/ngosen; the engine sees each write and reloads."""

import os
import stat
import subprocess
import tempfile

from . import emoji_words, ini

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


def write_bytes(path, data, folder_mode=0o777):
    """Writes through a temporary file, so the engine never reads half a file.

    A file of ours is private, as the engine writes it. A link, as a dotfile manager makes, is kept
    and the file it points to is written with the mode it has.
    """
    target = os.path.realpath(path) if os.path.islink(path) else path
    folder = os.path.dirname(target)
    os.makedirs(folder, mode=folder_mode, exist_ok=True)
    mode = None
    if target != path:
        try:
            mode = stat.S_IMODE(os.stat(target).st_mode)
        except FileNotFoundError:
            pass
    fd, temp = tempfile.mkstemp(dir=folder, prefix=os.path.basename(target) + ".")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            if mode is not None:
                os.fchmod(f.fileno(), mode)
            os.fsync(f.fileno())
        os.replace(temp, target)
    except BaseException:
        os.unlink(temp)
        raise


def write_text(path, text):
    write_bytes(path, text.encode("utf-8", "surrogateescape"))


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
        self.macros = ini.read_list(ini.parse(read_text(self.macro_file) or "")[1], MACRO_LIST)
        self.dictionary_file, self.bundled_dictionary = engine.dictionary_paths()
        own = os.path.exists(self.dictionary_file)
        self.words = read_words(self.dictionary_file if own else self.bundled_dictionary)
        self.keymap_file = os.path.join(self.folder, "ngosen-custom-keymap.conf")
        self.keymap = ini.read_list(ini.parse(read_text(self.keymap_file) or "")[1], KEYMAP_LIST)
        self.emoji_words_file = os.path.join(self.folder, "ngosen-emoji-words.conf")
        self.emoji_edits = emoji_words.parse_edits(read_text(self.emoji_words_file))
        self.emoji_apps_file = os.path.join(self.folder, "ngosen-emoji-apps.conf")
        self.emoji_apps = emoji_words.parse_apps(read_text(self.emoji_apps_file))
        self.teencode_apps_file = os.path.join(self.folder, "ngosen-teencode-apps.conf")
        self.teencode_apps = emoji_words.parse_apps(read_text(self.teencode_apps_file))
        self.suggest_apps_file = os.path.join(self.folder, "ngosen-suggest-apps.conf")
        self.suggest_apps = emoji_words.parse_apps(read_text(self.suggest_apps_file))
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

    def set_macros(self, macros):
        before = read_text(self.macro_file)
        _, sections = ini.parse(before or "")
        # Sections other than the list are not ours; keep them.
        kept = "".join(
            f"[{name}]\n" + "".join(f"{k}={ini.escape(v)}\n" for k, v in keys.items()) + "\n"
            for name, keys in sections.items()
            if not name.startswith(MACRO_LIST + "/")
        )
        write_text(self.macro_file, kept + ini.list_text(MACRO_LIST, macros))
        self._undo = (self.macro_file, before, "macros", list(self.macros))
        self.macros = list(macros)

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

    def set_emoji_edits(self, edits):
        if edits == self.emoji_edits:
            return False
        before = read_text(self.emoji_words_file)
        if edits:
            write_text(self.emoji_words_file, emoji_words.edits_text(edits))
        else:
            restore_text(self.emoji_words_file, None)
        self._undo = (self.emoji_words_file, before, "emoji_edits", dict(self.emoji_edits))
        self.emoji_edits = dict(edits)
        return True

    def disable_emoji_in(self, app):
        """Stops offering emoji in app, starting from the file the engine may have changed since."""
        return self._drop_app("emoji_apps", emoji_words.ON_APPS_HEADER, app)

    def teencode_off_in(self, app):
        """Restores the keys of teencode words in app again."""
        return self._drop_app("teencode_apps", emoji_words.TEENCODE_APPS_HEADER, app)

    def suggest_off_in(self, app):
        """Stops suggesting words in app."""
        return self._drop_app("suggest_apps", emoji_words.SUGGEST_APPS_HEADER, app)

    def _drop_app(self, field, header, app):
        path = getattr(self, field + "_file")
        app = emoji_words.app_name(app)
        current = emoji_words.parse_apps(read_text(path))
        apps = [a for a in current if a != app]
        if apps == current:
            setattr(self, field, current)
            return False
        write_text(path, emoji_words.apps_text(apps, header))
        place = current.index(app)

        # Puts the app back where it was, keeping apps the engine added since.
        def undo():
            now = emoji_words.parse_apps(read_text(path))
            if app not in now:
                now[place:place] = [app]
                write_text(path, emoji_words.apps_text(now, header))
            setattr(self, field, now)

        self._undo = undo
        setattr(self, field, apps)
        return True

    def reload_app_lists(self):
        """The apps the engine switched from its menu while the window was open."""
        self.emoji_apps = emoji_words.parse_apps(read_text(self.emoji_apps_file))
        self.teencode_apps = emoji_words.parse_apps(read_text(self.teencode_apps_file))
        self.suggest_apps = emoji_words.parse_apps(read_text(self.suggest_apps_file))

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
