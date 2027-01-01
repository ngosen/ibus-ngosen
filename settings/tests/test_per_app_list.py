# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import tempfile
import types
import unittest
from unittest import mock

from ngosen_settings import app_names, i18n, per_app, per_app_list, store, system_check
from ngosen_settings.per_app import CHARSET, LANGUAGE, LATEX, METHOD, MODE, TEENCODE, VIM

GNOME = {"XDG_CURRENT_DESKTOP": "ubuntu:GNOME", "XDG_SESSION_TYPE": "wayland"}
VALUES_OF = {
    "InputMethod": ["Telex", "VNI", "Custom"],
    "OutputCharset": ["Unicode", "TCVN3 (ABC)"],
}


class PerAppListTest(unittest.TestCase):
    def setUp(self):
        i18n._translation = i18n.gettext.NullTranslations()
        self.folder = tempfile.mkdtemp()
        self.values = {"InputMethod": "Telex", "OutputCharset": "Unicode"}
        self.keymap = []
        self.answer = ("true", "")
        self.list = self.new_list()

    def new_list(self, env=None):
        ask = mock.Mock(side_effect=lambda _command: self.answer, ran=True)
        data = types.SimpleNamespace(folder=self.folder, values=self.values, keymap=self.keymap)
        names = app_names.AppNames([])
        return per_app_list.PerAppList(data, VALUES_OF, ask, names, env or {})

    def path(self, table):
        return os.path.join(self.folder, per_app.FILES[table])

    def give(self, app, **values):
        per_app.change(self.folder, app, {getattr(per_app, k): v for k, v in values.items()})
        self.list.load()

    def held(self, app):
        return next((a.values for a in per_app.read(self.folder) if a.name == app), {})

    def row(self, key="kate"):
        self.list.load()
        return next(row for row in self.list.rows() if row.key == key)

    def switch(self, table):
        return next(s for s in self.row().switches if s.table == table)

    def choice(self, table):
        return next(c for c in self.row().choices if c.table == table)

    def test_a_line_says_what_differs_from_other_apps(self):
        self.give("kate", MODE="Preedit", METHOD="VNI", CHARSET="TCVN3 (ABC)", VIM=True)
        self.assertEqual(self.row().summary, "Preedit · VNI · TCVN3 (ABC) · Vim mode")

    def test_like_other_apps_names_the_shared_choice(self):
        self.give("kate", VIM=True)
        self.assertEqual(self.choice(METHOD).options[0], ("", "Like other apps (Telex)"))

    def test_a_value_the_engine_does_not_know_reads_as_like_other_apps(self):
        self.give("kate", METHOD="From 2030")
        self.assertEqual(self.choice(METHOD).value, "")
        self.assertEqual(self.row().summary, "Like other apps")

    def test_no_vietnamese_locks_the_rest(self):
        self.give("kate", MODE="Off", METHOD="VNI", VIM=True)
        self.assertEqual(self.row().summary, "No Vietnamese")
        self.assertTrue(all(c.locked for c in self.row().choices))
        self.assertTrue(all(s.locked for s in self.row().switches))
        # The switch key can turn Vietnamese back on there.
        self.values["ToggleScope"] = "Each app"
        self.assertEqual(self.row().summary, "Start in English · VNI · Vim mode")
        self.assertFalse(any(c.locked for c in self.row().choices))

    def test_a_switch_that_does_nothing_says_why(self):
        self.give("kate", CHARSET="TCVN3 (ABC)")
        self.assertIn("Unicode", self.switch(LATEX).locked)
        self.assertEqual(self.switch(TEENCODE).locked, "")
        self.values["AutoNonVnRestore"] = "False"
        self.assertIn("Auto Restore", self.switch(TEENCODE).locked)
        # The charset of the app counts, not the shared one.
        self.values["OutputCharset"] = "TCVN3 (ABC)"
        self.give("kate", CHARSET="Unicode")
        self.assertEqual(self.switch(LATEX).locked, "")

    def test_teencode_is_locked_where_bian_types(self):
        self.give("kate", METHOD="BiAn", VIM=True)
        self.assertIn("BiAn", self.switch(TEENCODE).locked)
        self.assertEqual(self.switch(VIM).locked, "")
        self.values["InputMethod"] = "BiAn"
        self.give("kate", METHOD="Telex")
        self.assertEqual(self.switch(TEENCODE).locked, "")

    def test_custom_without_keys_says_so(self):
        self.give("kate", METHOD="Custom")
        self.assertIn("no keys yet", self.choice(METHOD).hint)
        self.values["EnableCustomKeymap"] = "True"
        self.keymap.append(("s", "DauSac"))
        self.assertEqual(self.choice(METHOD).hint, "")

    def test_a_mode_picked_here_forgets_the_language_and_undo_brings_both_back(self):
        self.values["ToggleScope"] = "Each app"
        self.give("kate", MODE="Sen", LANGUAGE=False)
        _message, undo = self.list.set_mode("kate", "Preedit")
        self.assertEqual(self.held("kate"), {MODE: "Preedit"})
        self.assertEqual(undo(), "")
        self.assertEqual(self.held("kate"), {MODE: "Sen", LANGUAGE: False})

    def test_a_language_not_in_use_is_kept_when_a_mode_is_picked(self):
        self.give("kate", LANGUAGE=False)
        self.list.set_mode("kate", "Preedit")
        self.assertEqual(self.held("kate"), {MODE: "Preedit", LANGUAGE: False})

    def test_removing_takes_everything_and_undo_puts_it_all_back(self):
        everything = {
            MODE: "Preedit",
            METHOD: "VNI",
            CHARSET: "TCVN3 (ABC)",
            LANGUAGE: True,
            TEENCODE: True,
            VIM: True,
            LATEX: True,
        }
        per_app.change(self.folder, "kate", everything)
        self.list.load()
        message, undo = self.list.remove("kate")
        self.assertEqual(message, "kate is like other apps now.")
        self.assertEqual((self.held("kate"), self.list.rows()), ({}, []))
        self.assertEqual(undo(), "")
        self.assertEqual(self.held("kate"), everything)

    def test_undo_says_what_the_keyboard_set_again(self):
        self.give("kate", MODE="Preedit", VIM=True)
        _message, undo = self.list.remove("kate")
        self.give("kate", MODE="Sen")
        self.assertIn("set again from the keyboard", undo())
        self.assertEqual(self.held("kate"), {MODE: "Sen", VIM: True})

    def test_a_change_saved_only_in_part_is_taken_back(self):
        self.give("kate", MODE="Preedit", VIM=True)
        write = store.write_text

        def full(path, text):
            if path == self.path(VIM):
                raise OSError(28, "Disk full")
            write(path, text)

        with mock.patch.object(store, "write_text", side_effect=full):
            message, undo = self.list.remove("kate")
        self.assertEqual((message, undo), ("Cannot save: Disk full", None))
        self.assertEqual(self.held("kate"), {MODE: "Preedit", VIM: True})

    def test_an_app_put_back_like_the_others_stays_in_sight(self):
        self.give("kate", VIM=True)
        self.list.set_switch("kate", VIM, False)
        self.assertEqual(self.row().summary, "Like other apps")
        # Undo of taking it off the page brings the row back, with nothing saved for it.
        _message, undo = self.list.remove("kate")
        self.assertEqual(self.list.rows(), [])
        undo()
        self.assertEqual([row.key for row in self.list.rows()], ["kate"])

    def test_two_apps_with_one_name_say_which_is_which(self):
        self.list.names = mock.Mock()
        self.list.names.name.return_value = "Kate"
        self.give("kate", VIM=True)
        self.give("org.kde.kate", VIM=True)
        names = [row.name for row in self.list.rows()]
        self.assertEqual(names, ["Kate (kate)", "Kate (org.kde.kate)"])

    def test_names_the_files_cannot_hold_are_not_offered(self):
        self.answer = ("true", "kate\na=b\n#c\npython3.13\nfirefox.desktop\nkate")
        self.list.look()
        self.assertEqual([key for key, *_rest in self.list.offer().apps], ["kate", "firefox"])

    def test_an_empty_offer_sends_to_the_check_page_only_without_the_portal(self):
        apps = self.new_list(GNOME)
        apps.look()
        for installed in (True, False):
            with mock.patch.object(system_check, "has_gnome_portal", return_value=installed):
                self.assertIs(apps.offer().open_check, not installed)

    def test_an_engine_that_does_not_answer_is_not_an_older_one(self):
        self.answer = None
        self.list.look()
        self.assertFalse(self.list.older)
        self.assertIn("did not answer", self.list.offer().note)
        self.list.ask.ran = False
        self.list.look()
        self.assertIn("not running", self.list.offer().note)
        self.answer = ("unknown", "")
        self.list.look()
        self.assertTrue(self.list.older)
