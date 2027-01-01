# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The Quick typing page, as in the fcitx5 edition: the macros, then the settings that save keys."""

from gi.repository import Adw, Gtk

from . import bian_page, key_savings, learned, options
from .i18n import _
from .pages import preferences_group


class QuickPage:
    """add_macros(page) puts the macros on the page and returns what holds them."""

    def __init__(self, store, rows, add_macros):
        self.store = store
        self.rows = rows
        self.page = Adw.PreferencesPage(
            title=_("Quick typing"), icon_name="media-seek-forward-symbolic"
        )
        self.savings_row = Adw.ActionRow(use_markup=False)
        self.savings_group = preferences_group()
        # A line about the settings, not one to find.
        self.savings_group.searchable = False
        self.savings_group.add(self.savings_row)
        self.page.add(self.savings_group)
        self.bian_note = bian_page.NoteGroup()
        self.page.add(self.bian_note.group)
        self.macros = add_macros(self.page)
        self.short_typing = None
        for title, keys in options.QUICK_GROUPS:
            group = preferences_group(title)
            for key in keys:
                group.add(rows.build(key))
            if title == options.SHORT_TYPING_GROUP:
                self.short_typing = group
            self.page.add(group)

    def show_savings(self):
        value_of = self.store.values.get
        line = key_savings.savings_line(value_of)
        self.savings_row.set_title(line)
        # A group whose only row is hidden still draws an empty frame.
        self.savings_group.set_visible(bool(line))
        self.savings_row.set_visible(bool(line))
        self.short_typing.set_description(key_savings.short_typing_line(value_of))
        for key in key_savings.KEYS:
            self.rows.rows[key].set_subtitle(key_savings.hint(key, value_of))


# Never equal to what the engine lists, so the next show() draws the rows again.
STALE = object()


class ChatShorthandGroup:
    """The chat abbreviations on the Quick typing page, those the user took back first."""

    def __init__(self, rows, ask, show_message):
        self.show_message = show_message
        self.shorthand = learned.ChatShorthand(ask)
        self.entries = None
        self.entry_rows = []
        self.group = preferences_group(_("Chat abbreviations"))
        for key in options.CHAT_SHORTHAND_SWITCHES:
            self.group.add(rows.build(key))
        self.list = Adw.ExpanderRow(title=_("The list"), use_markup=False)
        # The list comes from the engine, not from settings to find.
        self.list.searchable = False
        self.group.add(self.list)

    def show(self):
        entries, why = self.shorthand.entries()
        self.list.set_subtitle(why or learned.kept_line(entries))
        self.list.set_enable_expansion(bool(entries))
        if entries == self.entries:
            return
        self.entries = entries
        for row in self.entry_rows:
            self.list.remove(row)
        self.entry_rows = [self._row(entry) for entry in entries or []]
        for row in self.entry_rows:
            self.list.add_row(row)

    def _row(self, entry):
        # The switch says whether it expands, as the fcitx5 edition's Expand column does.
        row = Adw.SwitchRow(title=entry.key, subtitle=entry.text, use_markup=False)
        row.set_active(not entry.kept)
        row.update_property([Gtk.AccessibleProperty.LABEL], [_("Expand {}").format(entry.key)])
        row.connect("notify::active", lambda r, _p: self.set_expands(entry.key, r.get_active()))
        return row

    def set_expands(self, key, expands):
        _done, line = self.shorthand.set_expands(key, expands)
        self.show_message(line)
        # Drawn again from what the engine holds, which also turns back a switch it refused, or
        # takes the rows away when it no longer answers.
        self.entries = STALE
        self.show()
