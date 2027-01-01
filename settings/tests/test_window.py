# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

from ngosen_settings import app_names, ini, keymap, learned, my_words, options, per_app
from ngosen_settings.store import Store, read_text, write_text

try:
    from ngosen_settings import window  # Picks the GTK and libadwaita versions first.

    Adw, GLib = window.Adw, window.GLib
    from gi.repository import Gtk, Pango
except (ImportError, ValueError):
    window = None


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
            "UiLanguage": "Vietnamese",
            "ConvertKey": "",
            "ConvertFrom": "TCVN3 (ABC)",
            "ConvertTo": "Unicode",
            "ConvertCase": "Keep",
            "ConvertStripDiacritics": "False",
            "GuessDiacritics": "True",
            "FixTypos": "True",
            "LearnDiacritics": "True",
            "ChatShorthand": "True",
            "ShortFinals": "False",
            "ShortOnsets": "False",
            "BiAnLevel": "1",
            "BiAnHints": "Pause",
            "BiAnHintShorter": "True",
            "BiAnMendTone": "True",
            "BiAnWriteY": "False",
        }


CAN_RUN = bool(window and os.environ.get("DISPLAY"))
# CI sets this, so a missing package fails the run instead of skipping these tests.
REQUIRED = os.environ.get("NGOSEN_WINDOW_TESTS") == "required"


def settle():
    context = GLib.MainContext.default()
    while context.pending():
        context.iteration(False)


def wait_for(done, seconds=5):
    deadline = time.monotonic() + seconds
    while not done() and time.monotonic() < deadline:
        settle()
        time.sleep(0.01)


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
        # What the user learned here must not reach a test, nor a test it.
        os.environ["XDG_DATA_HOME"] = os.path.join(self.folder, "data")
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
            "LearnedNewWords": ("true", "côg\t2\ngemini\t5"),
            "OpenApps": ("true", ""),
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
        self.window.rows.rows["EnableMacro"].set_active(False)
        self.assertEqual(
            self.settings(), {"FreeMarking": "True", "FutureKey": "kept", "EnableMacro": "False"}
        )
        self.assertIsNotNone(self.window.toast)
        self.window.undo()
        self.assertNotIn("EnableMacro", self.settings())
        self.assertTrue(self.window.rows.rows["EnableMacro"].get_active())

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

    def test_the_switch_rows_save_whether_the_menu_shows_them(self):
        rows = self.window.rows.rows
        rows["ShowModeLatex"].set_active(True)
        rows["ShowModeLatex"].set_active(False)
        self.assertEqual(self.settings()["ShowModeLatex"], "False")
        page = self.window.advanced.page
        for key in ("ModeMenuKey", *options.MODE_SWITCHES):
            self.assertIs(rows[key].get_ancestor(Adw.PreferencesPage), page, key)

    def test_a_switch_row_names_the_apps_it_is_on_in(self):
        latex = os.path.join(self.folder, "ngosen-latex-apps.conf")
        write_text(latex, "texstudio\n")
        write_text(os.path.join(self.folder, "ngosen-teencode-apps.conf"), "a\nb\nc\nd\n")
        self.window._refresh_apps()
        rows = self.window.modes.switch_rows
        self.assertTrue(rows["ShowModeLatex"].get_subtitle().endswith("\nOn in texstudio"))
        self.assertTrue(rows["ShowModeTeencode"].get_subtitle().endswith("\nOn in 4 apps"))
        self.assertTrue(rows["ShowModeVim"].get_subtitle().endswith("\nNot on in any app."))

    def test_teencode_left_out_of_the_menu_says_why(self):
        note = self.window.modes.teencode_note
        # FakeEngine leaves Auto Restore off, so teencode is left out.
        self.assertTrue(note.get_visible())
        note.button.emit("clicked")
        self.assertIs(self.window.visible_page(), self.window.advanced.page)
        self.assertTrue(self.window.advanced.folds[options.FIXING_GROUP].get_expanded())
        self.settle(lambda: self.window.get_focus() is not None)
        focus = self.window.get_focus()
        self.assertTrue(
            focus.is_ancestor(self.window.rows.rows["AutoNonVnRestore"])
            or focus is self.window.rows.rows["AutoNonVnRestore"]
        )
        self.window.save("AutoNonVnRestore", "True")
        self.assertFalse(note.get_visible())

    def settle(self, done, seconds=5):
        """Runs the main loop until done() holds, as a group slides open only then."""
        self.window.present()
        context = GLib.MainContext.default()
        deadline = time.monotonic() + seconds
        while not done() and time.monotonic() < deadline:
            if not context.iteration(False):
                time.sleep(0.01)

    def sidebar_titles(self):
        titles, i = [], 0
        while (row := self.window.sidebar.get_row_at_index(i)) is not None:
            titles.append(row.get_child().get_last_child().get_prev_sibling().get_label())
            i += 1
        return titles

    def selected_sidebar_title(self):
        return self.sidebar_titles()[self.window.sidebar.get_selected_row().get_index()]

    def test_the_sidebar_after_the_regroup(self):
        self.assertEqual(
            self.sidebar_titles(),
            [
                "Typing",
                "BiAn typing",
                "Quick typing",
                "Advanced",
                "Per app",
                "Convert",
                "What's new & tips",
                "Check my machine",
                "About",
            ],
        )

    def test_moved_settings_sit_in_their_folded_group(self):
        rows, advanced = self.window.rows.rows, self.window.advanced
        folded = [group for group in options.ADVANCED_GROUPS if group[0] != options.OTHER_GROUP]
        for title, keys in folded:
            fold = advanced.folds[title]
            self.assertFalse(fold.get_expanded(), title)
            for key in keys:
                self.assertIs(rows[key].get_ancestor(Adw.ExpanderRow), fold, key)
        self.assertEqual(advanced.folds[options.MODE_GROUP].get_subtitle(), "6 settings")
        self.assertEqual(advanced.folds[options.LISTS_GROUP].get_subtitle(), "2 settings")
        # Đoán dấu leads Fixing words, as in fcitx5.
        self.assertEqual(options.ADVANCED_GROUPS[0][1][0], "GuessDiacritics")
        self.assertEqual(advanced.folds[options.FIXING_GROUP].get_subtitle(), "7 settings")
        # The Cứu chữ switch stays where a user who turned it off can turn it back on.
        fixing = advanced.folds[options.FIXING_GROUP]
        self.assertIs(rows["RetypeAfterSwitch"].get_ancestor(Adw.ExpanderRow), fixing)
        # Teencode per app sits with the mode menu that turns it on.
        self.assertTrue(self.window.teencode.box.is_ancestor(advanced.folds[options.MODE_GROUP]))

    def test_no_folded_group_hides_a_single_setting(self):
        rows, folds = self.window.rows.rows, self.window.advanced.folds
        self.assertNotIn("1 setting", [fold.get_subtitle() for fold in folds.values()])
        for key in ("OutputCharset", "DoubleHyphenToEmDash", "UiLanguage"):
            self.assertIsNone(rows[key].get_ancestor(Adw.ExpanderRow), key)
            self.assertEqual(rows[key].get_ancestor(Adw.PreferencesGroup).get_title(), "Other")

    def test_every_page_name_opens_its_place(self):
        win = self.window
        sidebar = {
            "typing": (win.typing.page, "Typing"),
            "quick": (win.quick.page, "Quick typing"),
            "advanced": (win.advanced.page, "Advanced"),
            "per-app": (win.per_app.page, "Per app"),
            "convert": (win.convert.page, "Convert"),
            "whats-new": (win.whats_new.page, "What's new & tips"),
            "check": (win.check.page, "Check my machine"),
            "about": (win.about, "About"),
        }
        for name, (page, title) in sidebar.items():
            win.show_page(name)
            self.assertIs(win.visible_page(), page, name)
            self.assertEqual(self.selected_sidebar_title(), title, name)
            self.assertEqual(win.content.get_title(), title, name)
            self.assertFalse(win.back.get_visible(), name)
        subpages = {
            "dictionary": (win.dictionary.page, "Dictionary & keymap"),
            "keymap": (win.keymap.page, "Dictionary & keymap"),
        }
        for name, (page, title) in subpages.items():
            win.show_page("typing")
            win.show_page(name)
            self.assertIs(win.visible_page(), page, name)
            self.assertEqual(self.selected_sidebar_title(), "Advanced", name)
            self.assertEqual(win.content.get_title(), title, name)
            self.assertTrue(win.back.get_visible(), name)
            win.back.emit("clicked")
            self.assertIs(win.visible_page(), win.advanced.page, name)
            self.assertFalse(win.back.get_visible(), name)
        # The engine's notification and older links still open the macros, now on Quick typing.
        win.show_page("typing")
        win.show_page("macros")
        self.assertIs(win.visible_page(), win.quick.page)
        self.assertEqual(self.selected_sidebar_title(), "Quick typing")
        self.assertEqual(window.PAGE_ALIASES, {"macros": "quick"})
        # The Modes page is now a folded group of Advanced, opened for whoever asks for it.
        win.show_page("typing")
        win.show_page("modes")
        self.assertIs(win.visible_page(), win.advanced.page)
        folds = win.advanced.folds
        self.assertTrue(folds[options.MODE_GROUP].get_expanded())
        self.assertFalse(folds[options.FIXING_GROUP].get_expanded())
        self.assertEqual(window.OLD_PAGES, {"modes": ("advanced", options.MODE_GROUP)})

    def test_every_old_page_name_opens_its_new_place(self):
        """Engine notifications, older links and --page still name the pages that went."""
        win, rows = self.window, self.window.rows.rows
        folds = win.advanced.folds
        # name: (page shown, sidebar entry, row with the focus or None, group opened or None)
        places = {
            "guessing": (win.typing.page, "Typing", rows["LearnDiacritics"], None),
            "macros": (win.quick.page, "Quick typing", None, None),
            "modes": (win.advanced.page, "Advanced", None, options.MODE_GROUP),
            "per-app": (win.per_app.page, "Per app", None, None),
            "dictionary": (win.dictionary.page, "Advanced", None, None),
            "keymap": (win.keymap.page, "Advanced", None, None),
        }
        for name, (page, entry, row, group) in places.items():
            with self.subTest(name):
                win.show_page("whats-new")
                win.show_page(name)
                self.assertIs(win.visible_page(), page)
                self.assertEqual(self.selected_sidebar_title(), entry)
                if group is not None:
                    self.assertEqual(
                        [t for t, fold in folds.items() if fold.get_expanded()], [group]
                    )
                if row is not None:
                    self.settle(lambda row=row: win.get_focus() is row)
                    self.assertIs(win.get_focus(), row)
        self.assertNotIn("guessing", win.named_pages)

    def test_the_typing_page_holds_fixing_and_learning(self):
        typing, rows = self.window.typing, self.window.rows.rows
        self.assertEqual(
            [title for title in self.group_titles(typing.page) if title],
            ["Fixing typos", "Learning", "Try it"],
        )
        for key in ("InputMethod", "ToggleKey", "FixTypos", "LearnDiacritics"):
            self.assertIs(rows[key].get_ancestor(Adw.PreferencesPage), typing.page, key)
        self.assertIs(typing.learned_row.get_ancestor(Adw.PreferencesPage), typing.page)
        typing.learned_row.emit("activated")
        self.assertIs(self.window.visible_page(), self.window.learned.page)
        self.assertTrue(self.window.back.get_visible())
        self.window.back.emit("clicked")
        self.assertIs(self.window.visible_page(), typing.page)
        # The running line, then the tip, above the settings; neither is a setting to find.
        header = typing.running_row.get_ancestor(Adw.PreferencesGroup)
        self.assertTrue(typing.tip_row.is_ancestor(header))
        self.assertTrue(typing.table_note.is_ancestor(header))
        # Not the machine running the tests: an IBus another test started may not answer.
        self.check_with()
        self.assertEqual(typing.running_row.get_subtitle(), "Typing goes wrong in an app?")
        # Đoán dấu went with the other fixes to Advanced.
        fixing = self.window.advanced.folds[options.FIXING_GROUP]
        self.assertIs(rows["GuessDiacritics"].get_ancestor(Adw.ExpanderRow), fixing)
        for removed in ("KeepAfter", "GuessFixStrength", "WideFixing", "WordPhrases"):
            self.assertNotIn(removed, rows)

    def check_with(self, **kwargs):
        from tests.test_system_check import facts

        found = facts(**kwargs)
        with mock.patch.object(window.check_page.system_check, "collect", return_value=found):
            self.window.check.run()

    def test_the_running_line_follows_the_check(self):
        typing = self.window.typing
        self.check_with()
        self.assertEqual(typing.running_row.get_title(), "Ngó Sen is running, typing Telex.")
        self.window.save("InputMethod", "VNI")
        self.assertEqual(typing.running_row.get_title(), "Ngó Sen is running, typing VNI.")
        # Switched to English or to another source, it still runs.
        self.check_with(current_engine="xkb:us::eng")
        self.assertIn("is running", typing.running_row.get_title())
        self.check_with(in_gnome_sources=False)
        self.assertEqual(typing.running_row.get_title(), "Ngó Sen is not running.")
        self.check_with(engine_known=False)
        self.assertEqual(typing.running_row.get_title(), "Ngó Sen is not running.")
        typing.running_row.emit("activated")
        self.assertIs(self.window.visible_page(), self.window.check.page)

    def test_user_answers_when_the_app_hides_its_text(self):
        check, log = self.window.check, window.check_page.typing_log
        test = log.AppTest(path="log", program="edge", frontend="xim")
        with mock.patch.object(log, "read_latest", return_value=test):
            check.read_typing_log()
        self.assertTrue(check.verdict_buttons.get_visible())
        self.assertIn("edge (xim)", check.app_result.get_title())
        check.wrong_btn.emit("clicked")
        self.assertFalse(check.verdict_buttons.get_visible())
        self.assertIn("App test: edge (xim)", check.report_text())
        self.assertIn("result: wrong", check.report_text())

    def test_a_log_without_typing_asks_nothing(self):
        check, log = self.window.check, window.check_page.typing_log
        for test in (None, log.AppTest(path="log")):
            with mock.patch.object(log, "read_latest", return_value=test):
                check.read_typing_log()
            self.assertFalse(check.verdict_buttons.get_visible())
            self.assertTrue(check.app_result.get_visible())

    def test_the_check_page_says_whether_new_versions_arrive(self):
        check = self.window.check
        repo = window.check_page.system_check.update_repo
        for state, linked in ((repo.ON, False), (repo.OFF, True), (repo.NONE, False)):
            self.check_with(update_repo=state)
            self.assertEqual(check.version_link.get_visible(), linked, state)
        self.assertNotIn("repository", check.version.get_text())

    def test_revisiting_typing_runs_no_check(self):
        """A check can block on IBus for seconds; it runs when the window opens and on Check."""
        win, ran = self.window, []
        self.settle(lambda: win.typing.page.get_mapped())
        with mock.patch.object(
            window.check_page.system_check, "collect", side_effect=lambda *a, **k: ran.append(1)
        ):
            win.show_page("convert")
            win.show_page("typing")
            self.settle(lambda: False, 0.3)
        self.assertEqual(ran, [])

    def test_the_running_line_makes_no_claim_when_ibus_does_not_answer(self):
        typing = self.window.typing
        self.check_with(engine_list_read=False)
        self.assertEqual(typing.running_row.get_title(), "Typing goes wrong in an app?")
        # The Check page reports such a machine as before.
        self.assertEqual(self.window.check.findings, [])

    def test_long_hints_unfold_in_place(self):
        rows = self.window.rows.rows
        self.assertEqual(
            sorted(options.MORE),
            [
                "ChatShorthandInTerminals",
                "FixTypos",
                "GuessDiacritics",
                "LearnDiacritics",
                "ModeMenuKey",
                "OutputCharset",
                "RetoneSelection",
                "RetypeAfterSwitch",
            ],
        )
        for key, more in options.MORE.items():
            with self.subTest(key):
                row = rows[key]
                last = "\n" + options.EXAMPLES[key] if key in options.EXAMPLES else ""
                self.assertEqual(row.get_subtitle(), options.HINTS[key] + last)
                self.assertTrue(row.more_button.get_visible())
                row.more_button.emit("clicked")
                self.assertEqual(row.get_subtitle(), f"{options.HINTS[key]} {more}{last}")
                self.assertFalse(row.more_button.get_visible())

    def test_the_keys_to_try_end_the_hint_on_a_line_of_their_own(self):
        rows = self.window.rows.rows
        self.assertEqual(len(options.EXAMPLES), 17)
        for key, keys_to_try in options.EXAMPLES.items():
            with self.subTest(key):
                self.assertEqual(rows[key].get_subtitle().split("\n")[-1], keys_to_try)
        row = rows["AutoNonVnRestore"]
        self.assertEqual(row.get_subtitle(), "Typing google still gives google, not gôgle.")
        rows["ChatShorthandInTerminals"].more_button.emit("clicked")
        rows["InputMethod"].set_selected(1)
        self.assertEqual(self.settings()["InputMethod"], "VNI")
        self.assertEqual(row.get_subtitle(), "Typing iphone17 still gives iphone17, not iphoné7.")
        for key, keys_to_try in {
            "ChatShorthandInTerminals": "cd ko → cd không    hoc5 snih → học sinh",
            "AutoCapitalizeAfterPunctuation": "ban. to6i → ban. Tôi",
            "PreferEnglish": "is → is    now → now",
            "LockWordModifier": "tun4, Ctrl → tũn",
        }.items():
            with self.subTest(key):
                self.assertEqual(rows[key].get_subtitle().split("\n")[-1], keys_to_try)
        # The rest of a hint, once asked for, stays when the keys change.
        self.assertIn(
            options.MORE["ChatShorthandInTerminals"],
            rows["ChatShorthandInTerminals"].get_subtitle().split("\n")[0],
        )
        self.assertEqual(
            rows["FixTypos"].get_subtitle(),
            "Fixes a word whose keys slipped, keeping the marks you typed.\nxem phmi → xem phim",
        )

    def test_dictionary_and_keymap_say_when_they_are_not_in_use(self):
        win = self.window
        dictionary, keymap_page = win.dictionary.status, win.keymap.status
        self.assertFalse(dictionary.get_visible())
        win.save("AutoNonVnRestore", "False")
        self.assertTrue(dictionary.get_visible())
        self.assertEqual(
            dictionary.get_title(), "Not in use now: turn on Auto Restore Invalid Words."
        )
        self.assertIs(dictionary.get_ancestor(Adw.PreferencesPage), win.dictionary.page)
        self.assertFalse(dictionary.searchable)
        win.undo()
        self.assertFalse(dictionary.get_visible())
        self.assertEqual(keymap_page.get_title(), "Not in use now: choose Custom in Input Method.")
        self.assertIs(keymap_page.get_ancestor(Adw.PreferencesPage), win.keymap.page)
        win.rows.rows["EnableCustomKeymap"].set_active(True)
        self.assertEqual(keymap_page.get_title(), "Not in use now: choose Custom in Input Method.")
        win.rows.rows["EnableCustomKeymap"].set_active(False)
        self.assertEqual(
            keymap_page.get_title(),
            "Not in use now: turn on Custom Keymap and choose Custom in Input Method.",
        )
        win.save("InputMethod", "Custom")
        self.assertEqual(keymap_page.get_title(), "Not in use now: turn on Custom Keymap.")
        win.rows.rows["EnableCustomKeymap"].set_active(True)
        self.assertFalse(keymap_page.get_visible())

    def test_moved_rows_are_found_where_they_are_now(self):
        rows, win = self.window.rows.rows, self.window
        for query, key, page in (
            ("add marks", "GuessDiacritics", win.advanced.page),
            ("learn from what", "LearnDiacritics", win.typing.page),
            ("fix mistyped", "FixTypos", win.typing.page),
            ("sửa chữ gõ sai", "FixTypos", win.typing.page),
        ):
            with self.subTest(query):
                results = [r for r in self.search(query) if hasattr(r, "found")]
                self.assertEqual([r.found for r in results], [(rows[key], page)])
        # The name of the page they were on finds them all.
        results = [r for r in self.search("word guessing") if hasattr(r, "found")]
        self.assertEqual(
            [r.found[0] for r in results],
            [rows["FixTypos"], rows["LearnDiacritics"], rows["GuessDiacritics"]],
        )
        win.open_result(results[-1])
        self.assertTrue(win.advanced.folds[options.FIXING_GROUP].get_expanded())
        self.settle(lambda: win.get_focus() is rows["GuessDiacritics"])
        self.assertIs(win.get_focus(), rows["GuessDiacritics"])

    def group_titles(self, page):
        found = []
        for widget in descendants(page):
            if isinstance(widget, Adw.PreferencesGroup):
                found.append(widget.get_title())
        return found

    def test_quick_typing_holds_the_macros_then_the_typing_keys(self):
        quick = self.window.quick
        self.assertEqual(
            [title for title in self.group_titles(quick.page) if title],
            [
                "Macros",
                "Chat abbreviations",
                "Macro Files",
                "Your macros",
                "Typing keys",
                "Short typing",
                "Punctuation and capitals",
            ],
        )
        rows = self.window.rows.rows
        for key in (
            "EnableMacro",
            "TimeFormat",
            "DateFormat",
            "ChatShorthand",
            "ChatShorthandInTerminals",
            "W2U",
            "BracketTransform",
            "ShortFinals",
            "ShortOnsets",
            "DoubleSpaceToPeriod",
            "AutoCapitalizeAfterPunctuation",
            "CapitalizeStartOfText",
        ):
            self.assertIs(rows[key].get_ancestor(Adw.PreferencesPage), quick.page, key)
        # The savings line comes first, then the macro switches, the editor and the list.
        first = [w for w in descendants(quick.page) if isinstance(w, Adw.PreferencesGroup)][0]
        self.assertTrue(quick.savings_row.is_ancestor(first))
        self.assertIs(self.window.macros.list.get_ancestor(Adw.PreferencesPage), quick.page)
        typing = [label.get_label() for label in labels(self.window.typing.page)]
        for gone in ("Typing keys", "Punctuation and capitals"):
            self.assertNotIn(gone, typing)

    def test_short_typing_switches_save_and_the_savings_line_follows(self):
        quick, rows = self.window.quick, self.window.rows.rows
        # W2U is Non-Start in the engine's settings.
        self.assertEqual(
            quick.savings_row.get_title(),
            "You now press about 1% fewer keys than typing every word in full.",
        )
        rows["ShortFinals"].set_active(True)
        self.assertEqual(self.settings()["ShortFinals"], "True")
        self.assertEqual(
            quick.savings_row.get_title(),
            "You now press about 4% fewer keys than typing every word in full.",
        )
        self.assertTrue(
            rows["ShortFinals"]
            .get_subtitle()
            .endswith("Saves about 3% of the keys.\nkhoog → không    ah → anh")
        )
        self.assertEqual(
            quick.short_typing.get_description(), "Words typed in full still come out right."
        )
        self.window.undo()
        self.assertEqual(self.settings().get("ShortFinals", "False"), "False")
        self.assertFalse(rows["ShortFinals"].get_active())
        self.assertIn("1%", quick.savings_row.get_title())
        # Short typing does nothing with VIQR, so the page says so instead of a saving.
        self.window.save("InputMethod", "VIQR")
        self.assertFalse(quick.savings_row.get_visible())
        self.assertIn("choose Telex or VNI", quick.short_typing.get_description())
        self.assertNotIn("Saves about", rows["ShortOnsets"].get_subtitle())

    def test_a_short_typing_switch_is_found_and_opened(self):
        row = self.window.rows.rows["ShortOnsets"]
        results = [r for r in self.search("one key for đ start") if hasattr(r, "found")]
        self.assertEqual([r.found[0] for r in results], [row])
        self.window.open_result(results[0])
        self.assertIs(self.window.visible_page(), self.window.quick.page)
        self.settle(lambda: self.window.get_focus() is row)
        self.assertIs(self.window.get_focus(), row)
        # A moved row is found on its new page by its group's name too.
        results = [r for r in self.search("typing keys") if hasattr(r, "found")]
        self.assertEqual([r.found[0] for r in results], [self.window.rows.rows["W2U"]])

    def test_advanced_rows_open_their_page_and_back_returns(self):
        win = self.window
        self.assertNotIn("per-app", win.advanced.links)
        for name, page in (
            ("dictionary", win.dictionary.page),
            ("keymap", win.keymap.page),
        ):
            win.show_page("advanced")
            win.advanced.links[name].emit("activated")
            self.assertIs(win.visible_page(), page, name)
            win.back.emit("clicked")
            self.assertIs(win.visible_page(), win.advanced.page, name)

    def test_a_setting_in_a_folded_group_is_found_and_opened(self):
        row = self.window.rows.rows["LockWordModifier"]
        results = [r for r in self.search(row.get_title()) if hasattr(r, "found")]
        self.assertEqual([r.found[0] for r in results], [row])
        self.window.open_result(results[0])
        self.assertIs(self.window.visible_page(), self.window.advanced.page)
        self.assertTrue(self.window.advanced.folds[options.FIXING_GROUP].get_expanded())
        self.settle(lambda: self.window.get_focus() is row)
        self.assertIs(self.window.get_focus(), row)

    def test_a_setting_below_the_folded_groups_is_found_and_focused(self):
        row = self.window.rows.rows["UiLanguage"]
        for query in ("appearance", "interface language"):
            results = [r for r in self.search(query) if hasattr(r, "found")]
            self.assertEqual([r.found[0] for r in results], [row], query)
        self.window.open_result(results[0])
        self.assertIs(self.window.visible_page(), self.window.advanced.page)
        self.settle(lambda: self.window.get_focus() is row)
        self.assertIs(self.window.get_focus(), row)

    def test_a_group_name_is_found_and_opens_its_folded_group(self):
        results = [r for r in self.search("fixing words") if hasattr(r, "found")]
        self.assertEqual(len(results), 1)
        first = self.window.rows.rows["GuessDiacritics"]
        self.assertIs(results[0].found[0], first)
        self.window.open_result(results[0])
        self.assertTrue(self.window.advanced.folds[options.FIXING_GROUP].get_expanded())
        self.settle(lambda: self.window.get_focus() is first)
        self.assertIs(self.window.get_focus(), first)
        # A group with links only opens too.
        results = [r for r in self.search("dictionary and keymap") if hasattr(r, "found")]
        self.assertEqual(len(results), 1)
        self.window.open_result(results[0])
        self.assertTrue(self.window.advanced.folds[options.LISTS_GROUP].get_expanded())

    def test_a_setting_on_a_subpage_is_found_and_back_returns(self):
        row = self.window.rows.rows["EnableDictionary"]
        results = [r for r in self.search("custom dictionary") if hasattr(r, "found")]
        self.assertEqual([r.found[0] for r in results], [row])
        self.window.open_result(results[0])
        self.assertIs(self.window.visible_page(), self.window.dictionary.page)
        self.assertEqual(self.selected_sidebar_title(), "Advanced")
        self.settle(lambda: self.window.get_focus() is row)
        self.assertIs(self.window.get_focus(), row)
        self.window.back.emit("clicked")
        self.assertIs(self.window.visible_page(), self.window.advanced.page)

    def test_the_fcitx5_edition_group_is_on_about(self):
        texts = [label.get_label() for label in labels(self.window.about)]
        self.assertIn("In the fcitx5 edition", texts)
        self.assertIn("Switch to the fcitx5 edition", texts)
        typing = [label.get_label() for label in labels(self.window.typing.page)]
        self.assertNotIn("In the fcitx5 edition", typing)

    def test_hints_name_the_page_the_mode_menu_is_on(self):
        self.assertIn("Advanced page", window.pages.teencode_hint("", "True"))

    def test_teencode_off_in_an_app_and_undo(self):
        path = os.path.join(self.folder, "ngosen-teencode-apps.conf")
        write_text(path, "# Apps where Ngó Sen keeps teencode, one per line\ndiscord\n")
        group = self.window.teencode
        self.window._refresh_apps()
        self.assertEqual(group.apps.get_row_at_index(0).get_title(), "discord")
        self.assertIn("` then t", group.hint.get_label())
        status = self.window.rows.rows["ShowModeTeencode"].get_ancestor(Adw.ActionRow)
        self.assertIn("discord", " ".join(label.get_label() for label in labels(status)))
        group.on_off("discord")
        self.assertNotIn("discord", read_text(path))
        # The status line under Show teencode, in the same group, follows the list.
        self.assertNotIn("discord", " ".join(label.get_label() for label in labels(status)))
        self.assertEqual(group.apps.get_row_at_index(0).get_title(), "Not on in any app.")
        self.assertIsNotNone(self.window.toast)
        self.window.undo()
        self.assertIn("discord", read_text(path))
        self.assertEqual(group.apps.get_row_at_index(0).get_title(), "discord")

    def test_settings_that_need_a_switch_grey_out(self):
        rows = self.window.rows.rows
        rows["GuessDiacritics"].set_active(False)
        rows["FixTypos"].set_active(False)
        self.assertEqual(self.settings()["FixTypos"], "False")
        # Learning runs with both off.
        self.assertTrue(rows["LearnDiacritics"].get_sensitive())
        rows["ChatShorthand"].set_active(True)
        self.assertTrue(rows["ChatShorthandInTerminals"].get_sensitive())
        rows["ChatShorthand"].set_active(False)
        self.assertFalse(rows["ChatShorthandInTerminals"].get_sensitive())
        # Undo puts the switch back, and what needs it with it.
        self.window.undo()
        self.assertTrue(rows["ChatShorthandInTerminals"].get_sensitive())

    def test_macros_in_english_and_guessing_in_terminals_are_hidden(self):
        # As in fcitx5: the engine still reads them, and a value saved earlier stays.
        for key in ("EnableMacroInOffMode", "GuessInTerminals"):
            self.assertNotIn(key, self.window.rows.rows, key)
            self.assertIn(key, options.HIDDEN_SETTINGS, key)
        self.assertEqual(options.MACRO_SWITCHES, ["EnableMacro"])

    def test_no_emoji_suggestion_box_or_sayings(self):
        for key in (
            "EmojiSuggestions",
            "EmojiOfferAt",
            "EmojiPlacement",
            "EmojiBuiltinWords",
            "YahooEmoticons",
            "EnglishEmojiKeywords",
            "ShowModeEmoji",
            "ShortcutEmoji",
            "ShowModeSuggest",
            "ShortcutSuggest",
            "PhraseSuggestions",
            "GuessSayings",
        ):
            self.assertNotIn(key, self.window.rows.rows)
        self.assertNotIn("emoji", self.window.named_pages)
        self.assertEqual(window.search.find(self.window.search_pages, "emoji"), [])

    def test_fix_typos_has_a_group_of_its_own(self):
        rows = self.window.rows.rows
        group = rows["FixTypos"].get_ancestor(Adw.PreferencesGroup)
        self.assertIsNot(rows["GuessDiacritics"].get_ancestor(Adw.PreferencesGroup), group)

    def test_learned_and_corrections_come_from_the_engine(self):
        typing, page = self.window.typing, self.window.learned
        typing.show_learned()
        page.show_learned()
        self.settle(lambda: page.learned_row.get_subtitle())
        self.assertEqual(page.learned_row.get_subtitle(), "Nothing learned yet.")
        self.assertEqual(
            typing.learned_row.get_subtitle(), "Nothing learned yet. Words it changes: 1."
        )
        self.assertFalse(typing.table_note.get_visible())
        self.assertEqual(page.corrections_list.get_subtitle(), "Words it changes: 1.")
        self.assertEqual(page.correction_rows[0].get_title(), "cvais")
        self.answers["DiacriticsStatus"] = ("missing", "")
        self.answers["LearnedCorrections"] = ("true", "")
        page.drop_correction("cvais")
        self.assertIn(("DropCorrection", "cvais"), self.asked)
        self.assertEqual(self.window.toast.get_title(), "cvais stays as typed from now on.")
        self.assertEqual(page.correction_rows, [])
        typing.show_learned()
        self.settle(lambda: typing.table_note.get_visible())
        self.assertTrue(typing.table_note.get_visible())
        self.assertEqual(
            typing.table_note.get_title(),
            "The guessing table is not installed, so Đoán dấu cannot add marks yet.",
        )

    def learned_asks(self):
        return [c for c, _a in self.asked if c in ("DiacriticsStatus", "LearnedCorrections")]

    def test_the_engine_is_asked_only_once_the_main_loop_runs(self):
        """An engine that does not answer must not hold the first page from showing."""
        typing = self.window.typing
        self.assertEqual(self.learned_asks(), [])
        self.window.present()
        self.assertEqual(self.learned_asks(), [])
        self.settle(lambda: typing.learned_row.get_subtitle())
        self.assertEqual(self.learned_asks(), ["DiacriticsStatus", "LearnedCorrections"])
        self.assertEqual(
            typing.learned_row.get_subtitle(),
            "Nothing learned yet. Words it changes: 1.",
        )

    def test_the_learned_page_reads_the_engine_when_it_shows(self):
        win, page = self.window, self.window.learned
        self.window.present()
        self.assertEqual(page.learned_row.get_subtitle(), "")
        win.show_page("learned")
        self.settle(lambda: page.correction_rows)
        self.assertEqual(page.learned_row.get_subtitle(), "Nothing learned yet.")
        self.assertEqual([row.get_title() for row in page.correction_rows], ["cvais"])

    def test_stop_changing_then_a_refresh_keeps_the_removal(self):
        win, page = self.window, self.window.learned
        win.show_page("learned")
        self.settle(lambda: page.correction_rows)
        win.show_page("convert")
        win.show_page("learned")
        self.answers["LearnedCorrections"] = ("true", "")
        page.drop_correction("cvais")
        self.settle(lambda: False, 0.3)
        self.assertEqual(page.correction_rows, [])
        self.assertEqual(
            page.corrections_list.get_subtitle(), "It changes no word you typed over yet."
        )

    def test_a_hidden_typing_page_asks_nothing(self):
        win = self.window
        self.settle(lambda: win.typing.learned_row.get_subtitle())
        asked = len(self.asked)
        win.show_page("convert")
        win.show_page("typing")
        win.show_page("convert")
        self.settle(lambda: False, 0.3)
        self.assertEqual(self.asked[asked:], [])

    def test_new_words_are_listed_found_and_forgotten(self):
        section = self.window.learned.learned_words
        self.answers["ForgetLearnedWord"] = ("forgotten", "")
        self.window.learned.show_learned()
        self.assertEqual(section.list.get_subtitle(), "New words learned: 2.")
        self.assertEqual([row.get_title() for row in section.word_rows], ["côg", "gemini"])
        section.search.set_text("CÔ")
        self.assertEqual([row.get_title() for row in section.word_rows], ["côg"])
        section.forget("côg")
        self.assertIn(("ForgetLearnedWord", "côg"), self.asked)
        self.assertIn("learned again", self.window.toast.get_title())

    def test_new_words_say_why_they_are_not_shown(self):
        section = self.window.learned.learned_words
        self.answers["LearnedNewWords"] = ("false", "")
        self.window.learned.show_learned()
        self.assertEqual(section.list.get_subtitle(), "Turn on learning to see the new words.")
        self.assertFalse(section.list.get_enable_expansion())

    def test_own_words_are_added_and_removed(self):
        section = self.window.learned.learned_words
        self.answers["ReloadMyWords"] = ("loaded", "")
        section.phrase.set_text("công ty  Ngó Sen")
        section.phrase.emit("entry-activated")
        self.assertEqual(my_words.read(my_words.path()), ["công ty Ngó Sen"])
        self.assertIn(("ReloadMyWords", ""), self.asked)
        self.assertEqual(section.phrase.get_text(), "")
        self.assertEqual([row.get_title() for row in section.phrase_rows], ["công ty Ngó Sen"])
        section.remove("công ty Ngó Sen")
        self.assertEqual(my_words.read(my_words.path()), [])
        self.assertEqual(section.phrase_rows, [])

    def test_a_file_of_learned_words_saved_here_adds_back(self):
        section = self.window.learned.learned_words
        saved = "timsen-personal 1\n1\t5\tzorvek\n"
        os.makedirs(os.path.dirname(learned.learned_path()))
        write_text(learned.learned_path(), saved)
        target = os.path.join(self.folder, "learned.json")
        section.export_to(target)
        self.assertIn("Saved what Đoán dấu learned", self.window.toast.get_title())
        self.assertEqual(learned.load(target)["dictionary"], saved)
        self.answers["ImportLearned"] = ("imported", "")
        section.import_from(target)
        self.assertEqual(self.window.toast.get_title(), "Added what the file holds.")
        self.assertIn(("ImportLearned", saved), self.asked)
        write_text(target, "{}")
        section.import_from(target)
        self.assertIn("not a file of learned words", self.window.toast.get_title())

    def test_forget_asks_first(self):
        page = self.window.learned
        dialog = page.confirm_forget()
        self.assertNotIn(("ForgetLearned", ""), self.asked)
        self.answers["ForgetLearned"] = ("true", "")
        dialog.emit("response", "forget")
        self.assertIn(("ForgetLearned", ""), self.asked)
        self.assertEqual(self.window.toast.get_title(), "Forgot everything Đoán dấu learned.")

    def write(self, name, text):
        write_text(os.path.join(self.folder, name), text)

    def read(self, name):
        return read_text(os.path.join(self.folder, name)) or ""

    def shown_per_app(self):
        """The per-app page on screen, with app names as the engine gives them."""
        page = self.window.per_app
        page.list.names = app_names.AppNames([])
        self.window.present()
        self.window.show_page("per-app")
        settle()
        page.look()
        return page

    def test_per_app_lists_what_each_app_has(self):
        self.write("ngosen-app-rules.conf", "firefox=5\n")
        self.write("ngosen-input-method-apps.conf", per_app.choices_text({"firefox": "VNI"}))
        self.write("ngosen-app-switch.conf", per_app.switches_text({"gedit": False}))
        self.write("ngosen-teencode-apps.conf", "zalo\n")
        page = self.window.per_app
        page.refresh()
        # The language is left out while the switch applies to all apps.
        self.assertEqual(sorted(page.app_rows), ["firefox", "zalo"])
        self.assertEqual(page.app_rows["firefox"].get_subtitle(), "Preedit · VNI")
        self.assertFalse(page.empty.get_visible())
        self.store.values["ToggleScope"] = "Each app"
        page.refresh()
        self.assertEqual(sorted(page.app_rows), ["firefox", "gedit", "zalo"])
        self.assertEqual(page.app_rows["gedit"].get_subtitle(), "Remembered: Tiếng Anh")
        page.app_rows["gedit"].forget.emit("clicked")
        self.assertEqual(per_app.switches(self.read("ngosen-app-switch.conf")), {})

    def test_the_menu_opens_the_row_of_the_app_in_use(self):
        self.window.per_app.list.names = app_names.AppNames([])
        self.window.present()
        self.window.show_page("per-app")
        page = self.window.per_app
        page.open_app("org.telegram.desktop.desktop")
        settle()
        row = page.app_rows["org.telegram"]
        self.assertTrue(row.get_expanded())
        self.assertTrue(self.window.get_focus().is_ancestor(row))
        self.assertFalse(os.path.exists(os.path.join(self.folder, "ngosen-app-rules.conf")))
        for name in ("", "python3", "a=b", "gnome-shell"):
            page.open_app(name)
        self.assertEqual(sorted(page.app_rows), ["org.telegram"])

    def test_the_page_is_ready_before_the_window_comes_to_the_front(self):
        page = self.shown_per_app()
        ready = []
        with mock.patch.object(
            window, "bring_to_front", side_effect=lambda _w: ready.append("kate" in page.app_rows)
        ):
            window.open_at(self.window, ["x", "--page", "per-app", "--app", "kate"])
        self.assertEqual(ready, [True])

    def test_opening_an_app_closes_the_other_rows(self):
        page = self.shown_per_app()
        page.open_app("firefox")
        page.open_app("kate")
        self.assertTrue(page.app_rows["kate"].get_expanded())
        self.assertFalse(page.app_rows["firefox"].get_expanded())

    def test_the_menu_opens_the_app_over_the_list_of_open_apps(self):
        page = self.shown_per_app()
        self.answers["OpenApps"] = ("true", "firefox")
        page.show_offer()
        # libadwaita 1.5 ignores close() while the dialog still slides in.
        wait_for(lambda: self.window.get_focus() is page.offered["firefox"])
        page.open_app("kate")
        wait_for(lambda: page._offer is None)
        self.assertIsNone(page._offer)
        self.assertTrue(page.app_rows["kate"].get_expanded())

    def test_building_the_per_app_page_saves_nothing(self):
        text = "firefox=3\n"
        self.write("ngosen-app-rules.conf", text)
        self.write("ngosen-charset-apps.conf", per_app.choices_text({"firefox": "From 2030"}))
        page = self.shown_per_app()
        page.app_rows["firefox"].set_expanded(True)
        settle()
        self.assertEqual(self.read("ngosen-app-rules.conf"), text)
        self.assertIn("From 2030", self.read("ngosen-charset-apps.conf"))
        self.assertFalse(os.path.exists(os.path.join(self.folder, "ngosen-vim-apps.conf")))

    def test_per_app_saves_each_control_and_undoes(self):
        self.write("ngosen-vim-apps.conf", "kitty\n")
        page = self.shown_per_app()
        row = page.app_rows["kitty"]
        row.mode.set_selected(2)
        self.assertEqual(self.read("ngosen-app-rules.conf").splitlines()[-1], "kitty=5")
        row.choices[per_app.METHOD].set_selected(2)
        row.choices[per_app.CHARSET].set_selected(2)
        self.assertEqual(
            per_app.choices(self.read("ngosen-input-method-apps.conf")), {"kitty": "VNI"}
        )
        self.assertEqual(
            per_app.choices(self.read("ngosen-charset-apps.conf")), {"kitty": "TCVN3 (ABC)"}
        )
        # LaTeX symbols exist only in Unicode.
        self.assertFalse(row.switches[per_app.LATEX].get_sensitive())
        self.assertIn("Saved for kitty", self.window.toast.get_title())
        self.window.toast.emit("button-clicked")
        settle()
        self.assertEqual(per_app.choices(self.read("ngosen-charset-apps.conf")), {})
        self.assertEqual(row.choices[per_app.CHARSET].get_selected(), 0)
        self.assertTrue(row.switches[per_app.LATEX].get_sensitive())
        row.switches[per_app.VIM].set_active(False)
        self.assertNotIn("kitty", self.read("ngosen-vim-apps.conf"))

    def test_removing_an_app_undoes_and_moves_focus_to_the_next(self):
        self.write("ngosen-app-rules.conf", "firefox=5\nkitty=2\n")
        self.write("ngosen-latex-apps.conf", "firefox\n")
        page = self.shown_per_app()
        row = page.app_rows["firefox"]
        row.set_expanded(True)
        settle()
        row.remove_button.grab_focus()
        row.remove_button.emit("clicked")
        settle()
        self.assertEqual(sorted(page.app_rows), ["kitty"])
        self.assertNotIn("firefox", self.read("ngosen-app-rules.conf"))
        self.assertNotIn("firefox", self.read("ngosen-latex-apps.conf"))
        focus = self.window.get_focus()
        self.assertTrue(focus.is_ancestor(page.app_rows["kitty"]))
        self.assertEqual(self.window.toast.get_title(), "firefox is like other apps now.")
        self.window.toast.emit("button-clicked")
        self.assertEqual(page.app_rows["firefox"].get_subtitle(), "Preedit · LaTeX symbols")

    def test_adding_an_app_opens_its_row_with_the_focus(self):
        self.write("ngosen-app-rules.conf", "firefox=5\n")
        self.answers["OpenApps"] = ("true", "org.gnome.TextEditor\nfirefox\npython3")
        page = self.shown_per_app()
        page.add_button.emit("clicked")
        # libadwaita 1.5 ignores close() while the dialog still slides in.
        wait_for(lambda: self.window.get_focus() is page.offered["org.gnome.TextEditor"])
        self.assertEqual(list(page.offered), ["org.gnome.TextEditor", "firefox"])
        self.assertIn("Already here", page.offered["firefox"].get_subtitle())
        # Back from an app opened since: it takes its place, and nothing fails unseen in GTK.
        self.answers["OpenApps"] = ("true", "kitty\nfirefox\norg.gnome.TextEditor")
        failed = []
        with mock.patch.object(sys, "excepthook", lambda *error: failed.append(error)):
            page.look()
        self.assertEqual(failed, [])
        rows = [page._offer_rows.get_row_at_index(i).get_title() for i in range(3)]
        self.assertEqual(rows, ["kitty", "firefox", "org.gnome.TextEditor"])
        page.offered["org.gnome.TextEditor"].emit("activated")
        row = page.app_rows["org.gnome.TextEditor"]
        # libadwaita gives the focus back only once the dialog has gone.
        wait_for(lambda: self.window.get_focus() and self.window.get_focus().is_ancestor(row))
        self.assertTrue(row.get_expanded())
        self.assertEqual(row.get_subtitle(), "Like other apps")
        self.assertTrue(self.window.get_focus().is_ancestor(row))
        # Nothing is saved until something is changed for it.
        self.assertEqual(self.read("ngosen-app-rules.conf"), "firefox=5\n")

    def test_an_older_engine_cannot_add_apps(self):
        self.write("ngosen-app-rules.conf", "firefox=5\n")
        self.answers["OpenApps"] = ("unknown", "")
        page = self.shown_per_app()
        self.assertFalse(page.add_button.get_sensitive())
        self.assertIn("older than this window", page.group.get_description())
        row = page.app_rows["firefox"]
        self.assertFalse(row.choices[per_app.METHOD].get_visible())
        self.assertTrue(row.mode.get_visible())

    def test_adding_says_when_the_engine_does_not_run(self):
        del self.answers["OpenApps"]
        self.window.ask.ran = False
        page = self.shown_per_app()
        self.assertTrue(page.add_button.get_sensitive())
        page.show_offer()
        self.assertIn("is not running", page._offer_group.get_description())
        self.assertFalse(page._offer_rows.get_visible())

    def test_a_change_that_cannot_be_saved_goes_back(self):
        self.write("ngosen-app-rules.conf", "firefox=5\n")
        page = self.shown_per_app()
        row = page.app_rows["firefox"]
        with mock.patch.object(per_app.store, "write_text", side_effect=OSError(28, "Disk full")):
            row.choices[per_app.METHOD].set_selected(1)
        settle()
        self.assertEqual(self.window.toast.get_title(), "Cannot save: Disk full")
        self.assertEqual(row.choices[per_app.METHOD].get_selected(), 0)

    def test_per_app_leaves_out_emoji_and_word_suggestions(self):
        self.write("ngosen-emoji-apps.conf", "zalo\n")
        self.write("ngosen-suggest-apps.conf", "kate\n")
        page = self.window.per_app
        page.refresh()
        self.assertEqual(page.app_rows, {})
        self.assertIn("No app has anything", page.empty.get_title())

    def test_per_app_shows_an_unreadable_file_and_no_apps(self):
        os.mkdir(os.path.join(self.folder, "ngosen-vim-apps.conf"))
        self.write("ngosen-teencode-apps.conf", "zalo\n")
        page = self.window.per_app
        page.refresh()
        self.assertEqual(page.app_rows, {})
        self.assertIn("Could not read", page.empty.get_title())
        self.assertFalse(page.add_button.get_sensitive())

    def test_per_app_empty_says_how_to_add(self):
        page = self.window.per_app
        self.assertIn("press ` in an app", page.empty.get_title())
        # The hint follows the menu key.
        self.store.values["ModeMenuKey"] = ""
        self.window.refresh()
        self.assertNotIn("press", page.empty.get_title())

    def test_per_app_shows_a_name_that_is_not_utf8(self):
        with open(os.path.join(self.folder, "ngosen-app-rules.conf"), "wb") as f:
            f.write(b"caf\xe9=2\n")
        page = self.window.per_app
        page.refresh()
        row = page.app_rows["caf\udce9"]
        self.assertEqual(row.get_title(), "caf\ufffd")
        row.remove_button.emit("clicked")
        self.assertNotIn("caf", self.read("ngosen-app-rules.conf"))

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
                self.window.quick.page,
            )

    def test_languages_are_named_in_their_own_language(self):
        model = self.window.rows.rows["UiLanguage"].get_model()
        self.assertEqual(
            [model.get_string(i) for i in range(model.get_n_items())], ["Tiếng Việt", "English"]
        )

    def test_hand_written_value_is_kept(self):
        row = self.window.rows.rows["TimeFormat"]
        self.assertEqual(row.get_model().get_string(row.get_selected()), "%H:%M:%S %Z")
        self.assertNotIn("TimeFormat", self.settings())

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

    def test_a_new_macro_takes_the_scope_picked(self):
        macros = self.window.macros
        macros.key_row.set_text("eng")
        macros.value_row.set_text("English")
        macros.scope_row.set_selected(2)
        macros._add()
        self.assertEqual(self.store.macro_scopes, {"eng": "English"})
        self.assertEqual(macros.scope_row.get_selected(), 0)
        self.assertEqual(macros.list.get_row_at_index(0).get_subtitle(), "English · Typing English")

    def test_typing_the_key_of_a_macro_shows_its_scope_and_update_changes_it(self):
        self.store.set_macros([("eng", "English"), ("kg", "khô gà")], {"eng": "English"})
        macros = self.window.macros
        macros.refresh()
        macros.key_row.set_text("eng")
        self.assertEqual(macros.scope_row.get_selected(), 2)
        macros.key_row.set_text("engl")
        self.assertEqual(macros.scope_row.get_selected(), 0)
        macros._edit("eng", "English")
        macros.value_row.set_text("english")
        macros._add()
        self.assertEqual(self.store.macro_scopes, {"eng": "English"})
        macros._edit("eng", "english")
        macros.scope_row.set_selected(0)
        macros._add()
        self.assertEqual(self.store.macro_scopes, {})

    def test_correcting_a_new_key_keeps_the_scope_picked(self):
        macros = self.window.macros
        macros.key_row.set_text("engg")
        macros.scope_row.set_selected(2)
        macros.key_row.set_text("eng")
        self.assertEqual(macros.scope_row.get_selected(), 2)

    def test_a_file_brings_the_scopes_of_the_macros_it_adds(self):
        self.store.set_macros([("hn", "Hà Nội")])
        path = os.path.join(self.folder, "ngosen-macros.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(";ngosen english who hn\nwho:WHO\nhn:Hanoi\n")
        self.window.import_macros(path)
        self.assertEqual(self.store.macro_scopes, {"who": "English"})
        out = os.path.join(self.folder, "out.txt")
        self.window.export_macros(out)
        with open(out, encoding="utf-8") as f:
            self.assertIn(";ngosen english who\n", f.read())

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

    def test_the_menu_is_on_the_page_header(self):
        header = self.window.back.get_ancestor(Adw.HeaderBar)
        menu = next(w for w in descendants(header) if isinstance(w, Gtk.MenuButton))
        self.assertEqual(menu.get_tooltip_text(), "Menu")
        side = descendants(self.window.split.get_sidebar())
        self.assertFalse([w for w in side if isinstance(w, Gtk.MenuButton)])

    def test_about_is_the_last_sidebar_entry(self):
        self.assertEqual(self.sidebar_titles()[-2:], ["Check my machine", "About"])
        self.assertIsNone(self.window.lookup_action("about"))
        about = self.window.about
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
        titles = self.sidebar_titles()
        sidebar = self.window.sidebar
        sidebar.select_row(sidebar.get_row_at_index(titles.index("Check my machine")))
        self.assertIs(self.window.stack.get_visible_child(), self.window.check.page)
        self.assertEqual(self.window.content.get_title(), "Check my machine")
        # Shown another way, the page still names itself and its row follows.
        self.window.stack.set_visible_child(self.window.quick.page)
        index = titles.index(self.window.quick.page.get_title())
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

    def test_the_fcitx5_edition_row_is_found_on_about(self):
        results = self.search("Switch to the fcitx5")
        found = [r.found[0] for r in results if hasattr(r, "found")]
        self.assertEqual(
            [row.get_ancestor(Adw.PreferencesPage) for row in found], [self.window.about]
        )

    def test_a_found_setting_opens_on_its_page_with_the_focus(self):
        free = self.window.rows.rows["DoubleHyphenToEmDash"]
        results = self.search("hyphen to em")
        self.assertEqual([r.found[0] for r in results if hasattr(r, "found")], [free])
        self.assertEqual(self.window.side_stack.get_visible_child_name(), "results")
        self.window.stack.set_visible_child(self.window.check.page)
        self.window.search_entry.emit("activate")
        self.assertIs(self.window.visible_page(), free.get_ancestor(Adw.PreferencesPage))
        self.settle(lambda: self.window.get_focus() is free)
        self.assertIs(self.window.get_focus(), free)
        self.assertEqual(self.window.side_stack.get_visible_child_name(), "pages")
        self.assertEqual(self.window.search_entry.get_text(), "")

    def test_search_ignores_tone_marks_and_case(self):
        self.assertEqual(window.search.fold("Chính TẢ Đúng"), "chinh ta dung")
        self.assertTrue(any(hasattr(r, "found") for r in self.search("HYPHEN TO EM")))

    def found_titles(self, text):
        return [
            r.get_child().get_first_child().get_label()
            for r in self.search(text)
            if r.get_activatable()
        ]

    def test_search_knows_the_words_people_use(self):
        rows = self.window.rows.rows
        for text, key in (
            ("vni", "InputMethod"),
            ("ctrl shift", "ToggleKey"),
            ("unicode", "OutputCharset"),
            ("tcvn3", "OutputCharset"),
            ("preedit", "DirectTyping"),
            ("spelling", "AutoNonVnRestore"),
            ("switch ctrl", "ToggleKey"),
            ("shift+alt", "ToggleKey"),
            ("ctrl+shift+f6", "ConvertKey"),
            ("mọi nơi", "W2U"),
        ):
            with self.subTest(text):
                found = [r.found[0] for r in self.search(text) if hasattr(r, "found")]
                self.assertIn(rows[key], found)
        # Nearly every choice can be off, so that says nothing about a setting.
        found = [r.found[0] for r in self.search("disabled") if hasattr(r, "found")]
        self.assertNotIn(rows["ToggleKey"], found)
        # A title that holds the words still comes first.
        self.assertEqual(self.found_titles("charset")[0], "Output Charset")

    def test_search_finds_the_menu_commands(self):
        ran = []
        for text, title, name in (
            ("back up", "Back Up…", "backup"),
            ("restore…", "Restore…", "restore-backup"),
            ("defaults", "Restore defaults…", "restore-defaults"),
        ):
            with self.subTest(text):
                self.assertIn(title, self.found_titles(text))
                results = [r for r in self.search(text) if getattr(r, "command", None) == name]
                with mock.patch.object(
                    self.window, "activate_action", side_effect=lambda *a: ran.append(a[0])
                ):
                    self.window.open_result(results[0])
                self.assertEqual(self.window.search_entry.get_text(), "")
        self.assertEqual(ran, ["win.backup", "win.restore-backup", "win.restore-defaults"])

    def test_a_stopped_engine_stands_out(self):
        typing = self.window.typing
        self.check_with()
        self.assertIsNone(typing.running_warning.get_parent())
        self.check_with(engine_known=False)
        self.assertIsNotNone(typing.running_warning.get_parent())
        self.assertEqual(typing.running_row.get_subtitle(), "See how to fix it.")
        self.check_with(engine_list_read=False)
        self.assertIsNone(typing.running_warning.get_parent())
        self.assertEqual(typing.running_row.get_subtitle(), "")

    def test_a_refused_entry_says_why_on_the_page(self):
        win = self.window
        for entry, note, bad, good in (
            (win.macros.key_row, win.macros.key_note, "a b", "ab"),
            (win.dictionary.word_row, win.dictionary.word_note, "hai từ", "từ"),
            (win.keymap.key_row, win.keymap.key_note, "ab", "a"),
        ):
            with self.subTest(bad):
                self.assertFalse(note.get_visible())
                entry.set_text(bad)
                self.assertTrue(note.get_visible())
                self.assertEqual(note.get_title(), entry.get_tooltip_text())
                entry.set_text(good)
                self.assertFalse(note.get_visible())

    def test_a_word_already_listed_says_so(self):
        dictionary = self.window.dictionary
        dictionary.word_row.set_text(self.store.words[0])
        self.assertFalse(dictionary.add_button.get_sensitive())
        self.assertTrue(dictionary.word_note.get_visible())
        self.assertEqual(
            dictionary.word_note.get_title(), "This word is already in the dictionary."
        )
        self.assertFalse(dictionary.word_row.has_css_class("error"))

    def test_an_empty_list_says_so(self):
        win = self.window
        for name, page, empty in (
            ("quick", win.macros, "No macros yet."),
            ("keymap", win.keymap, "No keys yet."),
        ):
            with self.subTest(name):
                win.show_page(name)
                self.settle(lambda page=page: page.list.get_mapped())
                self.assertEqual(
                    [x.get_label() for x in labels(page.list) if x.get_mapped()], [empty]
                )
        self.store.set_macros([("kg", "khô gà")])
        win.macros.refresh()
        win.show_page("quick")
        win.macros.search.set_text("zzz")
        win.macros.search.emit("search-changed")
        self.settle(lambda: win.macros.list.get_mapped())
        self.assertEqual(
            [x.get_label() for x in labels(win.macros.list) if x.get_mapped()], ["No macros found."]
        )

    def test_the_fix_leads_the_check_page(self):
        check = self.window.check

        def leading():
            return [
                b.get_label()
                for b in descendants(check.page)
                if isinstance(b, window.Gtk.Button)
                and b.has_css_class("suggested-action")
                and b.get_visible()
                and b.get_label()
            ]

        self.check_with()
        self.assertEqual(leading(), [])
        self.check_with(ibus_running=False)
        self.assertEqual(leading(), [r.button.get_label() for r in check.rows if r.button])
        self.assertEqual(len(leading()), 1)

    def test_the_check_page_fits_a_narrow_window(self):
        # The widest page sets how narrow every page can get.
        page = self.window.check.page
        self.assertLessEqual(page.measure(window.Gtk.Orientation.HORIZONTAL, -1)[0], 360)

    def lock_window(self, value):
        engine = FakeEngine(self.folder)
        saved = engine.settings()
        saved["LockWordModifier"] = value
        engine.settings = lambda: saved
        names = {"InputMethod": ["Telex"], "OutputCharset": ["Unicode"]}
        return window.Window(None, Store(engine, self.folder), names, "1.0.0", FakeSources())

    def test_menu_choices_and_rare_switches_are_not_rows(self):
        for key in (
            *(f"Shortcut{m}" for m in ("Sen", "Preedit", "Off", "Teencode", "Vim", "Latex")),
            *(f"ShowMode{m}" for m in ("Sen", "Preedit", "Off")),
            *(
                f"ShowMenu{m}"
                for m in (
                    "InputMethod",
                    "Charset",
                    "Macro",
                    "CapitalizeMacro",
                    "AutoCapitalize",
                    "AutoRestore",
                    "Dictionary",
                )
            ),
            "ModeOrder",
            "CycleModeKey",
            "BackspaceRemovesTone",
            *options.HIDDEN_SETTINGS,
        ):
            self.assertNotIn(key, self.window.rows.rows, key)

    def test_the_mode_group_shows_the_menu_key_and_the_switches(self):
        rows, page = self.window.rows.rows, self.window.advanced.page
        for key in ("ModeMenuKey", "ShowModeTeencode", "ShowModeVim", "ShowModeLatex"):
            self.assertIs(rows[key].get_ancestor(Adw.PreferencesPage), page, key)
        rows["ShowModeVim"].set_active(True)
        self.assertEqual(self.settings()["ShowModeVim"], "True")

    def test_the_lock_word_key_is_a_check_box_for_ctrl(self):
        row = self.window.rows.rows["LockWordModifier"]
        self.assertIsInstance(row, Adw.SwitchRow)
        self.assertTrue(row.get_active())
        self.assertEqual(row.get_title(), "Tap Ctrl to keep the word as typed")
        row.set_active(False)
        self.assertEqual(self.settings()["LockWordModifier"], "Disabled")
        row.set_active(True)
        self.assertEqual(self.settings()["LockWordModifier"], "Ctrl")

    def test_shift_or_alt_set_before_is_kept(self):
        win = self.lock_window("Alt")
        row = win.rows.rows["LockWordModifier"]
        self.assertTrue(row.get_active())
        self.assertEqual(row.get_title(), "Tap Alt to keep the word as typed")
        self.assertNotIn("LockWordModifier", self.settings())
        self.assertFalse(self.lock_window("Disabled").rows.rows["LockWordModifier"].get_active())

    def test_spell_check_is_not_a_setting(self):
        self.assertIn("AutoNonVnRestore", self.window.rows.rows)
        self.assertNotIn("SpellCheck", self.window.rows.rows)
        self.assertNotIn("ShowMenuSpellCheck", self.window.rows.rows)

    def test_enter_right_after_typing_opens_what_was_typed(self):
        self.search("macro")
        self.window.search_entry.set_text("hyphen to em")
        self.window.search_entry.emit("activate")
        row = self.window.rows.rows["DoubleHyphenToEmDash"]
        self.settle(lambda: self.window.get_focus() is row)
        self.assertIs(self.window.get_focus(), row)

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

    def test_tab_passes_the_sidebar_in_one_step(self):
        sidebar = self.window.sidebar
        row = sidebar.get_row_at_index(2)
        sidebar.select_row(row)
        self.window.present()
        for direction in (
            window.Gtk.DirectionType.TAB_FORWARD,
            window.Gtk.DirectionType.TAB_BACKWARD,
        ):
            with self.subTest(direction=direction.value_nick):
                self.assertTrue(row.grab_focus())
                self.window.child_focus(direction)
                self.assertIsNone(sidebar.get_focus_child())
                self.assertIs(sidebar.get_selected_row(), row)

    def test_the_arrow_keys_keep_the_sidebar_of_a_narrow_window(self):
        sidebar = self.window.sidebar
        self.window.split.set_collapsed(True)
        self.window.split.set_show_content(False)
        row = sidebar.get_row_at_index(1)
        sidebar.select_row(row)
        self.assertIs(self.window.stack.get_visible_child(), self.window.side_pages[1])
        self.assertFalse(self.window.split.get_show_content())
        sidebar.emit("row-activated", row)
        self.assertTrue(self.window.split.get_show_content())

    def test_every_whats_new_button_leads_somewhere(self):
        win = self.window
        # Where each page a button names is now; a new target has to be added here.
        places = {
            "convert": win.convert.page,
            "macros": win.quick.page,
            "per-app": win.per_app.page,
            "check": win.check.page,
            "learned": win.learned.page,
        }
        targets = [f["target"] for f in window.whats_new.FEATURES + window.whats_new.TIPS]
        for kind, name in filter(None, targets):
            if kind == "setting":
                # A grey row takes no focus.
                if name in options.DEPENDS:
                    win.rows.rows[options.DEPENDS[name]].set_active(True)
                win.show_page("typing")
                self.assertTrue(win.open_setting(name), name)
                row = win.rows.rows[name]
                self.assertIs(win.visible_page(), row.get_ancestor(Adw.PreferencesPage), name)
                fold = row.get_ancestor(Adw.ExpanderRow)
                self.assertTrue(fold is None or fold.get_expanded(), name)
                # An entry row hands focus to the text inside it.
                self.settle(
                    lambda: (
                        win.get_focus() is not None
                        and (win.get_focus() is row or win.get_focus().is_ancestor(row))
                    )
                )
                focus = win.get_focus()
                self.assertTrue(focus is row or focus.is_ancestor(row), name)
            else:
                self.assertIn(name, places)
                win.show_page(name)
                self.assertIs(win.visible_page(), places[name], name)

    def test_a_new_macro_is_typed_right_above_the_list(self):
        macros = self.window.macros
        groups = [w for w in descendants(macros.page) if isinstance(w, Adw.PreferencesGroup)]
        editor = macros.key_row.get_ancestor(Adw.PreferencesGroup)
        self.assertIs(
            groups[groups.index(editor) + 1], macros.list.get_ancestor(Adw.PreferencesGroup)
        )

    def test_the_tips_come_before_earlier_versions(self):
        news = self.window.whats_new
        newest = window.whats_new.FEATURES[0]["version"]
        self.assertEqual(
            self.group_titles(news.page),
            [window.whats_new._("New in {}").format(newest), "Tips", ""],
        )
        self.assertFalse(news.earlier.get_expanded())
        shown = {w.get_title(): w for w in descendants(news.page) if isinstance(w, Adw.ActionRow)}
        for feature in window.whats_new.FEATURES:
            row = shown[feature["title"]]
            self.assertEqual(
                row.is_ancestor(news.earlier), feature["version"] != newest, feature["title"]
            )
        # Folded away, but each version still has its heading there.
        for version in {f["version"] for f in window.whats_new.FEATURES} - {newest}:
            self.assertTrue(shown[f"New in {version}"].is_ancestor(news.earlier))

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
        self.assertEqual(window.requested("--page", ["x", "--page", "whats-new"]), "whats-new")
        self.assertIsNone(window.requested("--page", ["x", "--page"]))
        self.assertIsNone(window.requested("--page", ["x"]))
        self.window.show_page("whats-new")
        self.assertIs(self.window.stack.get_visible_child(), self.window.whats_new.page)
        self.window.show_page("no-such-page")
        self.assertIs(self.window.stack.get_visible_child(), self.window.whats_new.page)

    def test_a_window_left_behind_is_shown_anew(self):
        shown = []
        self.window.connect("map", lambda _w: shown.append("map"))
        self.window.connect("unmap", lambda _w: shown.append("unmap"))
        window.bring_to_front(self.window)
        self.assertEqual(shown, ["map"])
        with mock.patch.object(self.window, "is_active", return_value=True):
            window.bring_to_front(self.window)
        self.assertEqual(shown, ["map"])
        with (
            mock.patch.object(self.window, "is_active", return_value=False),
            mock.patch.object(
                self.window, "unminimize", side_effect=lambda: shown.append("unminimize")
            ),
        ):
            window.bring_to_front(self.window)
        self.assertEqual(shown, ["map", "unmap", "unminimize", "map"])

    def test_search_opens_the_per_app_page_by_its_name(self):
        results = [r for r in self.search("per app") if hasattr(r, "page")]
        self.assertEqual(len(results), 1)
        self.window.open_result(results[0])
        self.assertIs(self.window.visible_page(), self.window.per_app.page)
        self.assertFalse([r for r in self.search("convert") if hasattr(r, "page")])

    def test_the_check_count_stays_in_a_narrow_sidebar(self):
        box = self.window.check_badge.get_parent()
        name = box.get_first_child().get_next_sibling()
        self.assertEqual(name.get_ellipsize(), Pango.EllipsizeMode.END)

    def test_the_chosen_mode_takes_the_enamel(self):
        for minor in (5, 9):
            css = window.brand.css(False, minor)
            self.assertIn(".mode-button:checked { background: #1c6b5f;", css)
            self.assertNotIn("@accent_bg_color", css)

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


@unittest.skipUnless(
    CAN_RUN and os.environ.get("NGOSEN_IBUS_ENGINE"), "needs the built engine and a display"
)
class EngineWindowTest(unittest.TestCase):
    """The window with the real engine behind it."""

    def setUp(self):
        Adw.init()
        self.home = tempfile.mkdtemp()
        for name in ("CONFIG", "DATA", "STATE"):
            os.environ[f"XDG_{name}_HOME"] = os.path.join(self.home, name.lower())
        engine = window.Engine(os.environ["NGOSEN_IBUS_ENGINE"])
        store, names, error = window.load(engine)
        self.assertIsNone(error)
        self.engine = engine
        self.window = window.Window(None, store, names, "1.0.0", FakeSources(), engine=engine)

    def test_every_written_setting_is_shown_once_or_listed_as_hidden(self):
        # Counted on the pages, as a second row built for a key replaces the first in rows.
        shown = {}
        for widget in descendants(self.window.stack):
            key = getattr(widget, "setting_key", None)
            if key is not None:
                shown.setdefault(key, []).append(widget)
        for key in self.engine.default_settings():
            with self.subTest(key=key):
                count = len(shown.get(key, []))
                self.assertEqual(count, 0 if key in options.HIDDEN_SETTINGS else 1)
        self.assertEqual(sorted(set(shown) - set(self.engine.default_settings())), [])

    def test_short_typing_is_backed_up_and_reset_like_any_setting(self):
        rows, paths = self.window.rows.rows, window.backup.Paths(self.window.store)
        self.assertEqual(self.engine.default_settings()["ShortFinals"], "False")
        rows["ShortFinals"].set_active(True)
        self.assertEqual(self.engine.settings()["ShortFinals"], "True")
        target = os.path.join(self.home, "backup.json")
        window.backup.export(self.engine, paths, target)
        self.window.restore_defaults()
        self.assertEqual(self.engine.settings()["ShortFinals"], "False")
        self.assertFalse(rows["ShortFinals"].get_active())
        changes, _notes = window.backup.plan(window.backup.load(target), paths, self.engine)
        window.backup.replace(changes)
        self.assertEqual(self.engine.settings()["ShortFinals"], "True")


if __name__ == "__main__":
    unittest.main()
