# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
import unittest

from ngosen_settings import macro_templates
from ngosen_settings.macro_templates import MOST_CHARS, Macro, Templates

KG = Macro("kg", "khô gà")
BANK = Macro("stk", "VCB 0123\nNGUYEN VAN A")


class Saved:
    def __init__(self, *macros):
        self.saved = list(macros)
        self.fails = False
        self.said = []

    def macros(self):
        return list(self.saved)

    def put(self, macros, text):
        if self.fails:
            return False
        self.saved = list(macros)
        self.said.append(text)
        return True


class TemplatesTest(unittest.TestCase):
    def setUp(self):
        self.store = Saved(KG, BANK)
        self.templates = Templates(self.store)

    def test_a_whole_draft_is_saved_at_the_end(self):
        draft = self.templates.add()
        self.assertIsNone(self.templates.commit(draft))
        draft.key = "hen"
        self.assertIsNone(self.templates.commit(draft))
        draft.text = "Mai em ghé.\r\n\t9 giờ nhé.\n"
        self.assertTrue(self.templates.commit(draft))
        self.assertEqual(self.store.saved, [KG, BANK, Macro("hen", "Mai em ghé.\n\t9 giờ nhé.")])
        self.assertIsNone(self.templates.commit(draft))
        self.assertEqual(self.store.said, ["Saved “hen”."])

    def test_an_edit_keeps_its_place_and_renames(self):
        draft = self.templates.find("KG")
        draft.key, draft.text = "khoga", "khô gà lá chanh"
        self.assertTrue(self.templates.commit(draft))
        self.assertEqual([m.key for m in self.store.saved], ["khoga", "stk"])

    def test_a_key_already_in_the_list_is_not_saved_over_the_other(self):
        draft = self.templates.add("KG", "một ký")
        self.assertIn("KG", self.templates.problem(draft))
        self.assertIsNone(self.templates.commit(draft))
        self.assertEqual(self.store.saved, [KG, BANK])
        self.assertEqual(self.templates.unsaved(), [draft])

    def test_keys_that_differ_only_in_case_are_edited_apart(self):
        self.store.saved = [Macro("hn", "Hà Nội"), Macro("HN", "HANOI")]
        self.templates.sync()
        upper = self.templates.find("HN")
        upper.text = "Hanoi"
        self.templates.sync()
        self.assertIs(self.templates.find("HN"), upper)
        self.assertTrue(self.templates.commit(upper))
        self.assertEqual(self.store.saved, [Macro("hn", "Hà Nội"), Macro("HN", "Hanoi")])
        lower = self.templates.find("hn")
        lower.key = "HN"
        self.assertIsNone(self.templates.commit(lower))

    def test_a_key_that_cannot_be_typed_is_not_saved(self):
        draft = self.templates.add("a b", "x")
        self.assertIn("no spaces", self.templates.problem(draft))
        self.assertIsNone(self.templates.commit(draft))

    def test_a_long_text_waits_until_it_is_shorter(self):
        draft = self.templates.add("dai", "a" * (MOST_CHARS + 5))
        self.assertIn("5", self.templates.text_problem(draft))
        self.assertIsNone(self.templates.commit(draft))
        draft.text = "a" * MOST_CHARS
        self.assertTrue(self.templates.commit(draft))

    def test_a_longer_text_saved_before_can_change_but_not_grow(self):
        self.store.saved.append(Macro("cu", "a" * 3000))
        self.templates.sync()
        draft = self.templates.find("cu")
        draft.text = "b" + "a" * 2999
        self.assertTrue(self.templates.commit(draft))
        draft.text += "a"
        self.assertIsNone(self.templates.commit(draft))

    def test_a_failed_save_keeps_the_draft(self):
        self.store.fails = True
        draft = self.templates.find("kg")
        draft.text = "khác"
        self.assertIs(self.templates.commit(draft), False)
        self.assertEqual(self.templates.unsaved(), [draft])
        self.assertFalse(self.templates.remove(draft))
        self.assertIn(draft, self.templates.drafts)

    def test_line_breaks_around_a_text_stay_until_it_is_edited(self):
        self.store.saved.append(Macro("sig", "\nVCB\nname\n"))
        self.templates.sync()
        draft = self.templates.find("sig")
        self.assertFalse(draft.is_changed())
        draft.scope = "English"
        self.templates.commit(draft)
        self.assertEqual(self.store.saved[-1], Macro("sig", "\nVCB\nname\n", "English"))
        draft.text = "VCB\nnew\n"
        self.templates.commit(draft)
        self.assertEqual(self.store.saved[-1].text, "VCB\nnew")

    def test_a_text_saved_trimmed_is_no_edit_later(self):
        draft = self.templates.find("kg")
        draft.text = "khô bò\n"
        self.templates.commit(draft)
        draft.key = "stk"
        self.store.saved[0] = Macro("kg", "từ tệp")
        self.templates.sync()
        self.assertEqual(draft.text, "từ tệp")

    def test_a_change_elsewhere_keeps_what_is_typed_here(self):
        typed, new = self.templates.find("kg"), self.templates.add("moi", "")
        typed.text = "đang gõ"
        self.store.saved = [Macro("kg", "khác", "English"), Macro("hn", "Hà Nội")]
        self.templates.sync()
        self.assertEqual([d.key for d in self.templates.drafts], ["kg", "hn", "moi"])
        self.assertIs(self.templates.find("kg"), typed)
        self.assertEqual((typed.text, typed.scope), ("đang gõ", "English"))
        self.assertIn(new, self.templates.drafts)

    def test_an_edited_macro_removed_elsewhere_stays_as_a_new_one(self):
        self.templates.find("kg").text = "đang gõ"
        self.store.saved = [BANK]
        self.templates.sync()
        self.assertEqual([(d.key, d.text) for d in self.templates.unsaved()], [("kg", "đang gõ")])
        self.assertIsNone(self.templates.find("kg"))


class SummaryTest(unittest.TestCase):
    def test_a_text_of_several_lines_shows_its_first_and_how_many(self):
        summary = macro_templates.summary
        self.assertEqual(summary("khô gà"), "khô gà")
        self.assertEqual(summary("một\rhai\r\nba"), "một (3 lines)")
        self.assertEqual(summary(BANK.text), "VCB 0123 (2 lines)")
        self.assertEqual(summary("a" * 40 + "\n\nb"), "a" * 32 + "… (3 lines)")


if __name__ == "__main__":
    unittest.main()
