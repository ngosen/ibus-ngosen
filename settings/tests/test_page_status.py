# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The lines a page shows about whether what it holds is in use, as in the fcitx5 edition."""

import unittest

from ngosen_settings import page_status
from ngosen_settings import system_check as sc

from tests.test_system_check import facts


class RunningTest(unittest.TestCase):
    def test_running_names_the_input_method(self):
        self.assertTrue(sc.ready(facts()))
        self.assertEqual(
            page_status.running_line(facts(), "Telex"), "Ngó Sen is running, typing Telex."
        )

    def test_typing_english_still_counts_as_running(self):
        # Another source in use, or Ngó Sen switched to English, says nothing of whether it runs.
        self.assertTrue(sc.ready(facts(current_engine="xkb:us::eng")))

    def test_not_running_when_a_step_it_needs_is_missing(self):
        for name, missing in (
            ("IBus stopped", facts(ibus_running=False)),
            ("fcitx5 has the session", facts(ibus_running=False, fcitx_owns_session=True)),
            ("IBus does not know the engine", facts(engine_known=False)),
            ("not a GNOME input source", facts(in_gnome_sources=False)),
            ("not in the IBus list", facts(in_gnome_sources=None, in_ibus_engines=False)),
        ):
            with self.subTest(name):
                self.assertFalse(sc.ready(missing))
                self.assertEqual(
                    page_status.running_line(missing, "Telex"), "Ngó Sen is not running."
                )

    def test_no_claim_when_ibus_gave_no_engine_list(self):
        # IBus timed out or printed nothing: whether Ngó Sen runs is not known.
        self.assertEqual(page_status.running_line(facts(engine_list_read=False), "Telex"), "")

    def test_outside_gnome_an_unknown_list_does_not_stop_it(self):
        self.assertTrue(sc.ready(facts(env={}, in_gnome_sources=None, in_ibus_engines=None)))
        self.assertTrue(sc.ready(facts(in_gnome_sources=None, in_ibus_engines=True)))

    def test_an_engine_from_before_the_update_still_runs(self):
        self.assertTrue(sc.ready(facts(engine_replaced=True)))


class NotInUseTest(unittest.TestCase):
    def test_dictionary_needs_its_switch_and_auto_restore(self):
        line = page_status.dictionary_line
        on = {"EnableDictionary": "True", "AutoNonVnRestore": "True"}
        self.assertEqual(line(on.get), "")
        self.assertEqual(
            line({**on, "AutoNonVnRestore": "False"}.get),
            "Not in use now: turn on Auto Restore Invalid Words.",
        )
        self.assertEqual(
            line({"EnableDictionary": "False", "AutoNonVnRestore": "False"}.get),
            "Not in use now: turn on Custom Dictionary, Auto Restore Invalid Words.",
        )
        # A value the engine did not give is not taken for off.
        self.assertEqual(line({}.get), "")

    def test_keymap_needs_its_switch_and_custom(self):
        line = page_status.keymap_line
        self.assertEqual(line({"InputMethod": "Custom", "EnableCustomKeymap": "True"}.get), "")
        self.assertEqual(
            line({"InputMethod": "Custom", "EnableCustomKeymap": "False"}.get),
            "Not in use now: turn on Custom Keymap.",
        )
        self.assertEqual(
            line({"InputMethod": "Telex", "EnableCustomKeymap": "True"}.get),
            "Not in use now: choose Custom in Input Method.",
        )
        self.assertEqual(
            line({"InputMethod": "Telex", "EnableCustomKeymap": "False"}.get),
            "Not in use now: turn on Custom Keymap and choose Custom in Input Method.",
        )


if __name__ == "__main__":
    unittest.main()
