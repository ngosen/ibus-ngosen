# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
import json
import os
import unittest

from ngosen_settings import backup, ini, options, windows_backup
from ngosen_settings.store import read_text, read_words, write_text

from .test_backup import ChatAsk, FileEngine, UpgradingEngine, UserFiles

CAPITALS = "AutoCapitalizeAfterPunctuation"
LINES = "CapitalizeStartOfText"


def windows(**part):
    return {"meta": {"app": "ngosen", "edition": "windows", "version": 1}, "windows": part}


class CapitalsEngine(FileEngine):
    def settings(self):
        top = ini.parse(read_text(os.path.join(self.folder, "ngosen.conf")) or "")[0]
        return {**super().settings(), **{key: top.get(key, "True") for key in (CAPITALS, LINES)}}


class SwitchesEngine(FileEngine):
    NAMES = ("ShortFinals", "ShortOnsets", "PreferEnglish", "FixMisspellings")

    def settings(self):
        top = ini.parse(read_text(os.path.join(self.folder, "ngosen.conf")) or "")[0]
        return {**super().settings(), **{key: top.get(key, "unset") for key in self.NAMES}}


class WindowsBackupTest(UserFiles, unittest.TestCase):
    def bring(self, data):
        return self.restore(backup.load(self.save(data)))[1]

    def test_settings_get_their_names_and_values_here(self):
        notes = self.bring(windows(settings={"InputMethod": "VNI", "Macros": "0"}))
        self.assertEqual(notes, [])
        self.assertEqual(self.settings()["InputMethod"], "VNI")
        self.assertEqual(self.settings()["EnableMacro"], "False")
        self.assertEqual(self.settings()["FreeMarking"], "True")

    def test_newer_switches_come_along(self):
        names = SwitchesEngine.NAMES
        self.engine = SwitchesEngine(self.folder)
        for value, expected in (("1", "True"), ("0", "False")):
            with self.subTest(value=value):
                notes = self.bring(windows(settings=dict.fromkeys(names, value)))
                self.assertEqual(notes, [])
                self.assertEqual(
                    {name: self.settings()[name] for name in names}, dict.fromkeys(names, expected)
                )

    def test_capitals_at_a_line_start_have_their_own_switch(self):
        for sentence, line, expected in (
            ("1", "0", ("True", "False")),
            ("0", "1", ("False", "True")),
            ("1", None, ("True", "False")),
        ):
            with self.subTest(sentence=sentence, line=line):
                self.engine = CapitalsEngine(self.folder)
                self.bring(windows(settings={CAPITALS: sentence, "CapitalizeLineStart": line}))
                settings = self.settings()
                self.assertEqual((settings[CAPITALS], settings[LINES]), expected)

    def test_the_convert_key_comes_along(self):
        self.bring(windows(settings={"ConvertHotkey": "ctrl+shift+f9"}))
        self.assertEqual(self.settings()["ConvertKey"], "Control+Shift+F9")

    def test_the_values_of_choices_are_ones_the_window_offers(self):
        offered = {
            "W2U": options.POSITIONS,
            "BracketTransform": options.POSITIONS,
            "LockWordModifier": options.LOCK_KEYS,
            "ConvertCase": options.CONVERT_CASES,
        }
        for name, choices in offered.items():
            found = [v for ours, v in windows_backup.SETTINGS.values() if ours == name]
            with self.subTest(name):
                self.assertLessEqual(set(found[0].values()), {value for value, _label in choices})

    def test_a_setting_never_changed_there_stays_as_it_is_here(self):
        self.engine = UpgradingEngine(self.folder)
        write_text(self.paths.settings, "FreeMarking=True\nFixTypos=True\n")
        self.bring(windows(settings={"InputMethod": None, "GuessDiacritics": "1"}))
        self.assertEqual(
            self.settings(), {"FreeMarking": "True", "FixTypos": "True", "GuessDiacritics": "True"}
        )

    def test_capitals_never_turned_on_there_are_off_here(self):
        self.engine = CapitalsEngine(self.folder)
        self.bring(windows(settings={CAPITALS: None}))
        self.assertEqual(self.settings()[CAPITALS], "False")
        self.assertEqual(self.settings()[LINES], "False")

    def test_macros_replace_the_table_and_an_empty_list_leaves_it(self):
        before = read_text(self.paths.macros)
        self.bring(windows(settings={"InputMethod": "VNI"}, macros=[]))
        self.assertEqual(read_text(self.paths.macros), before)
        self.bring(windows(macros=[{"key": "kg", "text": "khô"}, {"key": "KG", "text": "khô gà"}]))
        macros = ini.parse(read_text(self.paths.macros))[1]
        self.assertEqual(ini.read_list(macros, "Macro"), [("kg", "khô gà")])

    def test_a_macro_of_several_lines_is_kept(self):
        notes = self.bring(windows(macros=[{"key": "stk", "text": "Chào\r\n\tSTK 0123"}]))
        macros = ini.parse(read_text(self.paths.macros))[1]
        self.assertEqual(ini.read_list(macros, "Macro"), [("stk", "Chào\n\tSTK 0123")])
        self.assertEqual(notes, [])

    def test_words_join_the_dictionary_in_use(self):
        self.bring(windows(words=["tbong", "việt"]))
        self.assertEqual(read_words(self.paths.dictionary), ["việt", "tbong"])
        self.bring(windows(words=["kts"]))
        self.assertEqual(read_words(self.paths.dictionary), ["việt", "tbong", "kts"])

    def test_no_new_word_makes_no_dictionary_of_the_users_own(self):
        self.bring(windows(words=["việt"]))
        self.assertFalse(os.path.exists(self.paths.dictionary))

    def test_words_join_a_dictionary_the_user_emptied(self):
        write_text(self.paths.dictionary, "")
        self.bring(windows(words=["tbong"]))
        self.assertEqual(read_words(self.paths.dictionary), ["tbong"])

    def test_without_the_packaged_words_nothing_is_written(self):
        os.remove(self.paths.bundled_dictionary)
        before = self.files()
        with self.assertRaises(ValueError):
            self.bring(windows(settings={"InputMethod": "VNI"}, words=["tbong"]))
        self.assertEqual(self.files(), before)

    def test_what_has_no_place_here_is_told_before_restoring(self):
        notes = self.bring(
            windows(
                settings={"InputMethod": "VNI", "TrayIcon": "letters", "Log": "1"},
                macros=[{"key": "a b", "text": "x"}],
                keptAbbreviations=["ko"],
                learned="timsen-personal 1\n1\t3\tgemini\n",
            )
        )
        self.assertEqual(len(notes), 2)
        self.assertIn("2", notes[0])

    def test_abbreviations_turned_off_there_are_off_here(self):
        data = backup.load(self.save(windows(keptAbbreviations=["KO", "gone"])))
        self.assertEqual(data["meta"]["skipped"], 0)
        target = ChatAsk(kept=["ae"])
        self.assertTrue(backup.restore_kept(data, target))
        self.assertEqual(target.kept, {"ko"})

    def test_a_file_without_them_leaves_the_ones_here(self):
        data = backup.load(self.save(windows(settings={"ModernStyle": "1"})))
        target = ChatAsk(kept=["ae"])
        self.assertTrue(backup.restore_kept(data, target))
        self.assertEqual(target.kept, {"ae"})

    def test_damaged_and_newer_files_are_refused(self):
        newer = windows(settings={"InputMethod": "VNI"})
        newer["meta"]["version"] = 2
        for data in (
            newer,
            {"windows": {"settings": {"InputMethod": "VNI"}}},
            windows(),
            windows(settings=[]),
            {**windows(words=["tbong"]), "meta": {"edition": "ibus", "version": 1}},
            windows(macros=[{"key": "kg", "text": ""}]),
            windows(macros=[{"key": "a"}]),
            windows(words=[5]),
            windows(words=["a\ud800"]),
            windows(learned={}),
            windows(settings={"InputMethod": "VNI"}, learned="other 1\nbroken"),
        ):
            with self.subTest(data):
                with self.assertRaises(ValueError):
                    backup.load(self.save(data))

    def test_a_backup_made_here_lists_the_added_words_apart(self):
        write_text(self.paths.dictionary, "việt\ntbong\n")
        path = os.path.join(self.home, "out.json")
        backup.export(self.engine, self.paths, path)
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["dictionary"], "việt\ntbong\n")
        self.assertEqual(data["dictionary_added"], ["tbong"])


if __name__ == "__main__":
    unittest.main()
