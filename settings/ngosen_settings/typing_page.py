# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The Typing page, as in the fcitx5 edition: whether Ngó Sen runs, the settings everyone needs,
fixing typos, and what Đoán dấu learned."""

import threading

from gi.repository import Adw, GLib, Gtk

from . import learned, options
from .i18n import _
from .pages import preferences_group, show_status, status_row


def in_background(work, then):
    """Runs work() off the main loop and hands its result to then() on it."""

    def run():
        result = work()

        def done():
            then(result)
            return GLib.SOURCE_REMOVE

        GLib.idle_add(done)

    threading.Thread(target=run, daemon=True).start()


class TypingPage:
    """show_message(text) shows a toast; on_tip() runs when the tip is clicked and open_check()
    when the running line is."""

    def __init__(self, rows, ask, show_message, tip=None, on_tip=None, open_check=None):
        self.show_message = show_message
        self.learned = learned.Learned(ask)
        self.corrections = learned.Corrections(ask)
        self.correction_entries = None
        self.correction_rows = []
        self.asking = False
        self.ask_again = False
        self.page = Adw.PreferencesPage(title=_("Typing"), icon_name="input-keyboard-symbolic")
        self._add_header(tip, on_tip, open_check)
        for title, names in options.TYPING_GROUPS:
            group = preferences_group(title)
            for key in names:
                group.add(rows.build(key))
            if title is None:
                try_it = Adw.EntryRow(title=_("Try it"))
                try_it.add_css_class("typed")
                group.add(try_it)
            if title == options.LEARNING_GROUP:
                self._add_learned(group)
            self.page.add(group)
        # What the engine holds changes as the user types, so it is read each time the page shows.
        self.page.connect("map", lambda _page: self.show_learned())

    def _add_header(self, tip, on_tip, open_check):
        group = preferences_group()
        # Lines about the setup, not settings to find.
        group.searchable = False
        self.running_row = Adw.ActionRow(use_markup=False, activatable=True)
        self.running_row.set_subtitle(_("Typing goes wrong in an app?"))
        self.running_row.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
        if open_check is not None:
            self.running_row.connect("activated", lambda _r: open_check())
        group.add(self.running_row)
        self.table_note = status_row()
        group.add(self.table_note)
        self.tip_row = None
        if tip is not None:
            self.tip_row = Adw.ActionRow(
                title=_("Tip: {}").format(_(tip["text"])), use_markup=False, activatable=True
            )
            self.tip_row.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
            if on_tip is not None:
                self.tip_row.connect("activated", lambda _r: on_tip())
            group.add(self.tip_row)
        self.page.add(group)

    def show_running(self, line):
        self.running_row.set_title(line)

    def _add_learned(self, group):
        # Not greyed with learning off: what was learned can still be seen and forgotten.
        self.learned_row = Adw.ActionRow(title=_("Learned"), use_markup=False)
        self.view_button = Gtk.Button(label=_("View"), valign=Gtk.Align.CENTER)
        self.view_button.connect("clicked", lambda _b: self.toggle_view())
        forget = Gtk.Button(label=_("Forget all…"), valign=Gtk.Align.CENTER)
        forget.add_css_class("destructive-action")
        forget.connect("clicked", lambda _b: self.confirm_forget())
        self.learned_row.add_suffix(self.view_button)
        self.learned_row.add_suffix(forget)
        group.add(self.learned_row)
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
        group.add(self.learned_view)
        self.corrections_list = Adw.ExpanderRow(title=_("Words it changes"), use_markup=False)
        self.corrections_list.searchable = False
        group.add(self.corrections_list)
        how = Adw.ExpanderRow(title=_("How it learns and where it is kept"), use_markup=False)
        for text in learned.how_it_learns():
            label = Gtk.Label(
                label=text, wrap=True, xalign=0, selectable=True, margin_top=8, margin_bottom=8
            )
            label.set_margin_start(12)
            label.set_margin_end(12)
            how.add_row(label)
        group.add(how)

    def show_learned(self):
        """Asks the engine away from the main loop: this is the first page, and an engine that
        does not answer would hold the window for seconds."""
        if self.asking:
            self.ask_again = True
            return
        self.asking = True
        in_background(lambda: (self.learned.status(), self.corrections.entries()), self._answered)

    def _answered(self, answers):
        self.asking = False
        if self.ask_again:
            self.ask_again = False
            self.show_learned()
            return
        status, corrections = answers
        self.learned_row.set_subtitle(status.line)
        show_status(
            self.table_note,
            _("The guessing table is not installed, so Đoán dấu cannot add marks yet.")
            if status.table_missing
            else "",
        )
        self._show_corrections(*corrections)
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
                "Đoán dấu will guess from its table alone, as on a new machine."
                " This cannot be undone."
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
