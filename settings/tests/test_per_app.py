# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import tempfile
import unittest

from ngosen_settings import app_lists, per_app, store, system_check

MODES = "# The typing mode picked for each app: 0 = Off, 2 = Sen, 5 = Preedit\ncode=2\nfirefox.desktop=5\nodd=7\ngtk3-im:kate=0\ncode=0\n"
SWITCHES = "[Switches]\n[Switches/0]\nApp=gedit\nVietnamese=False\n\n[Switches/1]\nApp=code\nVietnamese=True\n\n"


class PerAppTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.write("ngosen-app-rules.conf", MODES)
        self.write("ngosen-app-switch.conf", SWITCHES)
        # Lists of earlier releases, for features this edition does not have.
        self.write(
            "ngosen-emoji-apps.conf", "# Apps where Ngó Sen offers emoji, one per line\nfirefox\n"
        )
        self.write(
            "ngosen-suggest-apps.conf", "# Apps where Ngó Sen suggests words, one per line\nkate\n"
        )
        self.write("ngosen-teencode-apps.conf", app_lists.TEENCODE_APPS_HEADER + "\ncode\n")
        self.write("ngosen-vim-apps.conf", per_app.VIM_APPS_HEADER + "\nkate.desktop\n")
        self.write("ngosen-latex-apps.conf", app_lists.LATEX_APPS_HEADER + "\ngedit\n")

    def write(self, name, text):
        with open(os.path.join(self.folder, name), "w", encoding="utf-8") as f:
            f.write(text)

    def read(self, name):
        return store.read_text(os.path.join(self.folder, name))

    def apps(self):
        return {app.name: app.values for app in per_app.read(self.folder)}

    def test_reads_every_file_as_the_engine_names_apps(self):
        self.assertEqual(
            self.apps(),
            {
                # The last line for an app wins, as in the engine.
                "code": {per_app.MODE: "Off", per_app.LANGUAGE: True, per_app.TEENCODE: True},
                "firefox": {per_app.MODE: "Preedit"},
                "gedit": {per_app.LANGUAGE: False, per_app.LATEX: True},
                "kate": {per_app.MODE: "Off", per_app.VIM: True},
            },
        )
        self.assertEqual(
            [a.name for a in per_app.read(self.folder)], ["code", "firefox", "gedit", "kate"]
        )

    def test_lines_split_only_where_the_engine_splits(self):
        # std::getline splits on "\n" alone; U+2028 is part of the name for the engine.
        self.write("ngosen-app-rules.conf", "foo\u2028bar=2\nkeep=5\n")
        self.assertEqual(
            per_app.modes(self.read("ngosen-app-rules.conf")),
            {"foo\u2028bar": "Sen", "keep": "Preedit"},
        )
        per_app.remove(self.folder, per_app.MODE, "foo\u2028bar")
        self.assertEqual(self.read("ngosen-app-rules.conf"), "keep=5\n")

    def test_a_name_that_ends_in_desktop_is_the_same_read_back(self):
        for name in ("org.telegram.desktop.desktop", "org.telegram.desktop"):
            for named in (app_lists.app_name, system_check.mode_app_name):
                self.assertEqual(named(name), "org.telegram")

    def test_no_files_is_no_apps(self):
        self.assertEqual(per_app.read(tempfile.mkdtemp()), [])

    def test_removing_a_mode_keeps_the_other_lines(self):
        undo = per_app.remove(self.folder, per_app.MODE, "code")
        text = self.read("ngosen-app-rules.conf")
        self.assertNotIn("code=", text)
        self.assertIn("odd=7\n", text)
        self.assertTrue(text.startswith("# The typing mode"))
        self.assertNotIn(per_app.MODE, self.apps()["code"])
        self.assertIs(undo(), True)
        self.assertEqual(self.apps()["code"][per_app.MODE], "Off")

    def test_undo_leaves_an_app_set_again(self):
        undo = per_app.remove(self.folder, per_app.MODE, "firefox")
        self.write("ngosen-app-rules.conf", "firefox=2\n")
        self.assertEqual(undo(), "kept")
        self.assertEqual(self.read("ngosen-app-rules.conf"), "firefox=2\n")

    def test_forgetting_a_language_keeps_the_others(self):
        undo = per_app.remove(self.folder, per_app.LANGUAGE, "gedit")
        self.assertEqual(
            self.read("ngosen-app-switch.conf"),
            "[Switches]\n[Switches/0]\nApp=code\nVietnamese=True\n\n",
        )
        self.assertIs(undo(), True)
        self.assertFalse(self.apps()["gedit"][per_app.LANGUAGE])

    def test_undoing_a_language_leaves_a_mode_picked_since(self):
        # Picking a mode from the menu forgets the app's language; Undo must not bring it back
        # over that choice.
        undo = per_app.remove(self.folder, per_app.LANGUAGE, "gedit")
        self.write("ngosen-app-rules.conf", MODES + "gedit=5\n")
        self.assertEqual(undo(), "kept")
        self.assertNotIn("gedit", self.read("ngosen-app-switch.conf"))

    def test_own_typing_is_read_and_written_as_the_fcitx5_edition_does(self):
        name = "ngosen-charset-apps.conf"
        self.write(
            name, '[Apps]\n[Apps/0]\nApp=kate.desktop\nValue="TCVN3 (ABC)"\n\n[Apps/2]\nApp=a\n'
        )
        self.assertEqual(self.apps()["kate"][per_app.CHARSET], "TCVN3 (ABC)")
        undo = per_app.put(self.folder, per_app.CHARSET, "code", "Unicode")
        self.assertEqual(
            self.read(name),
            "[Apps]\n[Apps/0]\nApp=code\nValue=Unicode\n\n"
            '[Apps/1]\nApp=kate\nValue="TCVN3 (ABC)"\n\n',
        )
        self.assertIs(undo(), True)
        self.assertEqual(per_app.choices(self.read(name)), {"kate": "TCVN3 (ABC)"})

    def test_undo_leaves_a_value_changed_since(self):
        undo = per_app.put(self.folder, per_app.MODE, "firefox", "Sen")
        per_app.put(self.folder, per_app.MODE, "firefox", "Off")
        self.assertEqual(undo(), "kept")
        self.assertEqual(self.apps()["firefox"][per_app.MODE], "Off")

    def test_turning_off_vim_and_lists(self):
        per_app.remove(self.folder, per_app.VIM, "kate")
        self.assertEqual(self.read("ngosen-vim-apps.conf"), per_app.VIM_APPS_HEADER + "\n")
        undo = per_app.remove(self.folder, per_app.TEENCODE, "code")
        self.assertNotIn(per_app.TEENCODE, self.apps()["code"])
        self.assertIs(undo(), True)
        self.assertTrue(self.apps()["code"][per_app.TEENCODE])

    def test_turning_off_latex_keeps_the_engine_header(self):
        undo = per_app.remove(self.folder, per_app.LATEX, "gedit")
        self.assertEqual(self.read("ngosen-latex-apps.conf"), app_lists.LATEX_APPS_HEADER + "\n")
        self.assertIs(undo(), True)
        self.assertTrue(self.apps()["gedit"][per_app.LATEX])

    def test_removing_what_is_gone_writes_nothing(self):
        before = self.read("ngosen-latex-apps.conf")
        self.assertIsNone(per_app.remove(self.folder, per_app.LATEX, "code"))
        self.assertEqual(self.read("ngosen-latex-apps.conf"), before)

    def test_an_unreadable_file_is_never_written(self):
        # A folder in place of the file cannot be read; it must not be taken for an empty list.
        path = os.path.join(self.folder, "ngosen-teencode-apps.conf")
        os.unlink(path)
        os.mkdir(path)
        with self.assertRaises(OSError):
            per_app.read(self.folder)
        with self.assertRaises(OSError):
            per_app.remove(self.folder, per_app.TEENCODE, "code")
        self.assertTrue(os.path.isdir(path))


class StoreListTest(unittest.TestCase):
    def test_turning_an_app_off_never_writes_an_unreadable_list(self):
        folder = tempfile.mkdtemp()
        engine = type(
            "E", (), {"settings": lambda s: {}, "dictionary_paths": lambda s: ("/none", "/none")}
        )()
        data = store.Store(engine, folder)
        os.mkdir(data.teencode_apps_file)
        with self.assertRaises(OSError):
            data.teencode_off_in("code")
        self.assertTrue(os.path.isdir(data.teencode_apps_file))
