# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The Typing page, as in the fcitx5 edition: whether Ngó Sen runs, the settings everyone needs,
fixing typos, learning and a field to test them in."""

from gi.repository import Adw, Gtk

from . import bian_page, learned, options
from .i18n import N_, _
from .learned_page import AskedWhenShown
from .pages import preferences_group, show_status, status_row


class TypingPage(AskedWhenShown):
    """on_tip() runs when the tip is clicked, open_check() when the running line is,
    open_learned() when the row of learned words is, and open_bian() when the row under the input
    method is."""

    def __init__(
        self,
        rows,
        ask,
        tip=None,
        on_tip=None,
        open_check=None,
        open_learned=None,
        open_bian=None,
    ):
        self.open_learned = open_learned
        self.learned = learned.Learned(ask)
        self.corrections = learned.Corrections(ask)
        self.pending = None
        self.page = Adw.PreferencesPage(title=_("Typing"), icon_name="input-keyboard-symbolic")
        self._add_header(tip, on_tip, open_check)
        self.bian_note = bian_page.NoteGroup()
        self.page.add(self.bian_note.group)
        self.bian_row = bian_page.typing_row(lambda: open_bian and open_bian())
        for title, names in options.TYPING_GROUPS:
            group = preferences_group(title)
            for key in names:
                group.add(rows.build(key))
                if key == "InputMethod":
                    group.add(self.bian_row)
            if title == options.LEARNING_GROUP:
                self._add_learned(group)
            self.page.add(group)
        # Last, below the settings it tests.
        group = preferences_group(N_("Try it"))
        try_it = Adw.EntryRow(title=_("Type here to test"))
        try_it.add_css_class("typed")
        group.add(try_it)
        self.page.add(group)
        # What the engine holds changes as the user types, so it is read each time the page shows.
        self.page.connect("map", lambda _page: self._ask_soon())

    def _add_header(self, tip, on_tip, open_check):
        group = preferences_group()
        # Lines about the setup, not settings to find.
        group.searchable = False
        self.running_row = Adw.ActionRow(use_markup=False, activatable=True)
        self.running_warning = Gtk.Image(
            icon_name="dialog-warning-symbolic", css_classes=["warning"]
        )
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

    def show_running(self, line, stopped=False):
        # With nothing known, the way to the Check page is the whole row.
        hint = _("See how to fix it.") if stopped else _("Typing goes wrong in an app?")
        # Taken out rather than hidden: a hidden one still pushes the title in.
        shown = self.running_warning.get_parent() is not None
        if stopped and not shown:
            self.running_row.add_prefix(self.running_warning)
        elif shown and not stopped:
            self.running_row.remove(self.running_warning)
        self.running_row.set_title(line or hint)
        self.running_row.set_subtitle(hint if line else "")

    def _add_learned(self, group):
        # Not greyed with learning off: what was learned can still be seen and forgotten.
        self.learned_row = Adw.ActionRow(
            title=_("Learned words"), use_markup=False, activatable=True
        )
        self.learned_row.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
        if self.open_learned is not None:
            self.learned_row.connect("activated", lambda _r: self.open_learned())
        group.add(self.learned_row)

    def show_learned(self):
        status = self.learned.status()
        entries, why = self.corrections.entries()
        self.learned_row.set_subtitle(f"{status.line} {why or learned.corrections_line(entries)}")
        show_status(
            self.table_note,
            _("The guessing table is not installed, so Đoán dấu cannot add marks yet.")
            if status.table_missing
            else "",
        )
