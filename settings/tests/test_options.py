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
        # This edition has no emoji suggestions, suggestion box or sayings.
        for key in ("EmojiSuggestions", "EmojiOfferAt", "EmojiPlacement", "YahooEmoticons"):
            self.assertNotIn(key, options.CHOICES)
            self.assertNotIn(key, options.LABELS)
        for key in ("PhraseSuggestions", "GuessSayings", "ShortcutEmoji", "ShowModeSuggest"):
            self.assertNotIn(key, options.LABELS)
        for key in ("WideFixing", "DdFreeStyle", "CapitalizeStartOfText"):
            self.assertNotIn(key, options.LABELS)

    def test_new_switches(self):
        for key in ("FixTypos",):
            self.assertTrue(options.is_switch(key), key)
            self.assertIn(key, options.LABELS)


class DependsTest(unittest.TestCase):
    def test_terminals_need_either_switch(self):
        self.assertEqual(
            set(options.controllers("GuessInTerminals")), {"GuessDiacritics", "FixTypos"}
        )

    def test_learning_needs_neither_switch(self):
        self.assertEqual(tuple(options.controllers("LearnDiacritics")), ())

    def test_every_controller_is_shown(self):
        shown = {key for _title, keys in options.GUESSING_GROUPS for key in keys}
        shown |= set(options.CHAT_SHORTHAND_SWITCHES)
        for key in options.DEPENDS:
            for other in options.controllers(key):
                self.assertIn(other, shown, key)


class ModeOrderTest(unittest.TestCase):
    """As fcitx5's groupedModeOrder: typing styles first, each group in its saved order."""

    def test_the_old_default_puts_off_with_the_styles(self):
        self.assertEqual(
            options.mode_order("Sen,Preedit,Emoji,Suggest,Teencode,Off,Vim"),
            ["Sen", "Preedit", "Off", "Teencode", "Vim", "Latex"],
        )

    def test_missing_modes_go_last_in_their_group_and_unknown_ones_go(self):
        self.assertEqual(
            options.mode_order("Latex,Off,Bogus,Vim,Off"),
            ["Off", "Sen", "Preedit", "Latex", "Vim", "Teencode"],
        )
        self.assertEqual(options.mode_order(""), list(options.MODE_TITLES))

    def test_hidden_switches_name_the_setting_to_open(self):
        self.assertEqual(options.hidden_note("Teencode", {})[1], "AutoNonVnRestore")
        self.assertIsNone(options.hidden_note("Teencode", {"AutoNonVnRestore": "True"}))
        self.assertIsNone(options.hidden_note("Latex", {}))


if __name__ == "__main__":
    unittest.main()
