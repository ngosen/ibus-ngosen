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
        for key in ("WideFixing", "DdFreeStyle"):
            self.assertNotIn(key, options.LABELS)

    def test_new_switches(self):
        for key in ("FixMisspellings", "FixTypos"):
            self.assertTrue(options.is_switch(key), key)
            self.assertIn(key, options.LABELS)


class DependsTest(unittest.TestCase):
    def test_terminal_abbreviations_need_chat_abbreviations(self):
        self.assertEqual(tuple(options.controllers("ChatShorthandInTerminals")), ("ChatShorthand",))

    def test_learning_needs_neither_switch(self):
        self.assertEqual(tuple(options.controllers("LearnDiacritics")), ())

    def test_every_controller_is_shown(self):
        groups = (
            options.TYPING_GROUPS,
            options.BIAN_GROUPS,
            options.QUICK_GROUPS,
            options.ADVANCED_GROUPS,
            options.CONVERT_GROUPS,
        )
        shown = {key for pages in groups for _title, keys in pages for key in keys}
        shown |= set(options.CHAT_SHORTHAND_SWITCHES)
        for key in options.DEPENDS:
            for other in options.controllers(key):
                self.assertIn(other, shown, key)


if __name__ == "__main__":
    unittest.main()
