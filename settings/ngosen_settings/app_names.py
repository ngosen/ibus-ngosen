# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The names people know apps by, from the .desktop files installed on this machine."""

import os
import shlex

from . import i18n

# Programs that run another one, so their name says nothing about the app.
RUNNERS = {"env", "sh", "bash", "flatpak", "snap", "python3", "python", "java", "wine", "electron"}


def data_dirs(env=os.environ):
    home = env.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    shared = env.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share"
    flatpak = [
        os.path.expanduser("~/.local/share/flatpak/exports/share"),
        "/var/lib/flatpak/exports/share",
    ]
    snap = "/var/lib/snapd/desktop"
    return [home, *(d for d in shared.split(":") if d), *flatpak, snap]


def _entry(path):
    """The [Desktop Entry] keys of a file, or {} when it cannot be read."""
    keys = {}
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            inside = False
            for line in f:
                line = line.strip()
                if line.startswith("["):
                    if inside:
                        break
                    inside = line == "[Desktop Entry]"
                elif inside and "=" in line and not line.startswith("#"):
                    key, value = line.split("=", 1)
                    keys[key.strip()] = value.strip()
    except OSError:
        return {}
    return keys


def _program(command):
    try:
        words = shlex.split(command)
    except ValueError:
        return ""
    program = os.path.basename(words[0]) if words else ""
    return "" if program in RUNNERS else program


def _flatpak_program(ident, wm_class):
    """The name the engine gives a Flatpak, as flatpakProgramName() in the core works it out."""
    wm_class = wm_class.lower().replace(" ", "")
    if wm_class and wm_class.count(".") < 2:
        return wm_class
    return ident.rsplit(".", 1)[-1].lower().replace(" ", "")


class AppNames:
    """Looks an app up by what it calls itself to an input method; reads the files once."""

    def __init__(self, dirs=None):
        self.dirs = dirs
        self._by_id = None

    def _load(self):
        self._by_id, self._by_class, self._by_program = {}, {}, {}
        self._by_flatpak = {}
        own_language = "Name[vi]" if i18n.vietnamese() else "Name"
        for base in self.dirs if self.dirs is not None else data_dirs():
            root = os.path.join(base, "applications")
            flatpak = "/flatpak/exports/share" in base
            for folder, _folders, files in os.walk(root):
                for file in sorted(files):
                    if not file.endswith(".desktop"):
                        continue
                    path = os.path.join(folder, file)
                    # A file in a subfolder is named by its path, with dashes.
                    ident = os.path.relpath(path, root)[: -len(".desktop")].replace(os.sep, "-")
                    if ident.lower() in self._by_id and not flatpak:
                        continue
                    entry = _entry(path)
                    name = entry.get(own_language) or entry.get("Name")
                    if flatpak and name:
                        program = _flatpak_program(ident, entry.get("StartupWMClass", ""))
                        self._by_flatpak.setdefault(program, name)
                    if ident.lower() in self._by_id:
                        continue
                    self._by_id[ident.lower()] = name
                    if not name or entry.get("Hidden") == "true":
                        continue
                    self._by_class.setdefault(entry.get("StartupWMClass", "").lower(), name)
                    # Entries kept out of menus are often one of a program's many tasks.
                    if entry.get("NoDisplay") != "true":
                        program = _program(entry.get("Exec", ""))
                        self._by_program.setdefault(program.lower(), name)

    def name(self, app):
        """The app's name, or app itself when no installed file tells one."""
        if self._by_id is None:
            self._load()
        # The engine takes ".desktop" off, which is part of some names, such as org.telegram.desktop.
        for key in (app.lower(), app.lower() + ".desktop"):
            for names in (self._by_id, self._by_class, self._by_program, self._by_flatpak):
                if app and names.get(key):
                    return names[key]
        return app
