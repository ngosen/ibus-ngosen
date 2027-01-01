# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The BiAn page: when the window lists it, and what its rows say and open."""

import os
import unittest
from unittest import mock

from ngosen_settings import options, page_status, per_app
from ngosen_settings.store import write_text

from . import test_window
from .test_window import CAN_RUN

if CAN_RUN:
    from ngosen_settings import search


class BianTextTest(unittest.TestCase):
    def test_bian_is_used_by_all_apps_or_by_one(self):
        telex, bian = {"InputMethod": "Telex"}, {"InputMethod": "BiAn"}
        self.assertFalse(page_status.types_bian(telex.get, ["VNI", None]))
        self.assertTrue(page_status.types_bian(telex.get, ["VNI", "BiAn"]))
        self.assertTrue(page_status.types_bian(bian.get, []))

    def test_other_pages_say_something_only_while_bian_is_the_input_method(self):
        for page in ("typing", "quick", "advanced"):
            self.assertEqual(page_status.bian_line({"InputMethod": "Telex"}.get, page), "")
            self.assertIn("BiAn", page_status.bian_line({"InputMethod": "BiAn"}.get, page))

    def test_an_unknown_level_opens_the_first_lesson(self):
        self.assertEqual(options.bian_url(None, "9"), options.BIAN_URL + "#bai-1")
        self.assertEqual(options.bian_url("tra-ma", "4"), options.BIAN_URL + "#tra-ma")


@unittest.skipUnless(CAN_RUN, "needs GTK 4, libadwaita and a display")
class BianPageTest(unittest.TestCase):
    def setUp(self):
        # The helpers of the window's own tests, without running those tests again.
        self.base = test_window.WindowTest("settings")
        self.base.setUp()
        self.store = self.base.store
        names = {"InputMethod": ["Telex", "VNI", "BiAn"], "OutputCharset": ["Unicode"]}
        self.window = self.base.window = test_window.window.Window(
            None, self.store, names, "1.0.0", test_window.FakeSources(), ask=self.base.window.ask
        )
        self.rows = self.window.rows.rows

    def choose(self, key, value):
        values = [stored for stored, _text in self.window.rows.pairs[key]]
        self.rows[key].set_selected(values.index(value))

    def listed(self):
        index = self.window.side_pages.index(self.window.bian.page)
        return self.window.sidebar.get_row_at_index(index).get_visible()

    def test_choosing_bian_lists_the_page_and_leaving_it_takes_it_away(self):
        self.assertFalse(self.listed())
        self.assertFalse(self.window.typing.bian_row.get_visible())
        self.choose("InputMethod", "BiAn")
        self.assertTrue(self.listed())
        self.window.typing.bian_row.emit("activated")
        self.assertIs(self.window.shown_page(), self.window.bian.page)
        self.choose("InputMethod", "Telex")
        self.assertFalse(self.listed())
        self.assertIs(self.window.shown_page(), self.window.typing.page)

    def test_undo_takes_the_page_away_again(self):
        self.choose("InputMethod", "BiAn")
        self.window.show_page("bian")
        self.window.undo()
        self.assertFalse(self.listed())
        self.assertIs(self.window.shown_page(), self.window.typing.page)

    def test_one_app_typing_bian_lists_the_page(self):
        path = os.path.join(self.base.folder, per_app.FILES[per_app.METHOD])
        write_text(path, per_app.choices_text({"kate": "BiAn"}))
        self.window._refresh_apps()
        self.assertTrue(self.listed())
        self.assertFalse(self.window.typing.bian_row.get_visible())

    def test_a_setting_found_while_hidden_leads_to_the_input_method(self):
        found = search.find(self.window.search_pages, "BiAn level")
        self.assertEqual([row for _t, row, _p in found], [self.rows["BiAnLevel"]])
        self.assertTrue(self.window.open_setting("BiAnLevel"))
        self.assertIs(self.window.shown_page(), self.window.typing.page)
        self.window.show_page("bian")
        self.assertIs(self.window.shown_page(), self.window.typing.page)

    def test_each_level_explains_itself_and_is_saved(self):
        self.choose("InputMethod", "BiAn")
        for level, (hint, example) in options.VALUE_HINTS["BiAnLevel"].items():
            self.choose("BiAnLevel", level)
            subtitle = self.rows["BiAnLevel"].get_subtitle()
            self.assertIn(hint, subtitle)
            self.assertIn(example, subtitle)
            self.assertEqual(self.store.values.get("BiAnLevel", "1"), level)

    def test_the_shorter_way_needs_the_box(self):
        self.choose("InputMethod", "BiAn")
        shorter = self.rows["BiAnHintShorter"]
        for when, usable in (("Always", True), ("Off", False), ("Pause", True)):
            self.choose("BiAnHints", when)
            self.assertEqual(shorter.get_sensitive(), usable, when)

    def test_the_lesson_opened_is_that_of_the_level(self):
        self.choose("InputMethod", "BiAn")
        self.choose("BiAnLevel", "4")
        with mock.patch("ngosen_settings.bian_page.open_url") as open_url:
            for row in self.window.bian.links:
                row.emit("activated")
        self.assertEqual(
            [call.args[1].partition("#")[2] for call in open_url.call_args_list],
            ["bat-dau", "luyen-cau", "tra-ma", "bai-8"],
        )

    def test_other_pages_say_what_bian_does_not_use(self):
        pages = (self.window.typing, self.window.quick, self.window.advanced)
        self.choose("InputMethod", "BiAn")
        self.assertEqual([p.bian_note.group.get_visible() for p in pages], [True] * 3)
        self.choose("InputMethod", "VNI")
        self.assertEqual([p.bian_note.group.get_visible() for p in pages], [False] * 3)


if __name__ == "__main__":
    unittest.main()
