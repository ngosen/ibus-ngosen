# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
import json
import os
import tempfile
import time
import unittest
from unittest import mock

from ngosen_settings import ini, keymap, options
from ngosen_settings.store import Store, read_text, write_text

try:
    from ngosen_settings import window  # Picks the GTK and libadwaita versions first.

    Adw, GLib = window.Adw, window.GLib
    from gi.repository import Gtk, Pango
except (ImportError, ValueError):
    window = None


def flow_box(spacing):
    return Gtk.FlowBox(
        selection_mode=Gtk.SelectionMode.NONE, column_spacing=spacing, row_spacing=spacing
    )


class Vietnamese:
    """Labels that differ from the saved values, as they do in the real window."""

    def gettext(self, text):
        # A real catalog answers the empty string with its header.
        if not text:
            return "Project-Id-Version: ibus-ngosen"
        return {"Everywhere": "Mọi nơi", "Non-Start": "Trong từ", "English": "Tiếng Anh"}.get(
            text, text
        )


class FakeEngine:
    def __init__(self, folder):
        self.folder = folder

    def dictionary_paths(self):
        return os.path.join(self.folder, "own.dict"), os.path.join(self.folder, "bundled.dict")

    def settings(self):
        return {
            "InputMethod": "Telex",
            "OutputCharset": "Unicode",
            "FreeMarking": "True",
            "W2U": "Non-Start",
            "TimeFormat": "%H:%M:%S %Z",
            "EnableMacro": "True",
            "EnableDictionary": "True",
            "ModeMenuKey": "grave",
            "ShortcutSen": "1",
            "ShortcutPreedit": "q",
            "ShortcutOff": "e",
            "ShortcutTeencode": "t",
            "UiLanguage": "Vietnamese",
            "ConvertKey": "",
            "ConvertFrom": "TCVN3 (ABC)",
            "ConvertTo": "Unicode",
            "ConvertCase": "Keep",
            "ConvertStripDiacritics": "False",
            "EnglishEmojiKeywords": "True",
            "EmojiBuiltinWords": "True",
            "EmojiOfferAt": "At the end of a sentence",
            "GuessDiacritics": "True",
            "FixTypos": "True",
            "LearnDiacritics": "True",
            "PhraseSuggestions": "True",
            "ChatShorthand": "True",
        }


CAN_RUN = bool(window and os.environ.get("DISPLAY"))
# CI sets this, so a missing package fails the run instead of skipping these tests.
REQUIRED = os.environ.get("NGOSEN_WINDOW_TESTS") == "required"


def descendants(widget):
    child = widget.get_first_child()
    while child is not None:
        yield child
        yield from descendants(child)
        child = child.get_next_sibling()


def labels(widget):
    child = widget.get_first_child()
    while child is not None:
        if isinstance(child, window.Gtk.Label):
            yield child
        yield from labels(child)
        child = child.get_next_sibling()


class FakeSources:
    """GNOME input sources kept in memory, so no test changes the desktop it runs on."""

    def __init__(self, sources=None, engines=None):
        self.sources = sources
        self.engines = engines

    def get(self):
        return self.sources

    def ibus_engines(self):
        return self.engines

    def set_ibus_engines(self, engines):
        self.engines = list(engines)
        return True

    def set(self, sources):
        self.sources = list(sources)
        return True

    def gnome_keys(self):
        return ["<Super>space", "<Shift><Super>space", "<Super>a"], [
            "grp:ctrl_alt_toggle_bidir",
            "grp:alt_caps_toggle",
        ]

    def switch_keys(self):
        return ["<Super>space", "<Shift><Super>space"], ["grp:alt_caps_toggle"]


class RequiredTest(unittest.TestCase):
    @unittest.skipUnless(REQUIRED, "not required here")
    def test_window_tests_run(self):
        self.assertTrue(CAN_RUN, "the window tests need GTK 4, libadwaita and xvfb-run")


@unittest.skipUnless(CAN_RUN, "needs GTK 4, libadwaita and a display")
class WindowTest(unittest.TestCase):
    """Builds the real window on the oldest libadwaita CI has, and saves through its rows."""

    def setUp(self):
        Adw.init()
        window.i18n._translation = Vietnamese()
        self.folder = tempfile.mkdtemp()
        write_text(os.path.join(self.folder, "ngosen.conf"), "FreeMarking=True\nFutureKey=kept\n")
        write_text(os.path.join(self.folder, "bundled.dict"), "việt\nnam\n")
        self.store = Store(FakeEngine(self.folder), self.folder)
        names = {
            "InputMethod": ["Telex", "VNI", "Telex + VNI"],
            "OutputCharset": ["Unicode", "TCVN3 (ABC)"],
        }
        # The engine as the settings window asks it, so no test reads what the user's one learned.
        self.asked = []
        self.answers = {
            "DiacriticsStatus": ("loaded", ""),
            "SaveLearned": ("unchanged", ""),
            "LearnedCorrections": ("true", "cvais\tcái\n"),
            "DropCorrection": ("dropped", ""),
            "ChatShorthandList": ("true", "ko\tkhông\ndc\tđược\tkept\n"),
            "ExpandShorthandAgain": ("true", ""),
            "KeepShorthandAsTyped": ("true", ""),
        }

        def ask(command, argument=""):
            self.asked.append((command, argument))
            return self.answers.get(command)

        ask.ran = True
        ask.fcitx5_runs = lambda: False
        self.window = window.Window(None, self.store, names, "1.0.0", FakeSources(), ask=ask)

    def settings(self):
        return ini.parse(read_text(self.store.settings_file))[0]

    def test_convert_box_shows_the_text_converted(self):
        page = self.window.convert
        page.source.get_buffer().set_text("việt nam")
        page.refresh()
        self.assertEqual(page.error.get_text(), "Cannot run the engine to convert.")
        self.window.engine = mock.Mock()
        self.window.engine.convert_text.return_value = "VIỆT NAM"
        self.window.rows.rows["ConvertCase"].set_selected(1)
        self.assertEqual(
            self.window.engine.convert_text.call_args.args,
            ("việt nam", "TCVN3 (ABC)", "Unicode", 1, False),
        )
        buffer = page.result.get_buffer()
        text = buffer.get_text(buffer.get_start_iter(), buffer.get_end_iter(), False)
        self.assertEqual((text, page.error.get_visible()), ("VIỆT NAM", False))

    def test_convert_charsets_swap_in_one_save(self):
        self.window.convert.swap()
        self.assertEqual(
            (self.settings()["ConvertFrom"], self.settings()["ConvertTo"]),
            ("Unicode", "TCVN3 (ABC)"),
        )
        self.assertEqual(self.window.rows.rows["ConvertFrom"].get_selected(), 0)
        self.window.undo()
        values = self.store.values
        self.assertEqual((values["ConvertFrom"], values["ConvertTo"]), ("TCVN3 (ABC)", "Unicode"))
        self.assertNotIn("ConvertFrom", self.settings())

    def test_switch_saves_and_undoes(self):
        self.window.rows.rows["FreeMarking"].set_active(False)
        self.assertEqual(self.settings(), {"FreeMarking": "False", "FutureKey": "kept"})
        self.assertIsNotNone(self.window.toast)
        self.window.undo()
        self.assertEqual(self.settings()["FreeMarking"], "True")
        self.assertTrue(self.window.rows.rows["FreeMarking"].get_active())

    def test_mode_buttons_save_sen_or_preedit(self):
        buttons = self.window.rows.mode_buttons
        row = self.window.rows.rows["DirectTyping"]
        self.assertEqual([b.get_label() for b in buttons.values()], ["Sen", "Preedit"])
        # No saved value types with Sen, as the engine does.
        self.assertTrue(buttons["True"].get_active())
        self.assertIn("straight", row.get_subtitle())
        buttons["False"].set_active(True)
        self.assertEqual(self.settings()["DirectTyping"], "False")
        self.assertFalse(buttons["True"].get_active())
        self.assertIn("underlined", row.get_subtitle())
        self.window.undo()
        self.assertNotIn("DirectTyping", self.settings())
        self.window.refresh()
        self.assertTrue(buttons["True"].get_active())

    def test_combo_saves_the_value_not_the_label(self):
        self.window.rows.rows["W2U"].set_selected(2)
        self.window.rows.rows["InputMethod"].set_selected(2)
        self.assertEqual(self.settings()["W2U"], "Everywhere")
        self.assertEqual(self.settings()["InputMethod"], "Telex + VNI")

    def test_mode_menu_key_choices(self):
        row = self.window.rows.rows["ModeMenuKey"]
        self.assertEqual(row.get_model().get_string(row.get_selected()), "` (key above Tab)")
        row.set_selected(1)
        self.assertEqual(self.settings()["ModeMenuKey"], "Shift+asciitilde")

    def test_the_check_page_follows_the_output_charset(self):
        collect = window.check_page.system_check.collect
        with mock.patch.object(window.check_page.system_check, "collect", wraps=collect) as seen:
            self.window.rows.rows["OutputCharset"].set_selected(1)
        self.assertEqual(seen.call_args.kwargs["output_charset"], "TCVN3 (ABC)")

    def test_the_check_page_follows_an_undo_of_the_charset(self):
        self.window.rows.rows["OutputCharset"].set_selected(1)
        self.window.undo()
        self.assertEqual(self.window.check.facts.output_charset, "Unicode")

    def test_checking_again_reads_the_charset_the_engine_saved(self):
        settings = self.store.settings_file
        write_text(settings, read_text(settings) + "OutputCharset=VNI Windows\n")
        self.window.check.run()
        self.assertEqual(self.window.check.facts.output_charset, "VNI Windows")

    def mode_window(self, order):
        engine = FakeEngine(self.folder)
        saved = engine.settings()
        saved["ModeOrder"] = order
        engine.settings = lambda: saved
        names = {"InputMethod": ["Telex"], "OutputCharset": ["Unicode"]}
        return window.Window(None, Store(engine, self.folder), names, "1.0.0", FakeSources())

    def shown_modes(self, win):
        return [
            [modes.get_row_at_index(i).mode for i in range(len(modes.names))]
            for modes in win.modes.lists
        ]

    def test_modes_show_typing_styles_first(self):
        win = self.mode_window("Sen,Preedit,Emoji,Suggest,Teencode,Off,Vim")
        self.assertEqual(
            self.shown_modes(win),
            [["Sen", "Preedit", "Off"], ["Emoji", "Suggest", "Teencode", "Vim", "Latex"]],
        )
        win = self.mode_window("Off,Vim,Sen,Bogus,Emoji")
        self.assertEqual(
            self.shown_modes(win),
            [["Off", "Sen", "Preedit"], ["Vim", "Emoji", "Suggest", "Teencode", "Latex"]],
        )

    def test_a_mode_moves_only_within_its_group(self):
        modes = self.window.modes
        self.assertFalse(modes.move("Off", "Emoji"))
        self.assertNotIn("ModeOrder", self.settings())
        self.assertTrue(modes.move("Latex", "Emoji"))
        self.assertEqual(
            self.settings()["ModeOrder"], "Sen,Preedit,Off,Latex,Emoji,Suggest,Teencode,Vim"
        )
        self.assertEqual(self.shown_modes(self.window)[1][0], "Latex")
        # Dragged down, a mode lands below the row it is dropped on.
        self.assertTrue(modes.move("Sen", "Preedit"))
        self.assertEqual(self.shown_modes(self.window)[0], ["Preedit", "Sen", "Off"])
        self.window.undo()
        self.assertEqual(self.shown_modes(self.window)[0], ["Sen", "Preedit", "Off"])

    def test_alt_up_and_down_move_a_mode_and_keep_the_focus(self):
        modes, rows = self.window.modes, self.window.rows.rows
        Gdk = window.mode_page.Gdk
        self.window.present()
        rows["ShortcutVim"].grab_focus()
        focus = self.window.get_focus()
        self.assertTrue(focus is not None and focus.is_ancestor(rows["ShortcutVim"]))
        self.assertTrue(modes.on_key("Vim", Gdk.KEY_Up, Gdk.ModifierType.ALT_MASK))
        self.assertEqual(
            self.shown_modes(self.window)[1], ["Emoji", "Suggest", "Vim", "Teencode", "Latex"]
        )
        self.assertIs(self.window.get_focus(), focus)
        modes.on_key("Vim", Gdk.KEY_Down, Gdk.ModifierType.ALT_MASK)
        self.assertEqual(
            self.shown_modes(self.window)[1], ["Emoji", "Suggest", "Teencode", "Vim", "Latex"]
        )
        # The first of a list goes no higher, and never into the other list.
        self.assertFalse(modes.step("Sen", -1))
        self.assertFalse(modes.step("Off", 1))
        self.assertFalse(modes.on_key("Vim", Gdk.KEY_Up, 0))
        self.assertEqual(self.shown_modes(self.window)[0], ["Sen", "Preedit", "Off"])

    def test_the_row_menu_moves_a_mode(self):
        menu = self.window.modes.row_menu("Sen")
        self.assertFalse(menu.up.get_sensitive())
        self.assertTrue(menu.down.get_sensitive())
        menu.down.emit("clicked")
        self.assertEqual(self.shown_modes(self.window)[0], ["Preedit", "Sen", "Off"])
        menu = self.window.modes.row_menu("Latex")
        self.assertFalse(menu.down.get_sensitive())
        menu.up.emit("clicked")
        self.assertEqual(self.shown_modes(self.window)[1][-2:], ["Latex", "Vim"])

    def test_mode_rows_save_whether_shown_and_their_key(self):
        rows = self.window.rows.rows
        self.assertIs(
            rows["ShowModeLatex"].get_ancestor(Adw.ActionRow), self.window.modes.mode_rows["Latex"]
        )
        rows["ShowModeLatex"].set_active(True)
        rows["ShowModeLatex"].set_active(False)
        self.assertEqual(self.settings()["ShowModeLatex"], "False")
        rows["ShortcutLatex"].set_text("L")
        self.assertEqual(self.settings()["ShortcutLatex"], "l")
        # The menu keys moved to the Modes page.
        page = self.window.modes.page
        for key in ("ModeMenuKey", "CycleModeKey", "ShortcutSen", "ShowModeVim"):
            self.assertIs(rows[key].get_ancestor(Adw.PreferencesPage), page, key)

    def test_a_switch_row_names_the_apps_it_is_on_in(self):
        latex = os.path.join(self.folder, "ngosen-latex-apps.conf")
        write_text(latex, "texstudio\n")
        write_text(os.path.join(self.folder, "ngosen-emoji-apps.conf"), "a\nb\nc\nd\n")
        self.window._refresh_apps()
        rows = self.window.modes.mode_rows
        self.assertEqual(rows["Latex"].get_subtitle(), "On in texstudio")
        self.assertEqual(rows["Emoji"].get_subtitle(), "On in 4 apps")
        self.assertEqual(rows["Vim"].get_subtitle(), "Not on in any app.")
        self.assertEqual(rows["Sen"].get_subtitle() or "", "")

    def test_a_switch_left_out_of_the_menu_says_why(self):
        notes = self.window.modes.notes
        # FakeEngine leaves Auto Restore off and Emoji suggestions unset, so both are left out.
        self.assertTrue(notes["Emoji"].get_visible())
        self.assertIn("Suggest emoji while typing", notes["Emoji"].text.get_label())
        self.assertFalse(notes["Suggest"].get_visible())
        self.window.rows.rows["EmojiSuggestions"].set_active(True)
        self.assertFalse(notes["Emoji"].get_visible())
        notes["Teencode"].button.emit("clicked")
        self.assertIs(self.window.visible_page(), self.window.typing)
        focus = self.window.get_focus()
        self.assertTrue(
            focus.is_ancestor(self.window.rows.rows["AutoNonVnRestore"])
            or focus is self.window.rows.rows["AutoNonVnRestore"]
        )

    def test_per_app_is_a_tab_of_the_modes_page(self):
        self.window.show_page("per-app")
        self.assertIs(self.window.visible_page(), self.window.per_app.page)
        self.window.show_page("modes")
        self.assertIs(self.window.visible_page(), self.window.modes.page)
        self.assertTrue(self.window.open_setting("ShortcutLatex"))
        self.assertIs(self.window.visible_page(), self.window.modes.page)

    def test_teencode_off_in_an_app_and_undo(self):
        path = os.path.join(self.folder, "ngosen-teencode-apps.conf")
        write_text(path, "# Apps where Ngó Sen keeps teencode, one per line\ndiscord\n")
        group = self.window.teencode
        self.window._refresh_apps()
        self.assertEqual(group.apps.get_row_at_index(0).get_title(), "discord")
        self.assertIn("` then t", group.group.get_description())
        group.on_off("discord")
        self.assertNotIn("discord", read_text(path))
        self.assertEqual(group.apps.get_row_at_index(0).get_title(), "Not on in any app.")
        self.assertIsNotNone(self.window.toast)
        self.window.undo()
        self.assertIn("discord", read_text(path))
        self.assertEqual(group.apps.get_row_at_index(0).get_title(), "discord")

    def test_guessing_page_shows_its_settings(self):
        page = self.window.guessing.page
        for title, names in options.GUESSING_GROUPS:
            for key in names:
                self.assertIs(self.window.rows.rows[key].get_ancestor(Adw.PreferencesPage), page)
        for removed in ("KeepAfter", "GuessFixStrength", "WideFixing", "WordPhrases"):
            self.assertNotIn(removed, self.window.rows.rows)
        self.window.show_page("guessing")
        self.assertIs(self.window.stack.get_visible_child(), page)

    def test_settings_that_need_guessing_grey_out(self):
        rows = self.window.rows.rows
        rows["GuessDiacritics"].set_active(True)
        self.assertTrue(rows["PhraseSuggestions"].get_sensitive())
        rows["GuessDiacritics"].set_active(False)
        self.assertEqual(self.settings()["GuessDiacritics"], "False")
        self.assertFalse(rows["GuessSayings"].get_sensitive())
        # Fixing typos works, learns and suggests with Đoán dấu off.
        for key in ("GuessInTerminals", "LearnDiacritics", "PhraseSuggestions"):
            self.assertTrue(rows[key].get_sensitive(), key)
        # Undo puts the switch back, and what needs it with it.
        self.window.undo()
        self.assertTrue(rows["GuessSayings"].get_sensitive())
        rows["ChatShorthand"].set_active(False)
        self.assertFalse(rows["ChatShorthandInTerminals"].get_sensitive())

    def test_terminals_and_phrases_follow_the_switches_they_need(self):
        rows = self.window.rows.rows
        rows["FixTypos"].set_active(False)
        self.assertEqual(self.settings()["FixTypos"], "False")
        # Đoán dấu is still on: terminals need either one.
        self.assertTrue(rows["GuessInTerminals"].get_sensitive())
        rows["GuessDiacritics"].set_active(False)
        self.assertFalse(rows["GuessInTerminals"].get_sensitive())
        # Learning runs with both off, and suggests the words it learned.
        for key in ("LearnDiacritics", "PhraseSuggestions"):
            self.assertTrue(rows[key].get_sensitive(), key)
        rows["LearnDiacritics"].set_active(False)
        self.assertFalse(rows["PhraseSuggestions"].get_sensitive())
        rows["LearnDiacritics"].set_active(True)
        rows["FixTypos"].set_active(True)
        for key in ("GuessInTerminals", "LearnDiacritics"):
            self.assertTrue(rows[key].get_sensitive(), key)
        self.assertFalse(rows["GuessSayings"].get_sensitive())

    def test_phrase_suggestions_are_a_switch(self):
        row = self.window.rows.rows["PhraseSuggestions"]
        row.set_active(False)
        self.assertEqual(self.settings()["PhraseSuggestions"], "False")

    def test_fix_typos_sits_with_the_fixing_settings(self):
        rows = self.window.rows.rows
        group = rows["FixTypos"].get_ancestor(Adw.PreferencesGroup)
        self.assertIs(rows["GuessInTerminals"].get_ancestor(Adw.PreferencesGroup), group)
        self.assertIsNot(rows["GuessDiacritics"].get_ancestor(Adw.PreferencesGroup), group)

    def test_learned_and_corrections_come_from_the_engine(self):
        page = self.window.guessing
        page.show_learned()
        self.assertEqual(page.learned_row.get_subtitle(), "Nothing learned yet.")
        self.assertFalse(page.table_note.get_visible())
        self.assertEqual(page.corrections_list.get_subtitle(), "Words it changes: 1.")
        self.assertEqual(page.correction_rows[0].get_title(), "cvais")
        self.answers["DiacriticsStatus"] = ("missing", "")
        self.answers["LearnedCorrections"] = ("true", "")
        page.drop_correction("cvais")
        self.assertIn(("DropCorrection", "cvais"), self.asked)
        self.assertEqual(self.window.toast.get_title(), "cvais stays as typed from now on.")
        self.assertEqual(page.correction_rows, [])
        page.show_learned()
        self.assertTrue(page.table_note.get_visible())

    def test_forget_asks_first(self):
        page = self.window.guessing
        dialog = page.confirm_forget()
        self.assertNotIn(("ForgetLearned", ""), self.asked)
        self.answers["ForgetLearned"] = ("true", "")
        dialog.emit("response", "forget")
        self.assertIn(("ForgetLearned", ""), self.asked)
        self.assertEqual(self.window.toast.get_title(), "Forgot everything Đoán dấu learned.")

    def test_suggest_off_in_an_app_and_undo(self):
        path = os.path.join(self.folder, "ngosen-suggest-apps.conf")
        write_text(path, "# Apps where Ngó Sen suggests words, one per line\nzalo\n")
        page = self.window.guessing
        self.window._refresh_apps()
        self.assertEqual(page.apps.get_row_at_index(0).get_title(), "zalo")
        self.window.rows.rows["ShortcutSuggest"].set_text("g")
        self.assertIn("` then g", page.suggest_hint.get_title())
        page.on_suggest_off("zalo")
        self.assertNotIn("zalo", read_text(path))
        self.assertEqual(page.apps.get_row_at_index(0).get_title(), "Not on in any app.")
        self.window.undo()
        self.assertIn("zalo", read_text(path))
        self.assertEqual(page.apps.get_row_at_index(0).get_title(), "zalo")

    def per_app_rows(self):
        rows, child = [], self.window.per_app.rows.get_first_child()
        while child is not None:
            rows.append(child)
            child = child.get_next_sibling()
        return rows

    def test_per_app_lists_and_takes_off_with_undo(self):
        rules = os.path.join(self.folder, "ngosen-app-rules.conf")
        write_text(rules, "firefox=5\n")
        write_text(
            os.path.join(self.folder, "ngosen-app-switch.conf"),
            "[Switches]\n[Switches/0]\nApp=gedit\nVietnamese=False\n\n",
        )
        write_text(os.path.join(self.folder, "ngosen-emoji-apps.conf"), "zalo\n")
        page = self.window.per_app
        page.refresh()
        # The language is left out while the switch applies to all apps.
        self.assertEqual([row.get_title() for row in self.per_app_rows()], ["firefox", "zalo"])
        self.assertEqual(self.per_app_rows()[0].get_subtitle(), "Mode")
        self.window.store.values["ToggleScope"] = "Each app"
        page.refresh()
        self.assertEqual(
            [row.get_title() for row in self.per_app_rows()], ["firefox", "gedit", "zalo"]
        )
        page.buttons[("firefox", "mode")].emit("clicked")
        self.assertNotIn("firefox", read_text(rules))
        self.assertEqual(self.window.toast.get_title(), "firefox has no mode of its own now.")
        self.assertNotIn(("firefox", "mode"), page.buttons)
        self.window.toast.emit("button-clicked")
        self.assertIn("firefox=5", read_text(rules))
        self.assertIn(("firefox", "mode"), page.buttons)

    def test_per_app_turning_off_emoji_updates_the_emoji_page(self):
        write_text(os.path.join(self.folder, "ngosen-emoji-apps.conf"), "zalo\n")
        self.window._refresh_apps()
        self.assertEqual(self.window.store.emoji_apps, ["zalo"])
        self.window.per_app.buttons[("zalo", "emoji")].emit("clicked")
        self.assertEqual(self.window.store.emoji_apps, [])

    def test_per_app_shows_an_unreadable_file_and_no_buttons(self):
        os.mkdir(os.path.join(self.folder, "ngosen-vim-apps.conf"))
        write_text(os.path.join(self.folder, "ngosen-emoji-apps.conf"), "zalo\n")
        page = self.window.per_app
        page.refresh()
        self.assertEqual(page.buttons, {})
        self.assertIn("Could not read", self.per_app_rows()[0].get_title())

    def test_per_app_empty_says_how_to_add(self):
        self.assertIn("press ` (key above Tab)", self.per_app_rows()[0].get_title())
        # The hint follows the menu key set on the Typing page.
        self.window.store.values["ModeMenuKey"] = ""
        self.window.refresh()
        self.assertIn("Set a mode menu key", self.per_app_rows()[0].get_title())

    def test_per_app_shows_a_name_that_is_not_utf8(self):
        with open(os.path.join(self.folder, "ngosen-app-rules.conf"), "wb") as f:
            f.write(b"caf\xe9=2\n")
        self.window.per_app.refresh()
        self.assertEqual(self.per_app_rows()[0].get_title(), "caf\ufffd")
        self.window.per_app.buttons[("caf\udce9", "mode")].emit("clicked")
        self.assertNotIn("caf", read_text(os.path.join(self.folder, "ngosen-app-rules.conf")))

    def test_chat_shorthand_switches_expand_or_keep_as_typed(self):
        group = self.window.chat_shorthand
        group.show()
        self.assertEqual(group.list.get_subtitle(), "Kept as typed: dc.")
        self.assertEqual([row.get_title() for row in group.entry_rows], ["dc", "ko"])
        self.assertEqual([row.get_active() for row in group.entry_rows], [False, True])
        self.answers["ChatShorthandList"] = ("true", "ko\tkhông\ndc\tđược\n")
        group.entry_rows[0].set_active(True)
        self.assertIn(("ExpandShorthandAgain", "dc"), self.asked)
        self.assertEqual(group.list.get_subtitle(), "None is kept as typed.")
        self.answers["ChatShorthandList"] = ("true", "ko\tkhông\tkept\ndc\tđược\n")
        next(row for row in group.entry_rows if row.get_title() == "ko").set_active(False)
        self.assertIn(("KeepShorthandAsTyped", "ko"), self.asked)
        self.assertEqual(group.list.get_subtitle(), "Kept as typed: ko.")

    def test_chat_shorthand_switch_goes_when_the_engine_stops(self):
        group = self.window.chat_shorthand
        group.show()
        del self.answers["ChatShorthandList"]
        del self.answers["KeepShorthandAsTyped"]
        next(row for row in group.entry_rows if row.get_title() == "ko").set_active(False)
        self.assertEqual(group.entry_rows, [])
        self.assertFalse(group.list.get_enable_expansion())

    def test_chat_shorthand_switch_turns_back_when_refused(self):
        group = self.window.chat_shorthand
        group.show()
        self.answers["KeepShorthandAsTyped"] = ("false", "cannot write the file")
        next(row for row in group.entry_rows if row.get_title() == "ko").set_active(False)
        self.assertTrue(
            next(row for row in group.entry_rows if row.get_title() == "ko").get_active()
        )
        for key in options.CHAT_SHORTHAND_SWITCHES:
            self.assertIs(
                self.window.rows.rows[key].get_ancestor(Adw.PreferencesPage),
                self.window.macros.page,
            )

    def test_languages_are_named_in_their_own_language(self):
        model = self.window.rows.rows["UiLanguage"].get_model()
        self.assertEqual(
            [model.get_string(i) for i in range(model.get_n_items())], ["Tiếng Việt", "English"]
        )

    def test_mode_menu_shortcut_must_be_free(self):
        row = self.window.rows.rows["ShortcutOff"]
        self.assertEqual(row.get_text(), "e")
        row.set_text("q")
        self.assertNotIn("ShortcutOff", self.settings())
        self.assertTrue(row.has_css_class("error"))
        row.set_text(";")
        self.assertNotIn("ShortcutOff", self.settings())
        row.set_text("x")
        self.assertEqual(self.settings()["ShortcutOff"], "x")
        self.assertFalse(row.has_css_class("error"))
        row.set_text("Z")
        self.assertEqual(self.settings()["ShortcutOff"], "z")

    def test_hand_written_value_is_kept(self):
        row = self.window.rows.rows["TimeFormat"]
        self.assertEqual(row.get_model().get_string(row.get_selected()), "%H:%M:%S %Z")
        self.assertNotIn("TimeFormat", self.settings())

    def test_emoji_words_export_and_import_with_undo(self):
        page = self.window.emoji
        page.toggle("😂", "cười")
        path = os.path.join(self.folder, "shared.json")
        self.window.export_emoji_words(path)
        self.assertEqual(json.load(open(path, encoding="utf-8"))["emoji_words"], [])
        write_text(
            path,
            json.dumps(
                {
                    "meta": {"kind": "ngosen-emoji-words"},
                    "emoji_words": [
                        {"Keyword": "sếp", "Emoji": "😂"},
                        {"Keyword": "cười", "Emoji": "😂"},
                    ],
                }
            ),
        )
        self.window.import_emoji_words(path)
        chips = dict(page.words.chips("😂"))
        self.assertTrue(chips["sếp"])
        self.assertFalse(chips["cười"])
        self.window.undo()
        self.assertNotIn("sếp", dict(page.words.chips("😂")))

    def test_emoji_word_saves_and_undoes(self):
        page = self.window.emoji
        page.toggle("😂", "cười")
        path = os.path.join(self.folder, "ngosen-emoji-words.conf")
        self.assertIn("Keyword=cười\nEmoji=😂\nOn=False", read_text(path))
        self.window.undo()
        self.assertFalse(os.path.exists(path))
        self.assertTrue(dict(page.words.chips("😂"))["cười"])

    def test_emoji_off_in_an_app_and_undo(self):
        path = os.path.join(self.folder, "ngosen-emoji-apps.conf")
        write_text(path, "# Apps where Ngó Sen offers emoji, one per line\nfirefox\n")
        self.window.emoji.refresh_apps()
        self.assertEqual(self.window.emoji.apps.get_row_at_index(0).get_title(), "firefox")
        self.window.emoji.disable_app("firefox")
        self.assertNotIn("firefox", read_text(path))
        self.assertIsNotNone(self.window.toast)
        self.window.undo()
        self.assertIn("firefox", read_text(path))
        self.assertEqual(self.window.emoji.apps.get_row_at_index(0).get_title(), "firefox")

    def test_emoji_word_editor_moves_between_rows_without_wrap_box(self):
        # libadwaita 1.5 has no WrapBox, so the rows hold their words in a FlowBox.
        with mock.patch.object(window.emoji, "_wrap_box", flow_box):
            page = self.window.emoji
            first, second = window.emoji._EmojiRow(page), window.emoji._EmojiRow(page)
        first.show("😂")
        second.show("🤣")
        page.editor.open(first)
        # As a GTK wrapper still referenced elsewhere would hold it.
        held = page.editor.get_parent()
        page.editor.open(second)
        self.assertIsNot(page.editor.get_parent(), held)
        self.assertTrue(page.editor.is_ancestor(second.words))

    def test_emoji_filter_follows_an_undo(self):
        page = self.window.emoji
        # Almost every emoji has an English word on.
        self.window.rows.rows["EnglishEmojiKeywords"].set_active(False)
        page.only_on.set_active(True)
        self.assertNotIn("📱", page.shown)
        page.toggle("📱", "điện thoại")
        self.window.undo()
        self.assertNotIn("📱", page.shown)
        self.store.set_emoji_edits({("📱", "điện thoại"): True})
        self.window.refresh()
        self.assertIn("📱", page.shown)

    def test_emoji_example_shows_the_keys_that_pick(self):
        for removed in ("EmojiPickKeys", "EmojiShown"):
            self.assertNotIn(removed, self.window.rows.rows)
        self.assertIn(
            "; 😂  Tab 🤣  1. 😄", [label.get_label() for label in labels(self.window.emoji.page)]
        )

    def test_builtin_keywords_off_leaves_only_the_users_words(self):
        page = self.window.emoji
        rows = self.window.rows.rows
        self.assertTrue(page.words.is_on("😂", "cười"))
        rows["EmojiBuiltinWords"].set_active(False)
        self.assertEqual(self.settings()["EmojiBuiltinWords"], "False")
        self.assertFalse(page.words.is_on("😂", "cười"))
        # They only add to the built-in words.
        for key in ("YahooEmoticons", "EnglishEmojiKeywords"):
            self.assertFalse(rows[key].get_sensitive(), key)
        page.only_on.set_active(True)
        self.assertNotIn("😂", page.shown)

    def test_turn_all_sets_every_word_of_the_emoji(self):
        page = self.window.emoji
        row = window.emoji._EmojiRow(page)
        row.show("😂")
        self.assertEqual(row.every.get_label(), "Turn all off")
        row.every.emit("clicked")
        self.assertFalse(page.words.any_on("😂"))
        row.show("😂")
        self.assertEqual(row.every.get_label(), "Turn all on")
        row.every.emit("clicked")
        self.assertTrue(page.words.is_on("😂", "cười"))
        self.assertEqual(self.store.emoji_edits, {})

    def test_emoji_example_follows_the_switch(self):
        self.window.rows.rows["EmojiSuggestions"].set_active(True)
        self.assertTrue(self.window.emoji.example.get_visible())
        self.window.rows.rows["EmojiSuggestions"].set_active(False)
        self.assertFalse(self.window.emoji.example.get_visible())
        self.assertEqual(self.settings()["EmojiSuggestions"], "False")

    def test_emoji_settings_are_found_by_search(self):
        titles = [
            t
            for t, _row, page in window.search.find(self.window.search_pages, "emoji")
            if page is self.window.emoji.page
        ]
        self.assertIn("Suggest emoji while typing", titles)

    def test_macro_add_and_remove(self):
        macros = self.window.macros
        macros.key_row.set_text("k g")
        self.assertFalse(macros.add_button.get_sensitive())
        macros.key_row.set_text("kg")
        macros.value_row.set_text("khô gà")
        macros._add()
        self.assertEqual(self.store.macros, [("kg", "khô gà")])
        self.assertEqual(macros.key_row.get_text(), "")
        macros._remove("kg")
        self.assertEqual(self.store.macros, [])
        self.window.undo()
        self.assertEqual(self.store.macros, [("kg", "khô gà")])
        self.assertIsNotNone(macros.list.get_row_at_index(0))

    def test_macros_from_a_unikey_file(self):
        self.store.set_macros([("bt", "bít"), ("hn", "Hà Nội")])
        path = os.path.join(self.folder, "ukmacro.txt")
        with open(path, "wb") as f:
            f.write(
                ";DO NOT DELETE THIS LINE*** version=1 ***\r\nBT:biết\r\nkq:kết quả\r\n".encode()
            )
        self.window.import_macros(path)
        self.assertEqual(self.store.macros, [("bt", "bít"), ("hn", "Hà Nội"), ("kq", "kết quả")])
        self.assertEqual(self.window.toast.get_title(), "Added 1 macros from “ukmacro.txt”.")
        page = self.window.macros
        self.assertTrue(page.details_row.get_visible())
        self.assertIn("BT", page.details_row.get_title())
        self.assertTrue(page.use_file_button.get_visible())
        page.use_file_button.emit("clicked")
        self.assertEqual(self.store.macros[0], ("bt", "biết"))
        self.assertFalse(page.details_row.get_visible())
        self.window.undo()
        self.assertEqual(self.store.macros[0], ("bt", "bít"))

    def test_undo_takes_back_the_whole_file(self):
        path = os.path.join(self.folder, "evkmacro.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write("bt:biết\nkq:kết quả\n")
        self.window.import_macros(path)
        self.assertEqual(len(self.store.macros), 2)
        self.window._undo_macros()
        self.assertEqual(self.store.macros, [])
        self.assertFalse(self.window.macros.details_row.get_visible())

    def test_a_file_with_no_macros_says_so(self):
        path = os.path.join(self.folder, "notes.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write("shopping list\n")
        self.window.import_macros(path)
        self.assertEqual(self.store.macros, [])
        self.assertIn("No macros found in “notes.txt”", self.window.toast.get_title())

    def test_macros_saved_to_a_file_read_back(self):
        self.store.set_macros([("hn", "Hà Nội"), ("gio", "giờ: $TIME")])
        path = os.path.join(self.folder, "ngosen-macros.txt")
        self.window.export_macros(path)
        self.assertEqual(self.window.toast.get_title(), "Saved 2 macros to “ngosen-macros.txt”.")
        from ngosen_settings import macro_file

        self.assertEqual(macro_file.read(path).macros, self.store.macros)

    def test_keymap_add_edit_remove(self):
        page = self.window.keymap
        for bad in ("ss", " "):
            page.key_row.set_text(bad)
            self.assertFalse(page.add_button.get_sensitive(), bad)
            self.assertTrue(page.key_row.has_css_class("error"), bad)
        page.key_row.set_text("s")
        page.action.set_selected(keymap.ACTION_CODES.index("DauSac"))
        page._add()
        self.assertEqual(self.store.keymap, [("s", "DauSac")])
        self.assertEqual(page.key_row.get_text(), "")
        self.assertEqual(page.list.get_row_at_index(0).get_subtitle(), "Sắc tone")
        page.list.get_row_at_index(0).activate()
        self.assertEqual(page.key_row.get_text(), "s")
        page.action.set_selected(keymap.ACTION_CODES.index("DauHoi"))
        page._add()
        self.assertEqual(self.store.keymap, [("s", "DauHoi")])
        page._remove("s")
        self.assertEqual(self.store.keymap, [])
        self.window.undo()
        self.assertEqual(self.store.keymap, [("s", "DauHoi")])
        self.assertEqual(page.list.get_row_at_index(0).get_title(), "s")

    def test_keymap_duplicate_key_updates(self):
        page = self.window.keymap
        page.key_row.set_text("s")
        page._add()
        page.key_row.set_text("s")
        self.assertEqual(page.add_button.get_label(), "Update")
        self.assertIn("Update replaces it", page.editor.get_description())
        page.action.set_selected(keymap.ACTION_CODES.index("DauNga"))
        page._add()
        self.assertEqual(self.store.keymap, [("s", "DauNga")])
        self.assertFalse(page.editor.get_description())

    def test_keymap_preset_and_switch(self):
        page = self.window.keymap
        page.preset.set_selected(1)
        page.apply_preset()
        self.assertEqual(self.store.keymap, keymap.PRESETS[1][1])
        self.window.undo()
        self.assertEqual(self.store.keymap, [])
        self.window.rows.rows["EnableCustomKeymap"].set_active(True)
        self.assertEqual(self.settings()["EnableCustomKeymap"], "True")

    def test_keymap_hint_escapes_markup(self):
        page = self.window.keymap
        self.store.set_keymap([("&", "XoaDauThanh")])
        page.refresh()
        page.key_row.set_text("&")
        # What the label shows: libadwaita 1.5 returns the parsed text from
        # get_description(), and a label whose markup fails to parse keeps its old text.
        shown = [label.get_text() for label in labels(page.editor)]
        self.assertIn("& already does “Remove the tone mark”; Update replaces it.", shown)

    def test_keymap_unknown_action_is_not_overwritten(self):
        page = self.window.keymap
        self.store.set_keymap([("q", "FutureAction")])
        page.refresh()
        page.action.set_selected(keymap.ACTION_CODES.index("DauSac"))
        page.list.get_row_at_index(0).activate()
        self.assertEqual(page.key_row.get_text(), "q")
        shown = page.action.get_model().get_string(page.action.get_selected())
        self.assertEqual(shown, "FutureAction")
        self.assertFalse(page.add_button.get_sensitive())
        page._add()
        self.assertEqual(self.store.keymap, [("q", "FutureAction")])
        page.action.set_selected(keymap.ACTION_CODES.index("DauNga"))
        self.assertTrue(page.add_button.get_sensitive())
        page._add()
        self.assertEqual(self.store.keymap, [("q", "DauNga")])
        self.assertEqual(page.action.get_model().get_n_items(), len(keymap.ACTION_CODES))

    def test_keymap_same_preset_twice_keeps_undo(self):
        page = self.window.keymap
        page.preset.set_selected(1)
        page.apply_preset()
        toast = self.window.toast
        page.apply_preset()
        self.assertIs(self.window.toast, toast)
        self.window.undo()
        self.assertEqual(self.store.keymap, [])

    def test_switch_dialog_copies_the_command(self):
        dialog = window.pages.show_switch_dialog(self.window, self.window._show)
        dialog.emit("response", "close")
        self.assertIsNone(self.window.toast)
        dialog = window.pages.show_switch_dialog(self.window, self.window._show)
        dialog.emit("response", "copy")
        self.assertEqual(self.window.toast.get_title(), "Command copied.")
        self.assertNotIn("asks before", dialog.get_body())
        self.assertFalse(dialog.has_response("backup"))

    def test_switch_dialog_offers_a_backup_first(self):
        asked = []
        dialog = window.pages.show_switch_dialog(
            self.window, self.window._show, lambda: asked.append(True)
        )
        self.assertTrue(dialog.has_response("backup"))
        dialog.emit("response", "backup")
        self.assertEqual(asked, [True])

    def test_dictionary_add_and_remove(self):
        page = self.window.dictionary
        page.word_row.set_text("ngo ãy")
        self.assertFalse(page.add_button.get_sensitive())
        page.word_row.set_text("việt")
        self.assertFalse(page.add_button.get_sensitive())
        page.word_row.set_text("ngoãy")
        page._add()
        self.assertEqual(self.store.words, ["việt", "nam", "ngoãy"])
        self.assertEqual(page.list.get_row_at_index(0).get_title(), "ngoãy")
        page._remove("ngoãy")
        self.assertFalse(os.path.exists(self.store.dictionary_file))
        self.window.undo()
        self.assertEqual(read_text(self.store.dictionary_file), "việt\nnam\nngoãy\n")

    def test_dictionary_says_when_it_has_no_words(self):
        page = self.window.dictionary
        self.assertEqual(page.list_group.get_description(), "2 words. Search to see them.")
        page.search.set_text("zzz")
        page._show()
        self.assertEqual(page.list_group.get_description(), "No words found.")
        page.search.set_text("")
        self.window.save_words([])
        page._show()
        self.assertEqual(page.list_group.get_description(), "No words yet.")

    def test_dictionary_list_follows_the_switch(self):
        page = self.window.dictionary
        self.assertTrue(page.editor.get_sensitive())
        self.window.rows.rows["EnableDictionary"].set_active(False)
        self.assertFalse(page.editor.get_sensitive())

    def capture(self, *names):
        """Picks Other keys, then holds the keys named and lets them go."""
        row = self.window.rows.rows["ToggleKey"]
        row.set_selected(row.get_model().get_n_items() - 1)
        capture = self.window.rows.capture
        for code, name in enumerate(names):
            capture.press(name, code)
        for code in range(len(names)):
            capture.release(code)
        return capture

    def test_toggle_key_from_pressed_keys(self):
        capture = self.capture("Control_L", "grave")
        self.assertEqual(capture.shown.get_label(), "Ctrl+`")
        capture.dialog.emit("response", "save")
        self.assertEqual(self.settings()["ToggleKey"], "Control+grave")
        row = self.window.rows.rows["ToggleKey"]
        self.assertEqual(row.get_model().get_string(row.get_selected()), "Ctrl+`")

    def test_toggle_key_same_as_a_suggestion(self):
        self.capture("Shift_L", "Meta_L").dialog.emit("response", "save")
        self.assertEqual(self.settings()["ToggleKey"], window.options.TOGGLE_KEYS[1][0])

    def test_toggle_key_refused(self):
        row = self.window.rows.rows["ToggleKey"]
        before = row.get_selected()
        for names in (
            ["Control_L"],
            ["Shift_L", "a"],
            ["Super_L", "space"],
            ["Alt_L", "Caps_Lock"],
        ):
            capture = self.capture(*names)
            self.assertFalse(capture.dialog.get_response_enabled("save"), names)
            capture.dialog.emit("response", "cancel")
        self.assertNotIn("ToggleKey", self.settings())
        self.assertEqual(row.get_selected(), before)

    def test_toggle_key_note_empty_without_problem(self):
        self.assertEqual(self.capture("Control_L", "Shift_L").note.get_label(), "")

    def test_toggle_key_lost_release(self):
        row = self.window.rows.rows["ToggleKey"]
        row.set_selected(row.get_model().get_n_items() - 1)
        capture = self.window.rows.capture
        capture.press("Alt_L", 9)
        # Alt+Tab to another window: the release of Alt goes there.
        window.Gtk.Widget.notify(self.window, "is-active")
        capture.press("Control_L", 1)
        capture.press("Shift_L", 2)
        capture.release(1)
        capture.release(2)
        self.assertEqual(capture.shown.get_label(), "Ctrl+Shift")

    def test_toggle_key_gnome_shortcuts_refused(self):
        for names in (["Super_L", "a"], ["Control_L", "Alt_L"]):
            capture = self.capture(*names)
            self.assertFalse(capture.dialog.get_response_enabled("save"), names)
            capture.dialog.emit("response", "cancel")

    def test_toggle_key_navigation_keys_pass(self):
        capture = self.capture()
        self.assertFalse(capture.press("Tab", 1))
        capture.release(1)
        self.assertEqual(capture.shown.get_label(), "")
        self.assertTrue(capture.press("Control_L", 2))
        self.assertTrue(capture.press("Tab", 1))

    def test_toggle_key_shifted_repeat(self):
        row = self.window.rows.rows["ToggleKey"]
        row.set_selected(row.get_model().get_n_items() - 1)
        capture = self.window.rows.capture
        capture.press("Control_L", 0)
        capture.press("Shift_L", 1)
        capture.press("exclam", 2)
        for code in range(3):
            capture.release(code)
        self.assertEqual(capture.shown.get_label(), "Ctrl+Shift+!")
        capture.dialog.emit("response", "save")
        self.assertEqual(self.settings()["ToggleKey"], "Control+Shift+exclam")

    def test_toggle_key_modifiers_first(self):
        # The engine gets the key as the modifiers held at its press make it.
        capture = self.capture("Control_L", "1", "Shift_L")
        self.assertFalse(capture.dialog.get_response_enabled("save"))
        self.assertEqual(capture.note.get_label(), window.keys.MODIFIERS_FIRST)

    def test_toggle_key_forget_ends_navigation(self):
        capture = self.capture()
        capture.press("Shift_L", 0)
        capture.press("ISO_Left_Tab", 1)
        window.Gtk.Widget.notify(self.window, "is-active")
        capture.press("Control_L", 2)
        capture.press("Shift_L", 3)
        capture.release(2)
        capture.release(3)
        self.assertEqual(capture.shown.get_label(), "Ctrl+Shift")

    def test_toggle_key_shift_tab_navigates(self):
        capture = self.capture()
        capture.press("Shift_L", 0)
        self.assertFalse(capture.press("ISO_Left_Tab", 1))
        capture.release(1)
        capture.press("Control_L", 2)
        capture.release(2)
        capture.release(0)
        self.assertEqual(capture.note.get_label(), "")
        self.assertFalse(capture.dialog.get_response_enabled("save"))

    def test_toggle_key_unnamed_key(self):
        capture = self.capture()
        capture.press(None, 3)
        capture.press("Tab", 1)
        capture.release(1)
        capture.release(3)
        capture.press("Control_L", 4)
        capture.press("Shift_L", 5)
        capture.release(4)
        capture.release(5)
        self.assertEqual(capture.shown.get_label(), "Ctrl+Shift")

    def test_custom_binding_without_schema(self):
        # GSettings aborts the app on a missing schema or a bad path.
        self.assertEqual(window.check_page.custom_binding("not/a/path"), "")

    def test_toggle_key_stray_release(self):
        capture = self.capture()
        capture.release(5)
        self.assertEqual(capture.note.get_label(), "")
        self.assertFalse(capture.dialog.get_response_enabled("save"))

    def test_toggle_key_alt_letter_warns(self):
        capture = self.capture("Alt_L", "z")
        self.assertTrue(capture.dialog.get_response_enabled("save"))
        self.assertIn("menu bar", capture.note.get_label())

    def test_about_is_the_last_sidebar_entry(self):
        tabs = self.window.stack.get_pages()
        titles = [tabs.get_item(i).get_title() for i in range(tabs.get_n_items())]
        self.assertEqual(titles[-2:], ["Check", "About"])
        self.assertIsNone(self.window.lookup_action("about"))
        about = self.window.named_pages["about"]
        texts = [label.get_label() for label in labels(about)]
        self.assertIn("Version 1.0.0", texts)
        for name, url in (window.pages.FORK, window.pages.VMK):
            self.assertTrue(any(name in t and url in t for t in texts), name)
        self.assertIn("Licensed under the GNU General Public License v3.0", texts)

    def test_sidebar_header_shows_the_logo_and_name(self):
        sidebar = self.window.split.get_sidebar()
        header = next(w for w in descendants(sidebar) if isinstance(w, window.Adw.HeaderBar))
        images = [w.get_icon_name() for w in descendants(header) if isinstance(w, window.Gtk.Image)]
        self.assertIn(window.pages.LOGO, images)
        self.assertIn("Ngó Sen", [label.get_label() for label in labels(header)])

    def test_pages_are_listed_in_a_sidebar(self):
        tabs = self.window.stack.get_pages()
        titles = [tabs.get_item(i).get_title() for i in range(tabs.get_n_items())]
        sidebar = self.window.sidebar
        names = []
        row = sidebar.get_row_at_index(0)
        while row is not None:
            names.append(row.get_child().get_last_child().get_prev_sibling().get_label())
            row = sidebar.get_row_at_index(len(names))
        self.assertEqual(names, titles)
        sidebar.select_row(sidebar.get_row_at_index(titles.index("Check")))
        self.assertIs(self.window.stack.get_visible_child(), self.window.check.page)
        self.assertEqual(self.window.content.get_title(), "Check")
        # Shown another way, the page still names itself and its row follows.
        self.window.stack.set_visible_child(self.window.macros.page)
        index = titles.index(self.window.macros.page.get_title())
        self.assertEqual(self.window.content.get_title(), titles[index])
        self.assertEqual(sidebar.get_selected_row().get_index(), index)
        left = len(self.window.check.findings)
        self.assertEqual(self.window.check_badge.get_label(), str(left))
        self.assertEqual(self.window.check_badge.get_visible(), left > 0)

    def search(self, text):
        self.window.search_entry.set_text(text)
        self.window._on_search(self.window.search_entry)
        results, i = [], 0
        while (row := self.window.results.get_row_at_index(i)) is not None:
            results.append(row)
            i += 1
        return results

    def test_a_found_setting_opens_on_its_page_with_the_focus(self):
        free = self.window.rows.rows["FreeMarking"]
        results = self.search("more freedom")
        self.assertEqual([r.found[0] for r in results if hasattr(r, "found")], [free])
        self.assertEqual(self.window.side_stack.get_visible_child_name(), "results")
        self.window.stack.set_visible_child(self.window.check.page)
        self.window.search_entry.emit("activate")
        self.assertIs(self.window.stack.get_visible_child(), free.get_ancestor(Adw.PreferencesPage))
        self.assertIs(self.window.get_focus(), free)
        self.assertEqual(self.window.side_stack.get_visible_child_name(), "pages")
        self.assertEqual(self.window.search_entry.get_text(), "")

    def test_search_ignores_tone_marks_and_case(self):
        self.assertEqual(window.search.fold("Chính TẢ Đúng"), "chinh ta dung")
        self.assertTrue(any(hasattr(r, "found") for r in self.search("FREEDOM")))

    def test_spell_check_is_not_a_setting(self):
        self.assertIn("AutoNonVnRestore", self.window.rows.rows)
        self.assertIn("ShowMenuAutoRestore", self.window.rows.rows)
        self.assertNotIn("SpellCheck", self.window.rows.rows)
        self.assertNotIn("ShowMenuSpellCheck", self.window.rows.rows)

    def test_enter_right_after_typing_opens_what_was_typed(self):
        self.search("macro")
        self.window.search_entry.set_text("more freedom")
        self.window.search_entry.emit("activate")
        self.assertIs(self.window.get_focus(), self.window.rows.rows["FreeMarking"])

    def test_the_users_own_entries_are_not_settings(self):
        # A macro row's title is its abbreviation.
        self.window.macros.key_row.set_text("zqx")
        self.window.macros.value_row.set_text("khô gà")
        self.window.macros._add()
        (result,) = self.search("zqx")
        self.assertFalse(hasattr(result, "found"))
        self.assertEqual(result.get_child().get_label(), "No settings found")

    def test_find_shows_the_sidebar_of_a_narrow_window(self):
        self.window.split.set_collapsed(True)
        self.window.split.set_show_content(True)
        self.window.focus_search()
        self.assertFalse(self.window.split.get_show_content())
        self.assertIs(
            self.window.get_focus().get_ancestor(window.Gtk.SearchEntry), self.window.search_entry
        )

    def test_every_whats_new_button_leads_somewhere(self):
        targets = [f["target"] for f in window.whats_new.FEATURES + window.whats_new.TIPS]
        for kind, name in filter(None, targets):
            if kind == "setting":
                self.assertTrue(self.window.open_setting(name), name)
                # An entry row hands focus to the text inside it.
                focus, row = self.window.get_focus(), self.window.rows.rows[name]
                self.assertTrue(focus is row or focus.is_ancestor(row), name)
            else:
                self.window.show_page(name)
                self.assertIs(self.window.visible_page(), self.window.named_pages[name])

    def test_a_feature_link_opens_its_web_page(self):
        page = self.window.whats_new.page
        urls = [getattr(b, "url", None) for b in descendants(page)]
        self.assertIn("https://ngosen.github.io/ngo-sen-cho-windows/", urls)

    def test_the_tip_opens_the_tips(self):
        self.window.typing.tip_row.emit("activated")
        self.assertIs(self.window.stack.get_visible_child(), self.window.whats_new.page)
        self.assertIs(self.window.get_focus(), self.window.whats_new.tip_rows[0])

    def test_button_labels_never_break(self):
        page = self.window.whats_new.page
        buttons = [w for w in descendants(page) if isinstance(w, window.Gtk.Button)]
        self.assertTrue(any("{}" not in b.get_child().get_label() for b in buttons))
        for button in buttons:
            label = button.get_child()
            self.assertTrue(
                not label.get_wrap() or label.get_width_chars() >= len(label.get_label()),
                label.get_label(),
            )

    def test_page_from_the_command_line(self):
        self.assertEqual(window.requested_page(["x", "--page", "whats-new"]), "whats-new")
        self.assertIsNone(window.requested_page(["x", "--page"]))
        self.assertIsNone(window.requested_page(["x"]))
        self.window.show_page("whats-new")
        self.assertIs(self.window.stack.get_visible_child(), self.window.whats_new.page)
        self.window.show_page("no-such-page")
        self.assertIs(self.window.stack.get_visible_child(), self.window.whats_new.page)

    def test_whats_new_and_tips_are_not_settings(self):
        self.assertFalse([r for r in self.search("per app") if hasattr(r, "found")])
        # The tip above the typing settings is picked at random; a short one is short enough to match.
        short = {"text": "Space twice types a period.", "target": None}
        with mock.patch.object(window.whats_new, "random_tip", return_value=short):
            self.window.destroy()
            self.window = window.Window(
                None, self.store, self.window.rows.names, "1.0.0", FakeSources()
            )
        self.assertFalse([r for r in self.search("space twice") if hasattr(r, "found")])

    def test_check_page_counts_the_steps_left(self):
        check = self.window.check
        self.assertEqual(self.window.check_tab.get_badge_number(), len(check.findings))
        self.assertEqual(len(check.rows), len(check.found))
        self.assertIn("Ngó Sen", check.report_text())
        rules = os.path.join(self.folder, "ngosen-app-rules.conf")
        self.assertEqual(check.app_modes_file, rules)

    def test_check_page_reads_the_typing_mode(self):
        self.window.save("DirectTyping", "True")
        self.assertTrue(self.window.check.facts.direct_typing)
        # Picked from the engine's menu, which writes the file without the window.
        with open(self.store.settings_file, "w", encoding="utf-8") as f:
            f.write("DirectTyping=False\n")
        self.assertFalse(self.window.check.direct_typing())

    def test_chosen_value_is_never_cut(self):
        # A wrapped subtitle can leave the value no room, so "Ctrl+Shift" showed as "C…".
        self.window.save(
            "ToggleKey", "Control+Shift_L Control+Shift_R Shift+Control_L Shift+Control_R"
        )
        self.window.rows.refresh()
        self.window.present()
        row = self.window.rows.rows["ToggleKey"]
        context = GLib.MainContext.default()
        shown = []
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if not context.iteration(False):
                time.sleep(0.01)
            shown = [
                label
                for label in labels(row)
                if label.get_text() == "Ctrl+Shift"
                and label.get_ancestor(window.Gtk.Popover) is None
            ]
            if shown:
                break
        self.assertEqual(len(shown), 1, [label.get_text() for label in labels(row)])
        self.assertEqual(shown[0].get_ellipsize(), Pango.EllipsizeMode.NONE)

    def tearDown(self):
        self.window.destroy()
        context = GLib.MainContext.default()
        while context.pending():
            context.iteration(False)


if __name__ == "__main__":
    unittest.main()
