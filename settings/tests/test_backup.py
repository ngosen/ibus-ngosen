# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
import json
import os
import stat
import tempfile
import unittest
from unittest import mock

from ngosen_settings import app_lists, backup, ini, keys, learned, my_words, per_app
from ngosen_settings.store import Engine, Store, read_text, write_text

from .test_learned import FakeAsk
from .test_window import CAN_RUN, FakeSources, Vietnamese, window

DEFAULT_TOGGLE = "Control+Shift_L Control+Shift_R Shift+Control_L Shift+Control_R"
DEFAULTS = {
    "InputMethod": "Telex",
    "FreeMarking": "True",
    "EnableMacro": "True",
    "EnableDictionary": "False",
    "EnableCustomKeymap": "False",
    "DirectTyping": "True",
    "ToggleKey": DEFAULT_TOGGLE,
    "ModeMenuKey": "grave",
    "ConvertKey": "",
}


class FileEngine:
    """Reads the settings file as the engine does, for the keys these tests use."""

    def __init__(self, folder):
        self.folder = folder

    def settings(self):
        top = ini.parse(read_text(os.path.join(self.folder, "ngosen.conf")) or "")[0]
        return {key: top.get(key, value) for key, value in DEFAULTS.items()}

    def dictionary_paths(self):
        return os.path.join(self.folder, "own.dict"), os.path.join(self.folder, "bundled.dict")

    def usable_toggle_keys(self, names):
        usable = set()
        for name in names:
            *held, key = name.split("+")
            modifiers = set(held) - {keys.MODIFIER_KEYS.get(key)}
            if key and modifiers and modifiers <= {"Control", "Shift", "Alt", "Super"}:
                usable.add(name)
        return usable


class UpgradingEngine(FileEngine):
    """An engine that also reads the settings added with fixing typos."""

    def settings(self):
        top = ini.parse(read_text(os.path.join(self.folder, "ngosen.conf")) or "")[0]
        added = {"GuessDiacritics": "False", "FixTypos": "True"}
        return {**super().settings(), **{key: top.get(key, v) for key, v in added.items()}}


def fcitx5_backup(**config):
    """A backup as the fcitx5 edition writes one, with config changed by the arguments."""
    values = {
        "Mode": "Sen",
        "InputMethod": "VNI",
        "OutputCharset": "Unicode",
        "ToggleKey": {"0": "Shift+Alt_L", "1": "Alt+Shift_L"},
        "VietnameseOn": "True",
        "SettingsVersion": "3",
        "ModeMenuKey": {"0": "grave"},
        "FreeMarking": "False",
        "EnableMacro": "True",
        "EnableDictionary": "True",
        "EnableCustomKeymap": "True",
    }
    values.update(config)
    return {
        "config": values,
        "macros": [{"Key": "kg", "Value": "khô gà"}],
        "keymaps": [{"Key": "z", "Value": "Tone0"}],
        "rules": [],
        "dictionary": "việt\nnam\n",
        "meta": {"version": 1, "timestamp": "2026-10-30T10:00:00", "components": []},
    }


def old_backup():
    """A backup of IBus 1.10, which still had emoji and word suggestions."""
    data = fcitx5_backup(
        EmojiSuggestions="True",
        YahooEmoticons="True",
        GuessSayings="True",
        PhraseSuggestions="True",
        ShortcutEmoji="w",
        ShowModeSuggest="True",
    )
    data["meta"]["edition"] = "ibus"
    data["emoji_words"] = [{"Keyword": "sếp", "Emoji": "👔", "On": "True"}]
    data["emoji_apps"] = [{"App": "zalo"}]
    data["teencode_apps"] = [{"App": "discord"}]
    data["suggest_apps"] = [{"App": "kate"}]
    data["latex_apps"] = [{"App": "texstudio"}]
    return data


class UserFiles:
    """A user's files in a temporary home, the English marker included."""

    def setUp(self):
        self.home = tempfile.mkdtemp()
        os.environ["XDG_STATE_HOME"] = os.path.join(self.home, "state")
        # What the user learned here must not reach a test, nor a test it.
        os.environ["XDG_DATA_HOME"] = os.path.join(self.home, "data")
        self.folder = os.path.join(self.home, "config")
        self.engine = FileEngine(self.folder)
        write_text(os.path.join(self.folder, "ngosen.conf"), "FreeMarking=True\nFutureKey=kept\n")
        write_text(
            os.path.join(self.folder, "ngosen-macro-table.conf"),
            ini.list_text("Macro", [("dt", "điện thoại")]),
        )
        write_text(os.path.join(self.folder, "bundled.dict"), "việt\n")
        self.store = Store(self.engine, self.folder)
        self.paths = backup.Paths(self.store)

    def files(self):
        paths = self.paths
        names = (
            paths.settings,
            paths.macros,
            paths.keymaps,
            paths.dictionary,
            paths.app_modes,
            paths.app_switches,
            paths.teencode_apps,
            paths.latex_apps,
            paths.vim_apps,
            paths.input_method_apps,
            paths.charset_apps,
            paths.english,
            os.path.join(self.folder, "ngosen-emoji-words.conf"),
            os.path.join(self.folder, "ngosen-emoji-apps.conf"),
            os.path.join(self.folder, "ngosen-suggest-apps.conf"),
        )
        return {path: backup.read_bytes(path) for path in names}

    def settings(self):
        return ini.parse(read_text(self.paths.settings))[0]

    def restore(self, data, write=backup.put):
        changes, notes = backup.plan(data, self.paths, self.engine)
        return backup.replace(changes, write), notes

    def save(self, data):
        path = os.path.join(self.home, "backup.json")
        with open(path, "w", encoding="utf-8") as f:
            f.write(data if isinstance(data, str) else json.dumps(data))
        return path


SAVED = "timsen-personal 1\n1\t5\tzorvek\n"


class LearnedFiles(UserFiles):
    """The same home once Đoán dấu learned a word and the user added one."""

    def learn(self):
        folder = os.path.dirname(learned.learned_path())
        os.makedirs(folder)
        write_text(learned.learned_path(), SAVED)
        my_words.write(my_words.path(), ["gemini"])

    def learned_ask(self):
        return FakeAsk(
            {
                "ChatShorthandList": ("true", ""),
                "SaveLearned": ("unchanged", ""),
                "ImportLearned": ("imported", ""),
                "ReloadMyWords": ("loaded", ""),
            }
        )


class LearnedBackupTest(LearnedFiles, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.target = os.path.join(self.home, "out.json")

    def test_learned_words_go_in_only_when_asked(self):
        self.learn()
        ask = self.learned_ask()
        backup.export(self.engine, self.paths, self.target, ask)
        self.assertNotIn("learned", backup.load(self.target))
        self.assertNotIn(("SaveLearned", ""), ask.asked)
        backup.export(self.engine, self.paths, self.target, ask, with_learned=True)
        self.assertEqual(stat.S_IMODE(os.stat(self.target).st_mode), 0o600)
        exported = backup.load(self.target)
        self.assertIn("learned", exported["meta"]["components"])
        self.assertEqual(exported["learned"]["dictionary"], SAVED)
        self.assertEqual(my_words.parse(exported["learned"]["my_words"]), ["gemini"])

    def test_learned_words_that_cannot_be_saved_write_no_backup(self):
        ask = self.learned_ask()
        ask.answers["SaveLearned"] = ("failed", "disk full")
        with self.assertRaisesRegex(ValueError, "disk full"):
            backup.export(self.engine, self.paths, self.target, ask, with_learned=True)
        self.assertFalse(os.path.exists(self.target))

    def test_a_file_of_learned_words_is_not_a_backup(self):
        self.learn()
        self.assertTrue(learned.Learned(self.learned_ask()).export(self.target)[0])
        with self.assertRaisesRegex(ValueError, "learned words"):
            backup.load(self.target)

    def test_damaged_learned_words_are_refused(self):
        for part in (5, {"dictionary": 5}, {"dictionary": "not one\n"}, {"my_words": "gemini\n"}):
            with self.subTest(part), self.assertRaises(ValueError):
                backup.load(self.save({"config": {}, "learned": part}))

    def test_taking_them_in_says_what_undo_leaves(self):
        ask = self.learned_ask()
        self.assertEqual(backup.take_in_learned({"config": {}}, ask), "")
        self.assertEqual(ask.asked, [])
        both = {"dictionary": SAVED, "my_words": my_words.text(["gemini"])}
        self.assertEqual(
            backup.take_in_learned({"learned": both}, ask),
            "Learned words added; Undo leaves them.",
        )
        self.assertEqual(my_words.read(my_words.path()), ["gemini"])
        mine = {"dictionary": "", "my_words": my_words.text(["zorvek"])}
        self.assertEqual(
            backup.take_in_learned({"learned": mine}, ask),
            "Added to Your words; Undo leaves them there.",
        )


CHAT_TABLE = {"ko": "không", "ae": "anh em", "dc": "được"}


class ChatAsk:
    """The running engine as the settings window asks it about chat abbreviations."""

    def __init__(self, kept=(), refuses="", missing=(), table=CHAT_TABLE, ran=True, silent=False):
        self.kept = set(kept)
        self.refuses = refuses
        # Requests an older engine does not know.
        self.missing = set(missing)
        self.table = table
        self.ran = ran
        self.silent = silent
        self.asked = []

    def __call__(self, command, argument=""):
        self.asked.append((command, argument))
        if not self.ran or self.silent:
            return None
        if command in self.missing:
            return ("unknown", "")
        if command == "ChatShorthandList":
            # In the order the engine gives them, which is not the order shown.
            rows = [
                "\t".join((key, text, *("kept",) * (key in self.kept)))
                for key, text in sorted(self.table.items())
            ]
            return ("true", "".join(row + "\n" for row in rows))
        if command not in ("ExpandShorthandAgain", "KeepShorthandAsTyped"):
            return None
        if self.refuses:
            return ("false", self.refuses)
        if command == "KeepShorthandAsTyped":
            self.kept.add(argument)
        else:
            self.kept.discard(argument)
        return ("true", "")


class MenuEngine(FileEngine):
    """Also reads the chat and menu switches, hidden by default as on a new install."""

    ADDED = ("ChatShorthand", "ShowModeTeencode", "ShowModeVim", "ShowModeLatex")

    def settings(self):
        top = ini.parse(read_text(os.path.join(self.folder, "ngosen.conf")) or "")[0]
        return {**super().settings(), **{key: top.get(key, "False") for key in self.ADDED}}


class BackupTest(UserFiles, unittest.TestCase):
    def test_fcitx5_backup_is_restored(self):
        _, notes = self.restore(fcitx5_backup(ModeMenuKey={"0": "apostrophe"}))
        self.assertEqual(notes, [])
        settings = self.settings()
        self.assertEqual(settings["InputMethod"], "VNI")
        self.assertEqual(settings["FreeMarking"], "False")
        self.assertEqual(settings["DirectTyping"], "True")
        self.assertEqual(settings["ToggleKey"], "Shift+Alt_L Alt+Shift_L")
        self.assertEqual(settings["ModeMenuKey"], "apostrophe")
        self.assertEqual(settings["FutureKey"], "kept")
        # fcitx5-only keys stay out of the IBus file.
        self.assertNotIn("SettingsVersion", settings)
        self.assertNotIn("Mode", settings)
        macros = ini.parse(read_text(self.paths.macros))[1]
        self.assertEqual(ini.read_list(macros, "Macro"), [("kg", "khô gà")])
        keymaps = ini.parse(read_text(self.paths.keymaps))[1]
        self.assertEqual(ini.read_list(keymaps, "CustomKeymap"), [("z", "Tone0")])
        self.assertEqual(read_text(self.paths.dictionary), "việt\nnam\n")
        self.assertFalse(os.path.exists(self.paths.english))

    def test_a_macro_of_several_lines_comes_back_whole(self):
        macros = [("stk", 'Chào anh,\n\n\tSTK: "0123" \\ VCB\nCảm ơn ạ')]
        self.store.set_macros(macros)
        path = os.path.join(self.home, "lines.json")
        backup.export(self.engine, self.paths, path)
        self.store.set_macros([])
        self.restore(backup.load(path))
        self.assertEqual(Store(self.engine, self.folder).macros, macros)

    def test_a_backup_from_before_fix_typos_moves_guessing_to_fixing(self):
        self.engine = UpgradingEngine(self.folder)
        self.restore(fcitx5_backup(GuessDiacritics="True"))
        settings = self.settings()
        self.assertEqual(settings["FixTypos"], "True")
        self.assertEqual(settings["GuessDiacritics"], "False")
        self.assertNotIn("EmojiBuiltinWords", settings)

    def test_a_backup_with_fix_typos_is_restored_as_saved(self):
        self.engine = UpgradingEngine(self.folder)
        self.restore(fcitx5_backup(GuessDiacritics="True", FixTypos="False"))
        settings = self.settings()
        self.assertEqual(settings["GuessDiacritics"], "True")
        self.assertEqual(settings["FixTypos"], "False")

    def test_modes(self):
        for mode, direct in (
            ("Sen", "True"),
            ("OFF", "True"),
            ("Off", "True"),
            ("Preedit", "False"),
            # fcitx5 itself now reads its former Emoji Picker mode as Sen.
            ("Emoji Picker", "True"),
        ):
            with self.subTest(mode):
                _, notes = self.restore(fcitx5_backup(Mode=mode))
                self.assertEqual(self.settings()["DirectTyping"], direct)
                self.assertEqual(notes, [])

    def test_unknown_mode_keeps_the_current_one(self):
        write_text(self.paths.settings, "DirectTyping=True\n")
        _, notes = self.restore(fcitx5_backup(Mode="Vim"))
        self.assertEqual(self.settings()["DirectTyping"], "True")
        self.assertIn("Vim", notes[0])

    def test_english(self):
        _, notes = self.restore(fcitx5_backup(VietnameseOn="False"))
        self.assertEqual(backup.read_bytes(self.paths.english), b"")
        self.assertEqual(len(notes), 1)
        _, notes = self.restore(fcitx5_backup(VietnameseOn="True"))
        self.assertFalse(os.path.exists(self.paths.english))
        self.assertEqual(notes, [])

    def test_state_folder_is_private(self):
        self.restore(fcitx5_backup(VietnameseOn="False"))
        mode = os.stat(os.path.dirname(self.paths.english)).st_mode & 0o777
        self.assertEqual(mode, 0o700)

    def test_single_keys_are_reported_and_the_current_key_stays(self):
        write_text(self.paths.settings, "ToggleKey=Control+Alt_L\n")
        for toggle in ({"0": "F12"}, {"0": "Shift_L"}, {"0": "Shift_L", "1": "Control_R"}):
            with self.subTest(toggle):
                _, notes = self.restore(fcitx5_backup(ToggleKey=toggle))
                self.assertEqual(self.settings()["ToggleKey"], "Control+Alt_L")
                self.assertEqual(len(notes), 2)
                self.assertIn("Shift" if "Shift_L" in toggle.values() else "F12", notes[0])

    def test_mixed_keys_keep_the_usable_ones(self):
        toggle = {"0": "Shift_L", "1": "Control+Shift_L", "2": "F12", "3": "Shift+Control_L"}
        _, notes = self.restore(fcitx5_backup(ToggleKey=toggle))
        self.assertEqual(self.settings()["ToggleKey"], "Control+Shift_L Shift+Control_L")
        self.assertEqual(len(notes), 1)
        self.assertIn("F12", notes[0])
        self.assertNotIn("Control+Shift", notes[0])

    def test_switch_keys_that_gnome_or_typing_need_are_left_out(self):
        taken = keys.gnome_chords(["<Super>space"], [])
        toggle = {
            "0": "Super+space",
            "1": "Shift+a",
            "2": "Control+Shift_L",
            "3": "Control+Shift_R",
        }
        changes, notes = backup.plan(
            fcitx5_backup(ToggleKey=toggle), self.paths, self.engine, taken
        )
        backup.replace(changes)
        self.assertEqual(self.settings()["ToggleKey"], "Control+Shift_L Control+Shift_R")
        self.assertEqual(len(notes), 2)
        self.assertIn("Super+Space", notes[0])
        self.assertIn("Shift+A", notes[1])
        # Without GNOME's shortcuts, Super+space is a key like any other.
        changes, notes = backup.plan(fcitx5_backup(ToggleKey=toggle), self.paths, self.engine)
        self.assertEqual(len(notes), 1)

    def test_key_list_stops_at_the_first_gap_as_fcitx5_does(self):
        self.restore(fcitx5_backup(ToggleKey={"0": "Alt+z", "2": "Alt+x"}))
        self.assertEqual(self.settings()["ToggleKey"], "Alt+z")

    def test_empty_key_list_turns_the_key_off(self):
        for toggle in ({}, ""):
            with self.subTest(toggle):
                _, notes = self.restore(fcitx5_backup(ToggleKey=toggle))
                self.assertEqual(self.settings()["ToggleKey"], "")
                self.assertEqual(notes, [])

    def test_rules_come_back_as_the_mode_for_each_app(self):
        data = fcitx5_backup()
        data["rules"] = [{"App": "firefox", "Mode": "5"}, {"App": "kate", "Mode": "2"}]
        _, notes = self.restore(data)
        self.assertEqual(notes, [])
        self.assertEqual(
            read_text(self.paths.app_modes), backup.APP_MODES_HEADER + "firefox=5\nkate=2\n"
        )

    def test_former_emoji_picker_rules_are_sen(self):
        data = fcitx5_backup()
        data["rules"] = [{"App": "code", "Mode": "0"}, {"App": "kate", "Mode": "6"}]
        _, notes = self.restore(data)
        self.assertEqual(notes, [])
        self.assertEqual(
            read_text(self.paths.app_modes), backup.APP_MODES_HEADER + "code=0\nkate=6\n"
        )

    def test_unknown_rules_are_kept_and_reported(self):
        data = fcitx5_backup()
        data["rules"] = [{"App": "code", "Mode": "0"}, {"App": "kate", "Mode": "7"}]
        _, notes = self.restore(data)
        self.assertEqual(len(notes), 1)
        self.assertEqual(
            read_text(self.paths.app_modes), backup.APP_MODES_HEADER + "code=0\nkate=7\n"
        )

    def test_switches_come_back_for_each_app(self):
        data = fcitx5_backup()
        data["switches"] = [
            {"App": "kate", "Vietnamese": "False"},
            {"App": "firefox", "Vietnamese": True},
            {"App": "bad=name", "Vietnamese": "False"},
            {"App": "odd", "Vietnamese": "Maybe"},
        ]
        self.restore(data)
        self.assertEqual(
            read_text(self.paths.app_switches),
            "[Switches]\n[Switches/0]\nApp=kate\nVietnamese=False\n\n"
            "[Switches/1]\nApp=firefox\nVietnamese=True\n\n",
        )

    def test_rules_without_switches_clear_the_switches_as_fcitx5_does(self):
        write_text(
            self.paths.app_switches, "[Switches]\n[Switches/0]\nApp=kate\nVietnamese=False\n\n"
        )
        self.restore({"rules": [{"App": "kate", "Mode": "2"}]})
        self.assertEqual(read_text(self.paths.app_switches), "[Switches]\n")

    def test_switches_export_as_fcitx5_reads_them(self):
        write_bytes = backup.put
        write_bytes(
            self.paths.app_switches,
            b'[Switches/0]\nApp="My App"\nVietnamese=False\n\n[Switches/1]\nApp=\xff\nVietnamese=True\n\n'
            b"[Switches/3]\nApp=late\nVietnamese=True\n\n",
        )
        target = os.path.join(self.home, "out.json")
        backup.export(self.engine, self.paths, target)
        self.assertEqual(
            backup.load(target)["switches"],
            [{"App": "My App", "Vietnamese": "False"}, {"App": "\ufffd", "Vietnamese": "True"}],
        )

    def test_no_switches_write_no_file(self):
        self.restore({"switches": []})
        self.assertFalse(os.path.exists(self.paths.app_switches))

    def test_rules_that_would_break_the_file_are_skipped(self):
        data = fcitx5_backup()
        data["rules"] = [
            {"App": "a=b", "Mode": "5"},
            {"App": "x\ny", "Mode": "5"},
            {"App": "", "Mode": "5"},
            {"App": "#c", "Mode": "5"},
            {"App": "ok", "Mode": "5\nevil=2"},
        ]
        self.restore(data)
        self.assertFalse(os.path.exists(self.paths.app_modes))

    def test_empty_rules_clear_the_modes_picked_for_each_app(self):
        write_text(self.paths.app_modes, "firefox=5\n")
        self.restore({"rules": []})
        self.assertEqual(read_text(self.paths.app_modes), backup.APP_MODES_HEADER)

    def test_missing_parts_are_left_alone(self):
        before = self.files()
        _, notes = self.restore({"macros": []})
        after = self.files()
        self.assertEqual(notes, [])
        self.assertEqual(
            {p for p in before if before[p] != after[p]}, {self.paths.macros}, "only macros"
        )
        self.assertEqual(ini.read_list(ini.parse(read_text(self.paths.macros))[1], "Macro"), [])

    def test_a_macro_scope_goes_into_a_backup_and_comes_back(self):
        table = os.path.join(self.folder, "ngosen-macro-table.conf")
        text = "SymbolMacrosScoped=True\n[Macro/0]\nKey=eng\nValue=English\nScope=English\n\n[Macro/1]\nKey=>=\nValue=≥\n\n"
        write_text(table, text)
        target = os.path.join(self.home, "out.json")
        backup.export(self.engine, self.paths, target)
        data = backup.load(target)
        self.assertEqual(
            data["macros"],
            [{"Key": "eng", "Value": "English", "Scope": "English"}, {"Key": ">=", "Value": "≥"}],
        )
        write_text(table, "[Macro/0]\nKey=dt\nValue=điện thoại\n")
        self.restore(data)
        self.assertEqual(read_text(table), text)

    def test_a_scope_in_a_backup_of_the_fcitx5_edition_marks_the_table(self):
        table = os.path.join(self.folder, "ngosen-macro-table.conf")
        macros = [{"Key": ">=", "Value": "≥"}, {"Key": "eng", "Value": "x", "Scope": "English"}]
        self.restore({"macros": macros})
        self.assertEqual(ini.parse(read_text(table))[0], {"SymbolMacrosScoped": "True"})

    def test_undo_knows_the_table_the_engine_limited_after_the_restore(self):
        table = os.path.join(self.folder, "ngosen-macro-table.conf")
        macros = {"macros": [{"Key": ">=", "Value": "≥"}]}
        changes, _notes = backup.plan(macros, self.paths, self.engine)
        before = backup.replace(changes)
        limited = "SymbolMacrosScoped=True\n[Macro/0]\nKey=>=\nValue=≥\nScope=Vietnamese\n"
        write_text(table, limited)
        self.assertFalse(backup.undo(before, dict(changes)))
        backup.engine_limited_macros(changes, self.paths)
        self.assertTrue(backup.undo(before, changes))
        self.assertEqual(
            ini.read_list(ini.parse(read_text(table))[1], "Macro"), [("dt", "điện thoại")]
        )

    def test_a_backup_from_before_scopes_leaves_the_table_unmarked(self):
        table = os.path.join(self.folder, "ngosen-macro-table.conf")
        write_text(table, "SymbolMacrosScoped=True\n[Macro/0]\nKey=dt\nValue=điện thoại\n")
        # The engine then limits >= to Vietnamese typing, which is all that expanded it then.
        self.restore({"macros": [{"Key": ">=", "Value": "≥"}]})
        self.assertEqual(read_text(table), "[Macro/0]\nKey=>=\nValue=≥\n\n")

    def test_damaged_files_are_refused_before_anything_is_written(self):
        before = self.files()
        for data in (
            "{",
            "[]",
            {"meta": {}},
            {"dictionary": 5},
            {"config": [1]},
            {"macros": 5},
            {"macros": [{"Key": 1}]},
            {"macros": [{"Key": "vn", "Value": "Việt Nam", "Scope": "Vietnames"}]},
            {"rules": [1]},
            {"rules": [{"App": 1}]},
            {"switches": [1]},
            {"switches": [{"App": 1}]},
            {"config": {}, "keymaps": None},
            '{"dictionary": "\\ud800"}',
        ):
            with self.subTest(data):
                with self.assertRaises(ValueError):
                    backup.load(self.save(data))
        for config in ({"VietnameseOn": "Maybe"}, {"InputMethod": 5}, {"ToggleKey": [1]}):
            with self.subTest(config):
                with self.assertRaises(ValueError):
                    self.restore({"config": config})
        self.assertEqual(self.files(), before)

    def test_fcitx5_files_load(self):
        data = fcitx5_backup()
        self.assertEqual(backup.load(self.save(data)), data)

    def test_failure_at_each_step_puts_every_file_back(self):
        write_text(self.paths.keymaps, "[CustomKeymap/0]\nKey=a\nValue=b\n\n")
        before = self.files()
        data = fcitx5_backup(VietnameseOn="False")
        changes, _ = backup.plan(data, self.paths, self.engine)
        steps = sum(1 for path, new in changes.items() if new != before[path])
        self.assertEqual(steps, 5)
        for fail_at in range(steps):
            for after_write in (False, True):
                with self.subTest(fail_at=fail_at, after_write=after_write):
                    calls = []

                    def write(path, data, fail_at=fail_at, after_write=after_write):
                        calls.append(path)
                        if len(calls) - 1 == fail_at and after_write:
                            backup.put(path, data)
                        if len(calls) - 1 == fail_at:
                            raise OSError(28, "No space left on device")
                        backup.put(path, data)

                    with self.assertRaises(OSError):
                        backup.replace(changes, write)
                    self.assertEqual(self.files(), before)

    def test_files_that_cannot_be_put_back_are_named(self):
        changes, _ = backup.plan(fcitx5_backup(), self.paths, self.engine)
        calls = []

        def write(path, data):
            calls.append(path)
            if len(calls) > 1:
                raise OSError(5, "Input/output error")
            backup.put(path, data)

        with self.assertRaises(backup.RestoreError) as caught:
            backup.replace(changes, write)
        # The second write failed, so it may have happened or not.
        self.assertEqual(caught.exception.paths, calls[:2])

    def test_undo_puts_back_the_exact_bytes(self):
        write_text(self.paths.settings, "# mine\r\nFreeMarking=True\n\xff")
        before = self.files()
        snapshot, _ = self.restore(fcitx5_backup(VietnameseOn="False"))
        self.assertNotEqual(self.files(), before)
        backup.replace(snapshot)
        self.assertEqual(self.files(), before)
        self.assertFalse(os.path.exists(self.paths.english))
        self.assertFalse(os.path.exists(self.paths.keymaps))
        # And back to English, where the marker was there before.
        backup.put(self.paths.english, b"")
        before = self.files()
        snapshot, _ = self.restore(fcitx5_backup())
        self.assertFalse(os.path.exists(self.paths.english))
        backup.replace(snapshot)
        self.assertEqual(self.files(), before)

    def test_convert_key_list_goes_both_ways_as_in_fcitx5(self):
        self.restore(fcitx5_backup(ConvertKey={"0": "Control+Shift+F6"}))
        self.assertEqual(self.settings()["ConvertKey"], "Control+Shift+F6")
        target = os.path.join(self.home, "out.json")
        backup.export(self.engine, self.paths, target)
        self.assertEqual(backup.load(target)["config"]["ConvertKey"], {"0": "Control+Shift+F6"})

    def test_export_then_restore_gives_the_same_files(self):
        write_text(
            self.paths.settings,
            "InputMethod=VNI\nFreeMarking=False\nEnableMacro=True\nEnableDictionary=True\n"
            "EnableCustomKeymap=False\nDirectTyping=True\nToggleKey=Alt+z\n"
            "ModeMenuKey=Shift+asciitilde\n",
        )
        write_text(self.paths.keymaps, "[CustomKeymap/0]\nKey=a\nValue=b\n\n")
        write_text(self.paths.dictionary, "khô\ngà\n")
        write_text(self.paths.app_modes, backup.APP_MODES_HEADER + "firefox=5\ncode=0\n")
        write_text(
            self.paths.app_switches, "[Switches]\n[Switches/0]\nApp=kate\nVietnamese=False\n\n"
        )
        write_text(
            self.paths.teencode_apps, app_lists.apps_text(["kate"], app_lists.TEENCODE_APPS_HEADER)
        )
        backup.put(self.paths.english, b"")
        before = self.files()
        target = os.path.join(self.home, "out.json")
        backup.export(self.engine, self.paths, target)
        exported = backup.load(target)
        self.assertEqual(
            exported["rules"], [{"App": "firefox", "Mode": "5"}, {"App": "code", "Mode": "0"}]
        )
        self.assertEqual(exported["switches"], [{"App": "kate", "Vietnamese": "False"}])
        self.assertEqual(exported["teencode_apps"], [{"App": "kate"}])
        for name in backup.LEFT_OUT:
            self.assertNotIn(name, exported)
        self.assertEqual(exported["config"]["Mode"], "Sen")
        self.assertEqual(exported["config"]["ToggleKey"], {"0": "Alt+z"})
        self.assertEqual(exported["config"]["ModeMenuKey"], {"0": "Shift+asciitilde"})
        self.assertEqual(exported["config"]["VietnameseOn"], "False")
        self.assertNotIn("DirectTyping", exported["config"])

        self.restore(fcitx5_backup())
        self.assertNotEqual(self.files(), before)
        _, notes = self.restore(exported)
        self.assertEqual(len(notes), 1)  # Switching to English.
        self.assertEqual(self.files(), before)
        again = os.path.join(self.home, "again.json")
        backup.export(self.engine, self.paths, again)
        second = backup.load(again)
        del exported["meta"]["timestamp"], second["meta"]["timestamp"]
        self.assertEqual(second, exported)

    def test_shared_emoji_words_are_not_a_backup(self):
        # As the Emoji page of earlier releases and the fcitx5 edition export them.
        shared = {
            "meta": {"kind": "ngosen-emoji-words", "version": 1},
            "emoji_words": [{"Keyword": "sếp", "Emoji": "😂"}],
        }
        with self.assertRaises(ValueError) as caught:
            backup.load(self.save(shared))
        self.assertIn("emoji words", str(caught.exception))
        self.assertNotIn("Emoji page", str(caught.exception))

    def test_teencode_apps_round_trip(self):
        write_text(
            self.paths.teencode_apps,
            app_lists.apps_text(["discord"], app_lists.TEENCODE_APPS_HEADER),
        )
        target = os.path.join(self.home, "out.json")
        backup.export(self.engine, self.paths, target)
        exported = backup.load(target)
        self.assertEqual(exported["teencode_apps"], [{"App": "discord"}])
        exported["teencode_apps"] = [{"App": "zalo"}, {"App": "# not an app"}]
        self.restore(exported)
        text = read_text(self.paths.teencode_apps)
        self.assertTrue(text.startswith(app_lists.TEENCODE_APPS_HEADER))
        self.assertEqual(app_lists.parse_apps(text), ["zalo"])

    def test_latex_apps_round_trip(self):
        write_text(
            self.paths.latex_apps, app_lists.apps_text(["texstudio"], app_lists.LATEX_APPS_HEADER)
        )
        target = os.path.join(self.home, "out.json")
        backup.export(self.engine, self.paths, target)
        exported = backup.load(target)
        self.assertEqual(exported["latex_apps"], [{"App": "texstudio"}])
        exported["latex_apps"] = [{"App": "obsidian"}, {"App": "# not an app"}]
        self.restore(exported)
        text = read_text(self.paths.latex_apps)
        # The line the engine writes, so its next write changes nothing else.
        self.assertTrue(
            text.startswith(
                "# Apps where Ngó Sen turns LaTeX commands into symbols, one per line\n"
            )
        )
        self.assertEqual(app_lists.parse_apps(text), ["obsidian"])

    def test_a_backup_without_latex_apps_keeps_them(self):
        write_text(
            self.paths.latex_apps, app_lists.apps_text(["texstudio"], app_lists.LATEX_APPS_HEADER)
        )
        self.restore(fcitx5_backup())
        self.assertEqual(app_lists.parse_apps(read_text(self.paths.latex_apps)), ["texstudio"])

    def test_vim_apps_and_own_typing_round_trip(self):
        write_text(self.paths.vim_apps, app_lists.apps_text(["kitty"], per_app.VIM_APPS_HEADER))
        write_text(self.paths.input_method_apps, per_app.choices_text({"kate": "VNI"}))
        write_text(self.paths.charset_apps, per_app.choices_text({"kate": "TCVN3 (ABC)"}))
        before = self.files()
        target = os.path.join(self.home, "out.json")
        backup.export(self.engine, self.paths, target)
        exported = backup.load(target)
        # As the fcitx5 edition lists them, so either edition restores the other's.
        self.assertEqual(exported["vim_apps"], [{"App": "kitty"}])
        self.assertEqual(exported["input_method_apps"], [{"App": "kate", "Value": "VNI"}])
        self.assertEqual(exported["charset_apps"], [{"App": "kate", "Value": "TCVN3 (ABC)"}])
        for path in (self.paths.vim_apps, self.paths.input_method_apps, self.paths.charset_apps):
            write_text(path, "")
        self.restore(exported)
        for path in (self.paths.vim_apps, self.paths.input_method_apps, self.paths.charset_apps):
            self.assertEqual(self.files()[path], before[path])

    def test_a_backup_without_own_typing_keeps_it(self):
        write_text(self.paths.input_method_apps, per_app.choices_text({"kate": "VNI"}))
        self.restore(fcitx5_backup())
        text = read_text(self.paths.input_method_apps)
        self.assertEqual(per_app.choices(text), {"kate": "VNI"})

    def test_damaged_app_lists_are_refused(self):
        for name, items in (
            ("teencode_apps", [{"App": 1}]),
            ("latex_apps", [{"App": 1}]),
            ("vim_apps", [{"App": 1}]),
            ("input_method_apps", [{"App": "kate", "Value": 1}]),
            ("charset_apps", "kate"),
        ):
            with self.subTest(name=name):
                data = fcitx5_backup()
                data[name] = items
                with self.assertRaises(ValueError):
                    backup.load(self.save(data))

    def test_no_app_modes_file_exports_no_rules(self):
        target = os.path.join(self.home, "out.json")
        backup.export(self.engine, self.paths, target)
        self.assertNotIn("rules", backup.load(target))

    def test_export_without_own_dictionary(self):
        target = os.path.join(self.home, "out.json")
        backup.export(self.engine, self.paths, target)
        exported = backup.load(target)
        self.assertEqual(exported["dictionary"], "việt\n")
        self.assertEqual(
            exported["meta"]["components"],
            [
                "config",
                "macros",
                "keymaps",
                "switches",
                "teencode_apps",
                "latex_apps",
                "vim_apps",
                "input_method_apps",
                "charset_apps",
                "dictionary",
                "dictionary_added",
            ],
        )
        # The fcitx5 edition keeps its own per-app switches when it restores this.
        self.assertEqual(exported["meta"]["edition"], "ibus")
        self.assertEqual(exported["config"]["Mode"], "Sen")
        self.assertEqual(exported["config"]["VietnameseOn"], "True")
        # A list edited after the backup goes back to the packaged one.
        write_text(self.paths.dictionary, "việt\nkhô\n")
        self.restore(exported)
        self.assertFalse(os.path.exists(self.paths.dictionary))

    def test_restored_keymap_is_what_the_keymap_page_reads(self):
        self.assertEqual(self.paths.keymaps, self.store.keymap_file)
        write_text(self.paths.keymaps, "# mine\n[CustomKeymap/0]\nKey=a\nValue=DauHoi\n\n")
        self.restore(
            {"keymaps": [{"Key": "s", "Value": "DauSac"}, {"Key": "f", "Value": "DauHuyen"}]}
        )
        self.store.reload(self.engine)
        self.assertEqual(self.store.keymap, [("s", "DauSac"), ("f", "DauHuyen")])
        self.assertTrue(read_text(self.paths.keymaps).startswith("# mine\n"))
        # The page saving the same list changes nothing.
        self.assertFalse(self.store.set_keymap(self.store.keymap))

    def test_bundled_words_remove_the_own_file(self):
        write_text(self.paths.bundled_dictionary, "việt\nnam\n")
        write_text(self.paths.dictionary, "việt\nkhô\n")
        self.restore({"dictionary": "nam\n\nviệt\n"})
        self.assertFalse(os.path.exists(self.paths.dictionary))
        self.restore({"dictionary": "nam\nkhô\n"})
        self.assertEqual(read_text(self.paths.dictionary), "nam\nkhô\n")

    def test_undo_puts_the_teencode_apps_back(self):
        write_text(
            self.paths.teencode_apps,
            app_lists.apps_text(["discord"], app_lists.TEENCODE_APPS_HEADER),
        )
        data = fcitx5_backup()
        data["teencode_apps"] = [{"App": "zalo"}]
        changes, _ = backup.plan(data, self.paths, self.engine)
        snapshot = backup.replace(changes)
        self.assertEqual(app_lists.parse_apps(read_text(self.paths.teencode_apps)), ["zalo"])
        self.assertTrue(backup.undo(snapshot, changes))
        self.assertEqual(app_lists.parse_apps(read_text(self.paths.teencode_apps)), ["discord"])

    def test_a_backup_with_emoji_and_word_suggestions_restores_the_rest(self):
        folder = self.folder
        removed = [
            os.path.join(folder, name)
            for name in (
                "ngosen-emoji-words.conf",
                "ngosen-emoji-apps.conf",
                "ngosen-suggest-apps.conf",
            )
        ]
        before = self.files()
        data = old_backup()
        changes, notes = backup.plan(backup.load(self.save(data)), self.paths, self.engine)
        self.assertEqual(len(notes), 1)
        for part in ("emoji words", "apps with emoji", "apps with word suggestions"):
            self.assertIn(part, notes[0])
        snapshot = backup.replace(changes)
        self.assertEqual(self.settings()["InputMethod"], "VNI")
        self.assertEqual(self.settings()["FutureKey"], "kept")
        self.assertNotIn("EmojiSuggestions", self.settings())
        self.store.reload(self.engine)
        self.assertEqual(self.store.macros, [("kg", "khô gà")])
        self.assertEqual(app_lists.parse_apps(read_text(self.paths.teencode_apps)), ["discord"])
        self.assertEqual(app_lists.parse_apps(read_text(self.paths.latex_apps)), ["texstudio"])
        for path in removed:
            self.assertFalse(os.path.exists(path), path)
        self.assertTrue(backup.undo(snapshot, changes))
        self.assertEqual(self.files(), before)

    def test_a_removed_feature_turned_on_is_named(self):
        data = old_backup()
        for key in ("emoji_words", "emoji_apps", "suggest_apps"):
            data.pop(key, None)
        data["config"].update(
            EmojiSuggestions="False", YahooEmoticons="False", PhraseSuggestions="False"
        )
        _, notes = backup.plan(backup.load(self.save(data)), self.paths, self.engine)
        self.assertEqual(len(notes), 1, notes)
        self.assertIn("sayings", notes[0])
        self.assertNotIn("word suggestions", notes[0])

    def test_damaged_removed_parts_do_not_stop_a_restore(self):
        data = fcitx5_backup()
        data["emoji_words"] = [{"Keyword": 1, "Emoji": "😂"}]
        data["emoji_apps"] = ["kate"]
        data["suggest_apps"] = "zalo"
        changes, _notes = backup.plan(backup.load(self.save(data)), self.paths, self.engine)
        backup.replace(changes)
        self.assertEqual(self.settings()["InputMethod"], "VNI")

    def test_empty_removed_parts_are_not_mentioned(self):
        data = fcitx5_backup()
        data.update(emoji_words=[], emoji_apps=[], suggest_apps=[])
        self.assertEqual(backup.plan(data, self.paths, self.engine)[1], [])

    def test_undo_only_while_the_files_hold_the_restore(self):
        before = self.files()
        changes, _ = backup.plan(fcitx5_backup(VietnameseOn="False"), self.paths, self.engine)
        snapshot = backup.replace(changes)
        # The language switched back from the menu after the restore.
        backup.put(self.paths.english, None)
        changed = self.files()
        self.assertFalse(backup.undo(snapshot, changes))
        self.assertEqual(self.files(), changed)
        backup.put(self.paths.english, b"")
        self.assertTrue(backup.undo(snapshot, changes))
        self.assertEqual(self.files(), before)


class ChatShorthandBackupTest(UserFiles, unittest.TestCase):
    """The chat abbreviations turned off, which only the running engine holds."""

    def saved(self, ask):
        path = os.path.join(self.home, "out.json")
        backup.export(self.engine, self.paths, path, ask)
        return backup.load(path)

    def restore_with(self, data, ask):
        self.restore(data)
        return backup.restore_kept(data, ask)

    def test_abbreviations_turned_off_come_back(self):
        for here, there in ((["ko"], ["ae", "dc"]), (["ko"], []), ([], ["ko"])):
            with self.subTest(here=here, there=there):
                data = self.saved(ChatAsk(kept=there))
                self.assertEqual(sorted(data["kept_shorthand"]), sorted(there))
                self.assertIn("kept_shorthand", data["meta"]["components"])
                target = ChatAsk(kept=here)
                self.assertTrue(self.restore_with(data, target))
                self.assertEqual(target.kept, set(there))

    def test_a_fcitx5_backup_with_turned_off_abbreviations_then_undo(self):
        data = fcitx5_backup()
        data["kept_shorthand"] = ["ko", "dc"]
        target = ChatAsk(kept=["ae"])
        files = self.files()
        kept = backup.kept_shorthand(backup.load(self.save(data)), target)
        self.assertEqual(kept, ["ae"])
        before, _notes = self.restore(data)
        self.assertTrue(backup.restore_kept(data, target))
        self.assertEqual(target.kept, {"ko", "dc"})
        self.assertTrue(backup.undo(before, {path: backup.read_bytes(path) for path in before}))
        self.assertTrue(backup.restore_kept({"kept_shorthand": kept}, target))
        self.assertEqual(target.kept, {"ae"})
        self.assertEqual(self.files(), files)

    def test_a_backup_from_before_the_list_leaves_the_ones_here(self):
        data = backup.load(self.save(fcitx5_backup()))
        target = ChatAsk(kept=["ko"])
        self.assertIsNone(backup.kept_shorthand(data, target))
        self.assertTrue(self.restore_with(data, target))
        self.assertEqual(target.kept, {"ko"})
        self.assertEqual(target.asked, [])
        self.assertEqual(self.settings()["InputMethod"], "VNI")

    def test_no_running_engine_backs_up_no_list(self):
        self.assertNotIn("kept_shorthand", self.saved(ChatAsk(ran=False)))
        self.assertNotIn("kept_shorthand", self.saved(ChatAsk(missing=["ChatShorthandList"])))

    def test_an_engine_that_did_not_answer_writes_no_backup(self):
        path = os.path.join(self.home, "out.json")
        with self.assertRaises(ValueError):
            backup.export(self.engine, self.paths, path, ChatAsk(silent=True))
        self.assertFalse(os.path.exists(path))
        with self.assertRaises(OSError):
            backup.kept_shorthand({"kept_shorthand": []}, ChatAsk(silent=True))

    def test_an_abbreviation_that_could_not_be_changed_is_a_failure(self):
        self.assertFalse(backup.restore_kept({"kept_shorthand": ["ko"]}, ChatAsk(refuses="full")))
        self.assertFalse(backup.restore_kept({"kept_shorthand": ["ko"]}, ChatAsk(ran=False)))

    def test_an_engine_that_cannot_keep_one_loses_none(self):
        target = ChatAsk(kept=["ae"], missing=["KeepShorthandAsTyped"])
        for listed in (["ko"], []):
            self.assertFalse(backup.restore_kept({"kept_shorthand": listed}, target))
            self.assertEqual(target.kept, {"ae"}, listed)

    def test_a_table_that_could_not_be_read_is_not_an_empty_list(self):
        self.assertNotIn("kept_shorthand", self.saved(ChatAsk(table={})))
        self.assertFalse(backup.restore_kept({"kept_shorthand": ["ko"]}, ChatAsk(table={})))

    def test_a_damaged_list_is_refused_before_anything_changes(self):
        for listed in ([""], ["ko", " "], ["k\to"], ["ko\n"], ["ko\u200b"], ["ko\0"], [5], "ko"):
            with self.subTest(listed), self.assertRaises(ValueError):
                backup.load(self.save({"macros": [], "kept_shorthand": listed}))

    def test_a_backup_without_chat_or_menu_switches_keeps_the_values_here(self):
        self.engine = MenuEngine(self.folder)
        mine = {"ChatShorthand": "True", "ShowModeVim": "True", "ShowModeLatex": "False"}
        write_text(self.paths.settings, "".join(f"{k}={v}\n" for k, v in mine.items()))
        for version in ("10", "16"):
            with self.subTest(version):
                self.restore(fcitx5_backup(SettingsVersion=version))
                settings = self.settings()
                self.assertEqual({key: settings.get(key) for key in mine}, mine)
                self.assertNotIn("ShowModeTeencode", settings)


class UpgradeTest(unittest.TestCase):
    """A backup of an older fcitx5 edition restores as that edition upgrades its own settings."""

    def lines(self, from_here=False, **config):
        return backup._upgraded(config, from_here).get("CapitalizeStartOfText")

    def test_one_capital_switch_stood_for_lines_too(self):
        self.assertEqual(self.lines(from_here=True, AutoCapitalizeAfterPunctuation="True"), "True")
        self.assertEqual(
            self.lines(SettingsVersion=14, AutoCapitalizeAfterPunctuation="True"), "True"
        )
        stale = {"AutoCapitalizeAfterPunctuation": "False", "CapitalizeStartOfText": "True"}
        self.assertEqual(self.lines(SettingsVersion="14", **stale), "False")

    def test_an_fcitx5_backup_from_before_versions_says_nothing_about_lines(self):
        self.assertIsNone(self.lines(AutoCapitalizeAfterPunctuation="True"))

    def test_two_capital_switches_are_restored_as_they_are(self):
        two = {"AutoCapitalizeAfterPunctuation": "True", "CapitalizeStartOfText": "False"}
        for version in ({}, {"SettingsVersion": "15"}, {"SettingsVersion": "5"}):
            with self.subTest(version):
                self.assertEqual(self.lines(**version, **two), "False")


@unittest.skipUnless(CAN_RUN, "needs GTK 4, libadwaita and a display")
class WindowBackupTest(LearnedFiles, unittest.TestCase):
    def setUp(self):
        window.Adw.init()
        window.i18n._translation = Vietnamese()
        super().setUp()
        names = {"InputMethod": ["Telex", "VNI"], "OutputCharset": ["Unicode"]}
        # Not the user's running engine, which would not answer about this home.
        self.ask = ChatAsk()
        self.window = window.Window(
            None, self.store, names, "1.0.0", FakeSources(), self.engine, self.ask
        )

    def test_restore_then_undo(self):
        before = self.files()
        self.assertFalse(self.window.rows.rows["EnableCustomKeymap"].get_active())
        self.assertIsNone(self.window.restore_backup(self.save(fcitx5_backup())))
        self.assertEqual(self.window.toast.get_title(), "Restored from backup.json.")
        self.assertTrue(self.window.rows.rows["EnableCustomKeymap"].get_active())
        self.assertEqual(self.store.macros, [("kg", "khô gà")])
        self.assertEqual(self.store.keymap, [("z", "Tone0")])
        self.assertIsNotNone(self.window.keymap.list.get_row_at_index(0))
        self.window.toast.emit("button-clicked")
        self.assertEqual(self.files(), before)
        self.assertFalse(self.window.rows.rows["EnableCustomKeymap"].get_active())
        self.assertEqual(self.store.macros, [("dt", "điện thoại")])
        self.assertEqual(self.store.keymap, [])
        self.assertIsNone(self.window.keymap.list.get_row_at_index(0))

    def test_back_up_asks_about_learned_words_first(self):
        dialog = self.window.choose_backup_file()
        tick = dialog.get_extra_child()
        self.assertFalse(tick.get_active(), "left out unless ticked")
        with mock.patch.object(self.window, "_choose_backup_path") as chosen:
            dialog.emit("response", "cancel")
            chosen.assert_not_called()
            tick.set_active(True)
            dialog.emit("response", "export")
        chosen.assert_called_once_with(True)

    def test_back_up_with_learned_words(self):
        self.learn()
        target = os.path.join(self.home, "out.json")
        self.window.ask = self.learned_ask()
        self.window.export_backup(target)
        self.assertNotIn("learned", backup.load(target))
        self.window.export_backup(target, True)
        self.assertEqual(self.window.toast.get_title(), f"Backed up to {target}.")
        self.assertEqual(backup.load(target)["learned"]["dictionary"], SAVED)

    def test_restoring_learned_words_is_said_apart_from_undo(self):
        self.window.ask = ask = self.learned_ask()
        before = self.files()
        data = fcitx5_backup()
        data["learned"] = {"dictionary": SAVED, "my_words": ""}
        self.window.restore_backup(self.save(data))
        self.assertIn(("ImportLearned", SAVED), ask.asked)
        self.assertEqual(
            self.window.toast.get_title(),
            "Restored from backup.json. Learned words added; Undo leaves them.",
        )
        self.window.toast.emit("button-clicked")
        self.assertEqual(self.files(), before)

    def test_learned_words_not_taken_in_say_why(self):
        self.window.ask = ask = self.learned_ask()
        ask.answers["ImportLearned"] = ("closed", "")
        data = fcitx5_backup()
        data["learned"] = {"dictionary": SAVED, "my_words": ""}
        self.window.restore_backup(self.save(data))
        self.assertEqual(
            self.window.toast.get_title(),
            "Restored from backup.json. Turn on learning, then add them again.",
        )

    def test_losses_are_asked_about_first(self):
        before = self.files()
        path = self.save(fcitx5_backup(Mode="Vim"))
        dialog = self.window.restore_backup(path)
        self.assertIn("Vim", dialog.get_body())
        self.assertEqual(self.files(), before)
        dialog.emit("response", "cancel")
        self.assertEqual(self.files(), before)
        self.window.restore_backup(path).emit("response", "restore")
        self.assertNotEqual(self.files(), before)
        self.assertEqual(self.window.toast.get_title(), "Restored from backup.json.")

    def test_undo_skipped_after_a_later_change(self):
        self.window.restore_backup(self.save(fcitx5_backup()))
        undo = self.window.toast
        self.window.save("EnableMacro", "False")
        changed = self.files()
        undo.emit("button-clicked")
        self.assertEqual(self.files(), changed)
        self.assertIn("nothing was undone", self.window.toast.get_title())

    def test_gnome_shortcuts_are_not_restored_as_switch_keys(self):
        path = self.save(fcitx5_backup(ToggleKey={"0": "Super+space", "1": "Alt+z"}))
        dialog = self.window.restore_backup(path)
        self.assertIn("Super+Space", dialog.get_body())
        dialog.emit("response", "restore")
        self.assertEqual(self.settings()["ToggleKey"], "Alt+z")

    def test_file_dialog_errors(self):
        def fail(code):
            def finish(_result):
                raise window.GLib.Error.new_literal(window.Gtk.dialog_error_quark(), "boom", code)

            return finish

        used = []
        self.window._on_file(None, None, fail(window.Gtk.DialogError.DISMISSED), used.append)
        self.assertIsNone(self.window.toast)
        self.window._on_file(None, None, fail(window.Gtk.DialogError.FAILED), used.append)
        self.assertIn("boom", self.window.toast.get_title())
        self.assertEqual(used, [])

    def test_damaged_file_changes_nothing(self):
        before = self.files()
        self.window.restore_backup(self.save('{"config": [1]}'))
        self.assertIn("Nothing was changed", self.window.toast.get_title())
        self.assertEqual(self.files(), before)

    def test_a_backup_with_removed_parts_names_them_and_undoes(self):
        before = self.files()
        dialog = self.window.restore_backup(self.save(old_backup()))
        self.assertIn("apps with emoji", dialog.get_body())
        self.assertEqual(self.files(), before)
        dialog.emit("response", "restore")
        self.assertEqual(self.window.toast.get_title(), "Restored from backup.json.")
        self.assertEqual(self.store.macros, [("kg", "khô gà")])
        self.window.toast.emit("button-clicked")
        self.assertEqual(self.files(), before)

    def test_undoing_a_restore_brings_back_the_abbreviations_turned_off(self):
        ask, win = self.ask, self.window
        ask.kept = {"ko"}
        target = os.path.join(self.home, "out.json")
        win.export_backup(target)
        ask.kept = {"ae"}
        files = self.files()
        self.assertIsNone(win.restore_backup(target))
        self.assertEqual(win.toast.get_title(), "Restored from out.json.")
        self.assertEqual(ask.kept, {"ko"})
        win.toast.emit("button-clicked")
        self.assertEqual(ask.kept, {"ae"})
        self.assertEqual(self.files(), files)

    def test_an_undo_the_engine_did_not_take_can_be_tried_again(self):
        ask, win = self.ask, self.window
        ask.kept = {"ko"}
        target = os.path.join(self.home, "out.json")
        win.export_backup(target)
        ask.kept = {"ae"}
        win.restore_backup(target)
        ask.refuses = "busy"
        win.toast.emit("button-clicked")
        self.assertIn("abbreviations", win.toast.get_title())
        self.assertEqual(ask.kept, {"ko"})
        ask.refuses = ""
        win.toast.emit("button-clicked")
        self.assertEqual(ask.kept, {"ae"})

    def test_a_restore_shows_the_abbreviations_it_turned_off(self):
        shown = []
        self.window.chat_shorthand.show = lambda: shown.append(True)
        data = fcitx5_backup()
        data["kept_shorthand"] = ["ko"]
        self.window.restore_backup(self.save(data))
        self.assertTrue(shown)

    def test_abbreviations_the_engine_did_not_take_are_said(self):
        self.ask.refuses = "disk full"
        win = self.window
        data = fcitx5_backup()
        data["kept_shorthand"] = ["ko"]
        win.restore_backup(self.save(data))
        self.assertIn("abbreviations", win.toast.get_title())
        self.assertEqual(self.store.macros, [("kg", "khô gà")])

    def test_back_up(self):
        target = os.path.join(self.home, "out.json")
        self.window.export_backup(target)
        self.assertEqual(self.window.toast.get_title(), f"Backed up to {target}.")
        self.assertEqual(backup.load(target)["macros"], [{"Key": "dt", "Value": "điện thoại"}])


@unittest.skipUnless(os.environ.get("NGOSEN_IBUS_ENGINE"), "needs the built engine")
class EngineBackupTest(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        for name in ("CONFIG", "DATA", "STATE"):
            os.environ[f"XDG_{name}_HOME"] = os.path.join(self.home, name.lower())
        self.engine = Engine(os.environ["NGOSEN_IBUS_ENGINE"])
        self.store = Store(self.engine)
        self.paths = backup.Paths(self.store)

    def test_usable_toggle_keys_are_the_ones_the_engine_switches_with(self):
        names = ["Control+Shift_L", "Shift_L", "F12", "a", "Alt+z", "Super+space", "Foo+a", ""]
        self.assertEqual(
            self.engine.usable_toggle_keys(names), {"Control+Shift_L", "Alt+z", "Super+space"}
        )

    def test_engine_reads_a_restored_fcitx5_backup(self):
        data = fcitx5_backup(Mode="OFF", ToggleKey={"0": "Shift_L", "1": "Alt+z"})
        changes, notes = backup.plan(data, self.paths, self.engine)
        backup.replace(changes)
        self.assertEqual(len(notes), 1)
        settings = self.engine.settings()
        self.assertEqual(settings["DirectTyping"], "True")
        self.assertEqual(settings["ToggleKey"], "Alt+z")
        self.assertEqual(settings["InputMethod"], "VNI")
        self.assertEqual(settings["EnableCustomKeymap"], "True")

    def test_a_backup_with_removed_menu_settings_still_restores(self):
        removed = {
            "ShortcutOff": "x",
            "ShowModeSen": "False",
            "ModeOrder": "Off,Sen",
            "CycleModeKey": {"0": "Control+grave"},
            "BackspaceRemovesTone": "True",
            "ShowMenuCharset": "False",
        }
        data = fcitx5_backup(ShowModeVim="False", FreeMarking="False", **removed)
        changes, notes = backup.plan(data, self.paths, self.engine)
        backup.replace(changes)
        self.assertEqual(notes, [])
        written = ini.parse(read_text(self.paths.settings))[0]
        for key in removed:
            self.assertNotIn(key, written)
        settings = self.engine.settings()
        self.assertEqual(settings["InputMethod"], "VNI")
        self.assertEqual(settings["ShowModeVim"], "False")
        self.assertEqual(settings["FreeMarking"], "False")

    def test_a_backup_without_chat_or_menu_switches_keeps_the_values_here(self):
        mine = {"ChatShorthand": "True", "ShowModeVim": "True", "ShowModeTeencode": "False"}
        self.engine.settings()
        text = read_text(self.paths.settings)
        for key, value in mine.items():
            text = ini.set_value(text, key, value)
        write_text(self.paths.settings, text)
        for version in ("10", "16"):
            with self.subTest(version):
                backup.replace(
                    backup.plan(fcitx5_backup(SettingsVersion=version), self.paths, self.engine)[0]
                )
                settings = self.engine.settings()
                self.assertEqual({key: settings[key] for key in mine}, mine)
                self.assertEqual(settings["ShowModeLatex"], "False")
                self.assertEqual(settings["InputMethod"], "VNI")

    def test_export_round_trip_through_the_engine(self):
        backup.replace(backup.plan(fcitx5_backup(), self.paths, self.engine)[0])
        target = os.path.join(self.home, "out.json")
        backup.export(self.engine, self.paths, target)
        exported = backup.load(target)
        before = {p: backup.read_bytes(p) for p in (self.paths.settings, self.paths.macros)}
        backup.replace(backup.plan(fcitx5_backup(Mode="Preedit"), self.paths, self.engine)[0])
        backup.replace(backup.plan(exported, self.paths, self.engine)[0])
        self.assertEqual({p: backup.read_bytes(p) for p in before}, before)
        # Every key the engine reads, under the fcitx5 edition's names.
        expected = set(self.engine.settings()) - {"DirectTyping"} | {"Mode", "VietnameseOn"}
        self.assertEqual(set(exported["config"]), expected)


if __name__ == "__main__":
    unittest.main()
