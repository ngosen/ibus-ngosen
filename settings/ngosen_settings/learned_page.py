# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The page opened from Typing: what Đoán dấu learned, the words it changes and the user's own."""

from gi.repository import Adw, GLib, Gtk

from . import learned
from .i18n import _
from .learned_words import LearnedWords
from .pages import preferences_group


class AskedWhenShown:
    """A page that reads what the engine holds each time it shows, through show_learned()."""

    def _ask_soon(self):
        # Not while the window is being shown: this is the first page, and an engine that does
        # not answer would keep it from drawing. The Asker's cooldown makes that one wait.
        if self.pending is None:
            self.pending = GLib.idle_add(self._ask_now)

    def _ask_now(self):
        self.pending = None
        if self._on_screen():
            self.show_learned()
        return GLib.SOURCE_REMOVE

    def _on_screen(self):
        # Left or closed before the main loop came back to it; a page being switched away
        # from stays mapped while the switch animates.
        stack = self.page.get_ancestor(Adw.ViewStack)
        shown = stack is None or stack.get_visible_child() is self.page
        return shown and self.page.get_mapped()


class LearnedPage(AskedWhenShown):
    """show_message(text) shows a toast; file_actions holds the functions that ask for a file of
    learned words to save or add."""

    def __init__(self, ask, show_message, file_actions):
        self.show_message = show_message
        self.learned = learned.Learned(ask)
        self.corrections = learned.Corrections(ask)
        self.correction_entries = None
        self.correction_rows = []
        self.pending = None
        self.page = Adw.PreferencesPage(title=_("Learned words"))
        first, mine, file = (preferences_group() for _i in range(3))
        self.learned_row = Adw.ActionRow(title=_("Learned"), use_markup=False)
        self.view_button = Gtk.Button(label=_("View"), valign=Gtk.Align.CENTER)
        self.view_button.connect("clicked", lambda _b: self.toggle_view())
        forget = Gtk.Button(label=_("Forget all…"), valign=Gtk.Align.CENTER)
        forget.add_css_class("destructive-action")
        forget.connect("clicked", lambda _b: self.confirm_forget())
        self.learned_row.add_suffix(self.view_button)
        self.learned_row.add_suffix(forget)
        first.add(self.learned_row)
        self.learned_text = Gtk.TextView(
            editable=False,
            cursor_visible=False,
            monospace=True,
            top_margin=8,
            bottom_margin=8,
            left_margin=8,
            right_margin=8,
        )
        self.learned_text.update_property(
            [Gtk.AccessibleProperty.LABEL], [_("What Đoán dấu learned")]
        )
        self.learned_view = Gtk.ScrolledWindow(
            child=self.learned_text,
            min_content_height=160,
            max_content_height=320,
            propagate_natural_height=True,
            css_classes=["card"],
            margin_top=12,
            visible=False,
        )
        # The user's own words are not settings to find.
        self.learned_view.searchable = False
        first.add(self.learned_view)
        self.corrections_list = Adw.ExpanderRow(title=_("Words it changes"), use_markup=False)
        self.corrections_list.searchable = False
        first.add(self.corrections_list)
        self.learned_words = LearnedWords(ask, (first, mine, file), show_message, *file_actions)
        how = Adw.ExpanderRow(title=_("How it learns and where it is kept"), use_markup=False)
        for text in learned.how_it_learns():
            label = Gtk.Label(
                label=text, wrap=True, xalign=0, selectable=True, margin_top=8, margin_bottom=8
            )
            label.set_margin_start(12)
            label.set_margin_end(12)
            how.add_row(label)
        file.add(how)
        for group in (first, mine, file):
            self.page.add(group)
        # What the engine holds changes as the user types, so it is read each time the page shows.
        self.page.connect("map", lambda _page: self._ask_soon())

    def refresh(self):
        """Reads what the engine holds again if the page is on screen."""
        self._ask_soon()

    def show_learned(self):
        self.learned_row.set_subtitle(self.learned.status().line)
        self._show_corrections(*self.corrections.entries())
        self.learned_words.refresh()
        if self.learned_view.get_visible():
            self._fill_view()

    def _show_corrections(self, entries, why):
        self.corrections_list.set_subtitle(why or learned.corrections_line(entries))
        self.corrections_list.set_enable_expansion(bool(entries))
        if entries == self.correction_entries:
            return
        self.correction_entries = entries
        for row in self.correction_rows:
            self.corrections_list.remove(row)
        self.correction_rows = [self._correction_row(entry) for entry in entries or []]
        for row in self.correction_rows:
            self.corrections_list.add_row(row)

    def _correction_row(self, entry):
        row = Adw.ActionRow(title=entry.typed, subtitle=entry.meant, use_markup=False)
        button = Gtk.Button(label=_("Stop changing"), valign=Gtk.Align.CENTER)
        button.update_property(
            [Gtk.AccessibleProperty.LABEL], [_("Stop changing {}").format(entry.typed)]
        )
        button.connect("clicked", lambda _b: self.drop_correction(entry.typed))
        row.add_suffix(button)
        return row

    def drop_correction(self, typed):
        _done, line = self.corrections.drop(typed)
        self.show_message(line)
        self._show_corrections(*self.corrections.entries())

    def _fill_view(self):
        text, failed = self.learned.view()
        if failed:
            self._hide_view()
            self.show_message(failed)
            return
        self.learned_text.get_buffer().set_text(text)
        self.learned_view.set_visible(True)
        self.view_button.set_label(_("Hide"))

    def _hide_view(self):
        self.learned_view.set_visible(False)
        self.learned_text.get_buffer().set_text("")
        self.view_button.set_label(_("View"))

    def toggle_view(self):
        if self.learned_view.get_visible():
            self._hide_view()
        else:
            self._fill_view()

    def confirm_forget(self):
        dialog = Adw.AlertDialog(
            heading=_("Forget what Đoán dấu learned?"),
            body=_(
                "Đoán dấu will guess from its table alone, as on a new machine, and keep only"
                " your own words. This cannot be undone."
            ),
        )
        dialog.add_response("cancel", _("Cancel"))
        dialog.add_response("forget", _("Forget all"))
        dialog.set_response_appearance("forget", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")
        dialog.connect("response", lambda _d, response: response == "forget" and self.forget())
        dialog.present(self.page.get_root())
        return dialog

    def forget(self):
        _forgot, line = self.learned.forget()
        self.show_message(line)
        self.show_learned()
