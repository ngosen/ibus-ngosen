# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""App names from .desktop files."""

import os
import shutil
import tempfile
import unittest
from unittest import mock

from ngosen_settings import app_names, i18n


class AppNamesTest(unittest.TestCase):
    def setUp(self):
        self.base = tempfile.mkdtemp(prefix="ngosen-app-names-")
        self.addCleanup(shutil.rmtree, self.base, ignore_errors=True)
        self.names = app_names.AppNames([os.path.join(self.base, d) for d in ("home", "usr")])

    def install(self, file, *lines, base="usr"):
        path = os.path.join(self.base, base, "applications", file)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(["[Desktop Entry]", *lines]))

    def test_found_by_file_window_class_or_program(self):
        self.install("org.kde.kate.desktop", "Name=Kate", "Exec=/usr/bin/kate -b %U")
        self.install("code.desktop", "Name=VS Code", "StartupWMClass=Code - OSS", "Exec=x")
        for app in ("org.kde.kate", "kate", "Kate"):
            self.assertEqual(self.names.name(app), "Kate")
        self.assertEqual(self.names.name("code - oss"), "VS Code")

    def test_a_name_that_ends_in_desktop(self):
        # The engine takes ".desktop" off org.telegram.desktop too.
        self.install("org.telegram.desktop.desktop", "Name=Telegram")
        self.assertEqual(self.names.name("org.telegram"), "Telegram")

    def test_a_flatpak_is_found_by_the_short_name_the_engine_gives_it(self):
        flatpak = "flatpak/exports/share"
        self.names.dirs.append(os.path.join(self.base, flatpak))
        # The distribution's own copy has the same file name.
        for base in ("usr", flatpak):
            self.install("org.gnome.TextEditor.desktop", "Name=Text Editor", base=base)
        self.install(
            "net.mullvad.MullvadBrowser.desktop",
            "Name=Mullvad",
            "StartupWMClass=Mullvad Browser",
            base=flatpak,
        )
        self.install("org.example.Player.desktop", "Name=Player App")
        self.assertEqual(self.names.name("texteditor"), "Text Editor")
        self.assertEqual(self.names.name("mullvadbrowser"), "Mullvad")
        # Only a Flatpak goes by the last part of its ID.
        self.assertEqual(self.names.name("player"), "player")

    def test_an_unknown_app_keeps_the_name_it_gave(self):
        self.install("a.desktop", "Name=A", "Exec=")
        self.assertEqual(self.names.name("mystery"), "mystery")
        self.assertEqual(self.names.name(""), "")

    def test_a_launcher_does_not_name_every_app_it_starts(self):
        self.install("game.desktop", "Name=Game", "Exec=env A=1 game")
        self.assertEqual(self.names.name("env"), "env")

    def test_the_users_own_file_wins(self):
        self.install("a.desktop", "Name=System")
        self.install("a.desktop", "Name=Mine", base="home")
        self.assertEqual(self.names.name("a"), "Mine")

    def test_actions_do_not_rename_the_app(self):
        self.install("a.desktop", "Name=App", "[Desktop Action new]", "Name=New Window")
        self.assertEqual(self.names.name("a"), "App")

    def test_a_broken_command_is_skipped(self):
        self.install("a.desktop", "Name=App", 'Exec="unclosed')
        self.assertEqual(self.names.name("a"), "App")

    def test_the_name_is_in_the_language_of_the_window(self):
        self.install("a.desktop", "Name=Files", "Name[vi]=Tệp")
        for vietnamese, name in ((True, "Tệp"), (False, "Files")):
            names = app_names.AppNames(self.names.dirs)
            with mock.patch.object(i18n, "vietnamese", return_value=vietnamese):
                self.assertEqual(names.name("a"), name)
