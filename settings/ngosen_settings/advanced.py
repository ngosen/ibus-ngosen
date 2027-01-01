# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The Advanced page: settings few people change, in folded groups, as in the fcitx5 edition."""

from gi.repository import Adw, Gtk

from . import bian_page, mode_page, options
from .i18n import _
from .pages import TeencodeGroup, preferences_group


class _Fold:
    """Takes rows as a group does and puts them in a folded row."""

    def __init__(self, row):
        self.row = row

    def add(self, widget):
        self.row.add_row(widget)


class AdvancedPage:
    """open_page(name) shows a page opened from a row here; open_setting(key) shows a setting."""

    def __init__(self, store, rows, open_page, open_setting, teencode_off):
        self.page = Adw.PreferencesPage(
            title=_("Advanced"),
            icon_name="preferences-other-symbolic",
            description=_(options.ADVANCED_LINE),
        )
        self.bian_note = bian_page.NoteGroup()
        self.page.add(self.bian_note.group)
        self.folds = {}
        self.links = {}
        self.modes = None
        self.teencode = None
        for title, keys in options.ADVANCED_GROUPS:
            if title == options.OTHER_GROUP:
                group = preferences_group(title)
                for key in keys:
                    group.add(rows.build(key))
                self.page.add(group)
                continue
            links = options.PAGE_LINKS.get(title, [])
            fold = Adw.ExpanderRow(
                title=_(title),
                subtitle=options.group_size(len(keys) + len(links)),
                use_markup=False,
            )
            # Search takes it for the group's title, not for a setting.
            fold.folds = True
            self.folds[title] = fold
            holder = _Fold(fold)
            if title == options.MODE_GROUP:
                self.modes = mode_page.ModeRows(store, rows, open_setting, holder)
                self.teencode = TeencodeGroup(store, teencode_off, holder)
            else:
                for key in keys:
                    holder.add(rows.build(key))
            for name, label, hint in links:
                holder.add(self._link(name, label, hint, open_page))
            group = Adw.PreferencesGroup()
            group.add(fold)
            self.page.add(group)
        self.page.connect("map", lambda _page: self.modes.refresh_apps())

    def _link(self, name, label, hint, open_page):
        row = Adw.ActionRow(
            title=_(label).rstrip("…"), subtitle=_(hint), activatable=True, use_markup=False
        )
        row.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
        row.connect("activated", lambda _r: open_page(name))
        # Only its group is found: the page it opens is searched for its own settings.
        row.group_only = True
        self.links[name] = row
        return row

    def open_fold(self, title):
        """Opens one group, the others closed, as when coming from the old page."""
        for name, fold in self.folds.items():
            fold.set_expanded(name == title)
        return self.folds[title]
