# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""How many keys the Quick typing page says its settings save, as in the fcitx5 edition."""

import itertools
import unittest

from ngosen_settings import key_savings, options


def total(**values):
    return key_savings.total(values.get)


class KeySavingsTest(unittest.TestCase):
    def test_the_settings_are_those_of_the_page(self):
        groups = dict(options.QUICK_GROUPS)
        self.assertEqual(
            key_savings.KEYS,
            (*groups[options.TYPING_KEYS_GROUP], *groups[options.SHORT_TYPING_GROUP]),
        )

    def test_short_typing_switches_are_switches(self):
        for key in key_savings.SHORT_TYPING_KEYS:
            self.assertTrue(options.is_switch(key), key)
            self.assertIn(key, options.LABELS)
            self.assertIn(key, options.HINTS)

    def test_totals(self):
        for on, percent in (
            ({}, 0),
            ({"W2U": "Disabled", "ShortFinals": "False"}, 0),
            ({"W2U": "Non-Start"}, 1),
            ({"W2U": "Everywhere", "BracketTransform": "Non-Start"}, 2),
            ({"ShortFinals": "True"}, 3),
            ({"ShortOnsets": "True"}, 3),
            ({"W2U": "Non-Start", "ShortFinals": "True"}, 4),
            ({"W2U": "Non-Start", **dict.fromkeys(key_savings.SHORT_TYPING_KEYS, "True")}, 6),
        ):
            self.assertEqual(total(**on), percent, on)

    def test_turning_one_more_on_never_lowers_the_total(self):
        for states in itertools.product((False, True), repeat=len(key_savings.KEYS)):
            on = {key: "True" for key, state in zip(key_savings.KEYS, states) if state}
            for key in key_savings.KEYS:
                self.assertGreaterEqual(total(**{**on, key: "True"}), total(**on))

    def test_lines_only_for_telex_and_vni(self):
        values = {"InputMethod": "Telex", "W2U": "Non-Start", "ShortFinals": "True"}
        self.assertEqual(
            key_savings.savings_line(values.get),
            "You now press about 4% fewer keys than typing every word in full.",
        )
        self.assertEqual(
            key_savings.short_typing_line(values.get), "Words typed in full still come out right."
        )
        self.assertTrue(
            key_savings.hint("ShortFinals", values.get).endswith(
                "Saves about 3% of the keys.\nkhoog → không    ah → anh"
            )
        )
        values["InputMethod"] = "VNI"
        self.assertTrue(
            key_savings.hint("ShortFinals", values.get).endswith("\nkho6g → không    ah → anh")
        )
        values["InputMethod"] = "VIQR"
        self.assertEqual(key_savings.savings_line(values.get), "")
        self.assertIn("choose Telex or VNI", key_savings.short_typing_line(values.get))
        self.assertNotIn("Saves about", key_savings.hint("ShortFinals", values.get))

    def test_vni_hints_give_vni_keys(self):
        values = {"InputMethod": "VNI"}
        self.assertIn("kho6g", key_savings.hint("ShortFinals", values.get))
        self.assertIn("fai3", key_savings.hint("ShortOnsets", values.get))
        self.assertIn("khoog", key_savings.hint("ShortFinals", {"InputMethod": "Telex"}.get))
        self.assertIn("m[2", key_savings.hint("BracketTransform", values.get))
        self.assertIn("m[f", key_savings.hint("BracketTransform", {"InputMethod": "Telex"}.get))


if __name__ == "__main__":
    unittest.main()
