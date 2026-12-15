# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
import unittest

from ngosen_settings import options


def values(key):
    return [value for value, _label in options.CHOICES[key]]


class ChoicesTest(unittest.TestCase):
    """The engine reads these as fcitx5 stores them: by their English names."""

    def test_keep_after(self):
        self.assertEqual(values("KeepAfter"), ["Once", "Two times", "Three times"])

    def test_emoji_pick_keys(self):
        self.assertEqual(
            values("EmojiPickKeys"),
            [
                "; the first, Tab the second",
                "Tab the first, ; the second",
                "; the first",
                "Tab the first",
                "Tab numbers them, then a digit",
            ],
        )
        self.assertIn(options.EMOJI_TAB_NUMBERS, values("EmojiPickKeys"))

    def test_emoji_shown(self):
        self.assertEqual(values("EmojiShown"), ["1", "2", "3", "4", "5"])

    def test_new_switches(self):
        for key in ("FixTypos", "EmojiBuiltinWords"):
            self.assertTrue(options.is_switch(key), key)
            self.assertIn(key, options.LABELS)


class DependsTest(unittest.TestCase):
    def test_fixing_needs_fix_typos(self):
        for key in ("GuessFixStrength", "WideFixing"):
            self.assertEqual(options.controllers(key), ("FixTypos",), key)

    def test_terminals_need_either_switch(self):
        self.assertEqual(
            set(options.controllers("GuessInTerminals")), {"GuessDiacritics", "FixTypos"}
        )

    def test_phrases_need_any_switch_that_opens_the_table(self):
        # The core suggests with fixing typos or learning alone too, as the fcitx5 window shows.
        self.assertEqual(
            set(options.controllers("WordPhrases")),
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


class PickExampleTest(unittest.TestCase):
    def test_keys_then_digits(self):
        emoji = ("😂", "🤣", "😄")
        example = options.emoji_pick_example
        self.assertEqual(example("; the first, Tab the second", emoji), "; 😂  Tab 🤣  1. 😄")
        self.assertEqual(example("Tab the first, ; the second", emoji), "Tab 😂  ; 🤣  1. 😄")
        self.assertEqual(example("; the first", emoji), "; 😂  1. 🤣  2. 😄")
        # A value saved by hand shows the default keys.
        self.assertEqual(example("Klingon", emoji), "; 😂  Tab 🤣  1. 😄")


if __name__ == "__main__":
    unittest.main()
