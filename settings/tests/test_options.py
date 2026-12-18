# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
import unittest

from ngosen_settings import options


def values(key):
    return [value for value, _label in options.CHOICES[key]]


class ChoicesTest(unittest.TestCase):
    """The engine reads these as fcitx5 stores them: by their English names."""

    def test_choices_fcitx5_removed_are_gone(self):
        for key in ("KeepAfter", "EmojiPickKeys", "EmojiShown", "GuessFixStrength", "WordPhrases"):
            self.assertNotIn(key, options.CHOICES)
            self.assertNotIn(key, options.LABELS)
        for key in ("WideFixing", "DdFreeStyle", "CapitalizeStartOfText"):
            self.assertNotIn(key, options.LABELS)

    def test_new_switches(self):
        for key in ("FixTypos", "EmojiBuiltinWords"):
            self.assertTrue(options.is_switch(key), key)
            self.assertIn(key, options.LABELS)


class DependsTest(unittest.TestCase):
    def test_terminals_need_either_switch(self):
        self.assertEqual(
            set(options.controllers("GuessInTerminals")), {"GuessDiacritics", "FixTypos"}
        )

    def test_phrases_need_any_switch_that_opens_the_table(self):
        # The core suggests with fixing typos or learning alone too, as the fcitx5 window shows.
        self.assertEqual(
            set(options.controllers("PhraseSuggestions")),
            {"GuessDiacritics", "FixTypos", "LearnDiacritics"},
        )

    def test_learning_needs_neither_switch(self):
        self.assertEqual(tuple(options.controllers("LearnDiacritics")), ())

    def test_extra_emoji_words_need_the_built_in_ones(self):
        for key in ("YahooEmoticons", "EnglishEmojiKeywords"):
            self.assertEqual(options.controllers(key), ("EmojiBuiltinWords",), key)

    def test_every_controller_is_shown(self):
        shown = {key for _title, keys in options.GUESSING_GROUPS for key in keys}
        shown |= set(options.EMOJI_SETTINGS) | set(options.CHAT_SHORTHAND_SWITCHES)
        for key in options.DEPENDS:
            for other in options.controllers(key):
                self.assertIn(other, shown, key)


class ModeOrderTest(unittest.TestCase):
    """As fcitx5's groupedModeOrder: typing styles first, each group in its saved order."""

    def test_the_old_default_puts_off_with_the_styles(self):
        self.assertEqual(
            options.mode_order("Sen,Preedit,Emoji,Suggest,Teencode,Off,Vim"),
            ["Sen", "Preedit", "Off", "Emoji", "Suggest", "Teencode", "Vim", "Latex"],
        )

    def test_missing_modes_go_last_in_their_group_and_unknown_ones_go(self):
        self.assertEqual(
            options.mode_order("Latex,Off,Bogus,Vim,Off"),
            ["Off", "Sen", "Preedit", "Latex", "Vim", "Emoji", "Suggest", "Teencode"],
        )
        self.assertEqual(options.mode_order(""), list(options.MODE_TITLES))

    def test_hidden_switches_name_the_setting_to_open(self):
        self.assertEqual(options.hidden_note("Emoji", {})[1], "EmojiSuggestions")
        self.assertIsNone(options.hidden_note("Emoji", {"EmojiSuggestions": "True"}))
        self.assertIsNone(options.hidden_note("Suggest", {"LearnDiacritics": "True"}))
        self.assertIsNone(options.hidden_note("Latex", {}))


class PickExampleTest(unittest.TestCase):
    def test_keys_then_digits(self):
        self.assertEqual(options.emoji_pick_example(("😂", "🤣", "😄")), "; 😂  Tab 🤣  1. 😄")


if __name__ == "__main__":
    unittest.main()
