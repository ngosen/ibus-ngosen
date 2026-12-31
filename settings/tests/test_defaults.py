# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import unittest

from ngosen_settings import backup, defaults, ini, per_app
from ngosen_settings.store import Store, write_text

from .test_backup import DEFAULT_TOGGLE, DEFAULTS, FileEngine, UserFiles
from .test_window import CAN_RUN, FakeSources, Vietnamese, window


class DefaultsEngine(FileEngine):
    def settings(self):
        values = super().settings()
        top = ini.parse(backup.read_bytes(os.path.join(self.folder, "ngosen.conf")).decode())[0]
        for key in defaults.KEPT:
            values[key] = top.get(key, "True")
        return values

    def default_settings(self):
        return {**DEFAULTS, "LearnDiacritics": "True", "RetypeAfterSwitch": "True"}


class UserChanges(UserFiles):
    """A user who changed a bit of everything, the Vim and web terminal apps included."""

    def setUp(self):
        super().setUp()
        self.engine = DefaultsEngine(self.folder)
        write_text(
            os.path.join(self.folder, "ngosen.conf"),
            "FreeMarking=False\nEnableMacro=False\nFutureKey=kept\nToggleKey=Alt+z\n"
            "LearnDiacritics=False\nRetypeAfterSwitch=False\n",
        )
        own = {
            "ngosen-custom-keymap.conf": ini.list_text("CustomKeymap", [("z", "Tone0")]),
            "own.dict": "lạ\n",
            "ngosen-app-rules.conf": "firefox=5\n",
            "ngosen-app-switch.conf": "[Switches]\n[Switches/0]\nApp=kate\nVietnamese=False\n",
            "ngosen-emoji-words.conf": "[Edits]\n",
            "ngosen-emoji-apps.conf": "discord\n",
            "ngosen-teencode-apps.conf": "discord\n",
            "ngosen-suggest-apps.conf": "kate\n",
            "ngosen-vim-apps.conf": "konsole\n",
            "ngosen-latex-apps.conf": "texstudio\n",
            "ngosen-input-method-apps.conf": per_app.choices_text({"kate": "VNI"}),
            "ngosen-charset-apps.conf": per_app.choices_text({"kate": "TCVN3 (ABC)"}),
            "ngosen-web-terminal-apps.conf": "code\n",
        }
        for name, text in own.items():
            write_text(os.path.join(self.folder, name), text)
        backup.put(self.paths.english, b"")
        self.store = Store(self.engine, self.folder)
        self.paths = backup.Paths(self.store)
        self.kept = {
            name: backup.read_bytes(os.path.join(self.folder, name))
            # The lists of earlier releases' emoji and word suggestions are left as they are.
            for name in (
                "ngosen-emoji-words.conf",
                "ngosen-emoji-apps.conf",
                "ngosen-suggest-apps.conf",
                "ngosen-web-terminal-apps.conf",
            )
        }

    def unreadable_dictionary(self):
        """Turns the own word list into a folder and returns the other files as they are."""
        os.unlink(self.paths.dictionary)
        os.mkdir(self.paths.dictionary)
        return self.readable()

    def readable(self):
        paths = vars(self.paths).values()
        return {p: backup.read_bytes(p) for p in paths if p != self.paths.dictionary}

    def assert_kept(self):
        for name, data in self.kept.items():
            self.assertEqual(backup.read_bytes(os.path.join(self.folder, name)), data, name)
        self.assertEqual(backup.read_bytes(self.paths.english), b"")


class DefaultsTest(UserChanges, unittest.TestCase):
    def test_everything_goes_back_but_what_is_kept(self):
        defaults.restore(self.paths, self.engine)
        settings = self.settings()
        self.assertEqual(settings["FreeMarking"], "True")
        self.assertEqual(settings["ToggleKey"], DEFAULT_TOGGLE)
        self.assertEqual(settings["FutureKey"], "kept")
        self.assertEqual(settings["LearnDiacritics"], "False")
        self.assertEqual(settings["RetypeAfterSwitch"], "False")
        cleared = {path: data for path, data in self.files().items() if data is None}
        self.assertEqual(
            set(cleared),
            {
                self.paths.macros,
                self.paths.keymaps,
                self.paths.dictionary,
                self.paths.app_modes,
                self.paths.app_switches,
                self.paths.teencode_apps,
                self.paths.vim_apps,
                self.paths.latex_apps,
                self.paths.input_method_apps,
                self.paths.charset_apps,
            },
        )
        self.assert_kept()

    def test_sections_of_the_fcitx5_copy_stay(self):
        write_text(self.paths.macros, "[Other]\nA=1\n\n" + ini.list_text("Macro", [("dt", "x")]))
        defaults.restore(self.paths, self.engine)
        _top, sections = ini.parse(backup.read_bytes(self.paths.macros).decode())
        self.assertEqual(list(sections), ["Other"])

    def test_a_file_that_cannot_be_read_changes_nothing(self):
        before = self.unreadable_dictionary()
        with self.assertRaises(IsADirectoryError):
            defaults.restore(self.paths, self.engine)
        self.assertEqual(self.readable(), before)

    def test_undo_puts_back_the_exact_bytes(self):
        before = self.files()
        snapshot, changes = defaults.restore(self.paths, self.engine)
        self.assertNotEqual(self.files(), before)
        self.assertTrue(backup.undo(snapshot, changes))
        self.assertEqual(self.files(), before)
        self.assert_kept()

    def test_undo_skips_only_files_changed_since(self):
        before = self.files()
        snapshot, changes = defaults.restore(self.paths, self.engine)
        # The engine remembers a mode picked from its menu after the reset.
        write_text(self.paths.app_modes, "kate=2\n")
        skipped = defaults.undo(snapshot, changes)
        self.assertEqual(skipped, [self.paths.app_modes])
        self.assertEqual(backup.read_bytes(self.paths.app_modes), b"kate=2\n")
        after = self.files()
        del after[self.paths.app_modes], before[self.paths.app_modes]
        self.assertEqual(after, before)

    def test_switch_key_named_only_when_it_changes(self):
        default = self.engine.default_settings()
        self.assertIn("Ctrl+Shift", defaults.warning({"ToggleKey": "Alt+z"}, default))
        same = defaults.warning({"ToggleKey": DEFAULT_TOGGLE}, default)
        self.assertNotIn("Ctrl+Shift", same)
        self.assertIn("remembered for each app are cleared too", same)


@unittest.skipUnless(CAN_RUN, "needs GTK 4, libadwaita and a display")
class WindowDefaultsTest(UserChanges, unittest.TestCase):
    def setUp(self):
        window.Adw.init()
        window.i18n._translation = Vietnamese()
        super().setUp()
        names = {"InputMethod": ["Telex", "VNI"], "OutputCharset": ["Unicode"]}
        self.window = window.Window(None, self.store, names, "1.0.0", FakeSources(), self.engine)

    def test_asked_first_then_undone(self):
        before = self.files()
        dialog = self.window.confirm_defaults()
        self.assertIn("Ctrl+Shift", dialog.get_body())
        dialog.emit("response", "cancel")
        self.assertEqual(self.files(), before)
        self.assertFalse(self.window.rows.rows["EnableMacro"].get_active())
        self.window.confirm_defaults().emit("response", "reset")
        self.assertEqual(self.window.toast.get_title(), "Defaults restored.")
        self.assertTrue(self.window.rows.rows["EnableMacro"].get_active())
        self.assertEqual(self.store.macros, [])
        self.assert_kept()
        self.window.toast.emit("button-clicked")
        self.assertEqual(self.files(), before)
        self.assertFalse(self.window.rows.rows["EnableMacro"].get_active())
        self.assertEqual(self.store.macros, [("dt", "điện thoại")])

    def test_undo_after_the_engine_rewrote_a_file(self):
        self.window.restore_defaults()
        write_text(self.paths.app_modes, "kate=2\n")
        self.window.toast.emit("button-clicked")
        self.assertIn("ngosen-app-rules.conf", self.window.toast.get_title())
        self.assertEqual(self.store.macros, [("dt", "điện thoại")])
        self.assertFalse(self.window.rows.rows["EnableMacro"].get_active())

    def test_unreadable_file_is_said_and_nothing_changes(self):
        before = self.unreadable_dictionary()
        self.window.restore_defaults()
        self.assertIn("Nothing was changed", self.window.toast.get_title())
        self.assertEqual(self.readable(), before)
