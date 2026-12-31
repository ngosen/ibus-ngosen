# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import unittest
from unittest import mock

from ngosen_settings import macro_file
from ngosen_settings.store import Store

from . import test_window

if test_window.CAN_RUN:
    from gi.repository import GLib

KG = ("kg", "khô gà")
BANK = ("stk", "VCB 0123\nNGUYEN VAN A")


def settle(ms=60):
    loop = GLib.MainLoop()
    GLib.timeout_add(ms, loop.quit)
    loop.run()


@unittest.skipUnless(test_window.CAN_RUN, "needs GTK 4, libadwaita and a display")
class MacroTemplatesPageTest(unittest.TestCase):
    def setUp(self):
        test_window.WindowTest.setUp(self)
        self.addCleanup(self.window.destroy)
        self.store.set_macros([KG, BANK])
        self.window.refresh()
        self.macros = self.window.macros
        self.page = self.window.templates

    def wait(self, done):
        """Fixed waits are too short on a busy machine."""
        test_window.WindowTest.settle(self, done, seconds=15)

    def shown(self):
        return self.window.shown_page()

    def open(self, key):
        self.window._open_templates().open_key(key)
        return self.page

    def undo(self):
        self.window.toast.emit("button-clicked")

    def test_a_row_of_several_lines_opens_the_page(self):
        row = self.macros.list.get_row_at_index(1)
        self.assertEqual(row.get_subtitle(), "VCB 0123 (2 lines)")
        row.emit("activated")
        self.assertIs(self.shown(), self.page.page)
        self.assertEqual(self.page._typed_text(), BANK[1])

    def test_one_line_cannot_replace_a_text_of_several(self):
        self.macros.value_row.set_text("đang gõ")
        self.macros.key_row.set_text("stk")
        self.assertFalse(self.macros.value_row.get_editable())
        self.macros.key_row.set_text("stka")
        self.assertEqual(self.macros.value_row.get_text(), "đang gõ")
        self.assertTrue(self.macros.value_row.get_editable())
        self.macros.key_row.set_text("STK")
        self.macros.add_button.emit("clicked")
        self.assertIs(self.shown(), self.page.page)
        self.assertEqual(self.store.macros, [KG, BANK])

    def test_a_pasted_text_of_several_lines_moves_to_the_page(self):
        self.macros.key_row.set_text("hen")
        self.macros.value_row.set_text("Mai em ghé.\n\t9 giờ nhé.\n")
        settle()
        self.assertIs(self.shown(), self.page.page)
        self.assertEqual(self.page.key_row.get_text(), "hen")
        self.assertEqual(self.macros.value_row.get_text(), "")
        self.page.commit()
        saved = Store(test_window.FakeEngine(self.folder), self.folder)
        self.assertEqual(saved.macros[-1], ("hen", "Mai em ghé.\n\t9 giờ nhé."))

    def test_a_pasted_line_break_at_the_end_is_dropped(self):
        self.window.show_page("quick")
        self.macros.value_row.set_text("khô gà\n")
        settle()
        self.assertIs(self.shown(), self.window.quick.page)
        self.assertEqual(self.macros.value_row.get_text(), "khô gà")

    def test_typing_saves_only_when_the_template_is_left(self):
        page = self.open("stk")
        page.text.get_buffer().set_text("một\nhai")
        self.assertEqual(self.store.macros[1], BANK)
        page.list.select_row(page.list.get_row_at_index(0))
        self.assertEqual(self.store.macros[1], ("stk", "một\nhai"))
        self.assertEqual(page.key_row.get_text(), "kg")
        self.assertEqual(self.window.toast.get_title(), "Saved “stk”.")

    def test_undo_puts_the_text_back(self):
        page = self.open("stk")
        page.text.get_buffer().set_text("một\nhai")
        page.commit()
        self.undo()
        self.assertEqual(self.store.macros, [KG, BANK])
        self.assertEqual(page._typed_text(), BANK[1])

    def test_undo_of_a_rename_shows_the_macro_again(self):
        page = self.open("stk")
        page.key_row.set_text("bank")
        page.commit()
        self.assertEqual([k for k, _v in self.store.macros], ["kg", "bank"])
        self.undo()
        self.assertEqual(page.key_row.get_text(), "stk")
        self.assertEqual(page.templates.unsaved(), [])

    def test_undo_keeps_what_is_typed_since(self):
        page = self.open("stk")
        page.text.get_buffer().set_text("một\nhai")
        page.commit()
        page.text.get_buffer().set_text("một\nhai\nba")
        self.undo()
        self.assertEqual(self.store.macros[1], BANK)
        self.assertEqual(page._typed_text(), "một\nhai\nba")

    def test_clicking_undo_leaves_the_focus_in_the_text(self):
        # Losing it would save the text again, and Undo would take that save back instead.
        page = self.open("stk")
        page.text.get_buffer().set_text("một\nhai")
        page.commit()
        self.window.present()
        settle(300)
        undo = [
            w
            for w in test_window.descendants(self.window.toasts)
            if isinstance(w, test_window.Gtk.Button) and w.get_label() == "_Undo"
        ]
        self.assertEqual([b.get_focus_on_click() for b in undo], [False])

    def test_a_save_that_fails_keeps_the_text(self):
        page = self.open("stk")
        page.text.get_buffer().set_text("một\nhai")
        with mock.patch.object(self.store, "set_macros", side_effect=OSError(28, "No space")):
            page.commit()
        self.assertIn("No space", self.window.toast.get_title())
        self.assertEqual(page._typed_text(), "một\nhai")
        self.assertEqual(page.unsaved_keys(), [])
        self.assertEqual(self.store.macros[1], ("stk", "một\nhai"))

    def test_closing_over_an_unsaved_template_asks_first(self):
        self.assertFalse(self.window._on_close(self.window))
        self.open("stk").open_new("KG", "một ký")
        self.assertTrue(self.page.key_note.get_visible())
        self.assertTrue(self.window._on_close(self.window))
        self.assertEqual(self.store.macros, [KG, BANK])

    def test_a_file_that_differs_leads_to_its_choice(self):
        self.open("stk")
        path = os.path.join(self.folder, "go-tat.txt")
        macro_file.write(path, [("kg", "kính gửi"), ("hn", "Hà Nội")])
        self.window.import_macros(path)
        self.assertIs(self.shown(), self.window.quick.page)
        self.assertTrue(self.macros.use_file_button.get_visible())
        self.assertIsNotNone(self.page.templates.find("hn"))

    def test_undo_keys_stay_within_a_template(self):
        page = self.open("kg")
        buffer = page.text.get_buffer()
        buffer.delete(*buffer.get_bounds())
        buffer.insert_at_cursor(BANK[1])
        page.list.select_row(page.list.get_row_at_index(1))
        self.assertFalse(buffer.get_can_undo())

    def test_a_text_typed_before_the_key_of_a_template_stays(self):
        self.macros.value_row.set_text("số tài khoản")
        self.macros.key_row.set_text("stk")
        self.macros.add_button.emit("clicked")
        self.assertIs(self.shown(), self.page.page)
        self.assertEqual(self.macros.key_row.get_text(), "")
        self.assertEqual(self.macros.value_row.get_text(), "số tài khoản")
        self.assertTrue(self.macros.value_row.get_editable())

    def test_the_scope_picked_goes_along(self):
        self.macros.key_row.set_text("stk")
        self.macros.scope_row.set_selected(2)
        self.macros.add_button.emit("clicked")
        self.page.commit()
        self.assertEqual(self.store.macro_scopes, {"stk": "English"})

    def test_the_search_reads_keys_and_texts_without_marks(self):
        page = self.open("kg")
        for needle, keys in (("nguyen van", ["stk"]), ("kho ga", ["kg"]), ("", ["kg", "stk"])):
            page.search.set_text(needle)
            page._fill()
            self.assertEqual([row.draft.key for row in page._rows()], keys, needle)

    def test_with_no_macros_the_page_starts_one(self):
        self.window.save_macros([], "")
        self.window.present()
        self.macros.templates_row.emit("activated")
        # The page keeps the focus through its first layout.
        settle(500)
        self.wait(self.page.key_row.get_focus_child)
        self.assertTrue(self.page.key_row.get_sensitive())
        self.assertIsNotNone(self.page.key_row.get_focus_child())
        self.window.show_page("quick")
        self.wait(lambda: not self.page.page.get_mapped())
        self.assertEqual(self.store.macros, [])
        self.assertEqual(self.page.templates.drafts, [])

    def test_removing_can_be_undone(self):
        self.open("kg").remove_button.emit("clicked")
        self.assertEqual(self.store.macros, [BANK])
        self.assertEqual(self.page.key_row.get_text(), "stk")
        self.assertEqual(self.window.toast.get_title(), "Removed “kg”.")
        self.undo()
        self.assertEqual(self.store.macros, [KG, BANK])
        self.assertEqual(len(self.page._rows()), 2)

    def test_the_list_scrolls_to_a_new_template(self):
        self.window.save_macros([(f"k{n}", "một\nhai") for n in range(40)], "")
        self.window.present()
        self.window._open_templates()
        bar = self.page.scroller.get_vadjustment()
        self.wait(lambda: bar.get_upper() > bar.get_page_size() > 0)
        self.page.open_new()
        self.wait(lambda: 0 < bar.get_upper() - bar.get_page_size() <= bar.get_value() + 20)
        self.assertAlmostEqual(bar.get_value(), bar.get_upper() - bar.get_page_size(), delta=20)

    def test_a_narrow_window_steps_back_through_the_list(self):
        self.window.set_default_size(360, 600)
        self.window.present()
        page = self.open("stk")
        self.wait(page.split.get_collapsed)
        self.assertTrue(page.split.get_collapsed())
        self.assertFalse(self.window.header.get_show_back_button())
        self.window.back.emit("clicked")
        self.assertIs(self.shown(), page.page)
        self.assertFalse(page.split.get_show_content())
        self.window.back.emit("clicked")
        self.assertIs(self.shown(), self.window.quick.page)
        self.assertTrue(self.window.header.get_show_back_button())


if __name__ == "__main__":
    unittest.main()
