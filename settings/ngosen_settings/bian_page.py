# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The page of the BiAn typing method, as in the fcitx5 edition. The window lists it only while
something types BiAn."""

from gi.repository import Adw, Gtk

from . import options, page_status
from .i18n import _
from .pages import open_url, preferences_group, show_status, status_row

ICON = "ibus-ngosen-bian-symbolic"


class NoteGroup:
    """A group holding one line, hidden with it: an empty group still draws a frame."""

    def __init__(self):
        self.group = preferences_group()
        self.row = status_row()
        self.group.add(self.row)
        self.show("")

    def show(self, text):
        show_status(self.row, text)
        self.group.set_visible(bool(text))


class BianPage:
    def __init__(self, store, rows):
        self.store = store
        self.page = Adw.PreferencesPage(title=_("BiAn typing"), icon_name=ICON)
        self.links = []
        for title, keys in options.BIAN_GROUPS:
            group = preferences_group(title)
            for key in keys:
                group.add(rows.build(key))
            for link in options.BIAN_LINKS.get(title, []):
                group.add(self._link_row(*link))
            self.page.add(group)
        self.note = NoteGroup()
        self.page.add(self.note.group)

    def _link_row(self, label, hint, place):
        row = Adw.ActionRow(
            title=_(label).rstrip("…"),
            subtitle=_(hint) if hint else "",
            use_markup=False,
            activatable=True,
        )
        row.add_suffix(Gtk.Image(icon_name="adw-external-link-symbolic"))
        row.connect("activated", lambda r: open_url(r, self.url(place)))
        self.links.append(row)
        return row

    def url(self, place):
        return options.bian_url(place, self.store.values.get("BiAnLevel"))

    def refresh(self):
        self.note.show(page_status.bian_notes(self.store.values.get))


def typing_row(open_page):
    """Leads to the page from the Typing page while BiAn is the input method."""
    row = Adw.ActionRow(title=_("Open the BiAn page"), use_markup=False, activatable=True)
    row.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
    row.connect("activated", lambda _r: open_page())
    # Search finds the page's own settings.
    row.searchable = False
    row.set_visible(False)
    return row
