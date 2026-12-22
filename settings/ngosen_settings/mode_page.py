# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The mode menu settings, in their group of the Advanced page as the fcitx5 edition lays them
out: the menu's key and the per-app switches it lists. The menu's keys and order are fixed."""

from gi.repository import Adw, Gtk

from . import options, per_app
from .i18n import _
from .per_app_page import shown_name

# The file of each switch, to say which apps have it on.
SWITCH_TABLES = {
    "ShowModeTeencode": per_app.TEENCODE,
    "ShowModeVim": per_app.VIM,
    "ShowModeLatex": per_app.LATEX,
}


def apps_on_text(apps):
    """The line that stands in for a per-app list: the apps by name, or how many when many."""
    names = [shown_name(app) for app in apps]
    if not names:
        return _("Not on in any app.")
    if len(names) <= 3:
        return _("On in {}").format(", ".join(names))
    return _("On in {} apps").format(len(names))


def switch_apps(folder):
    """Per switch, the line naming the apps it is on in; empty when a file cannot be read."""
    try:
        found = per_app.read(folder)
    except OSError:
        return {}
    return {
        key: apps_on_text([app.name for app in found if table in app.values])
        for key, table in SWITCH_TABLES.items()
    }


class ModeRows:
    """Adds the mode rows to holder; open_setting(key) shows the row of another setting."""

    def __init__(self, store, rows, open_setting, holder):
        self.store = store
        self.open_setting = open_setting
        self.switch_rows = {}
        for key in dict(options.ADVANCED_GROUPS)[options.MODE_GROUP]:
            row = rows.build(key)
            if key in options.MODE_SWITCHES:
                self.switch_rows[key] = row
            holder.add(row)
        holder.add(self._teencode_note())
        self.status = {}
        self.refresh()

    def _teencode_note(self):
        note = Adw.ActionRow(use_markup=False, visible=False, css_classes=["dim-label"])
        # A note, not a setting to find.
        note.searchable = False
        note.button = Gtk.Button(label=_("Open setting"), valign=Gtk.Align.CENTER)
        note.button.connect("clicked", lambda _b: self.open_setting(options.TEENCODE_NEEDS))
        note.add_suffix(note.button)
        self.teencode_note = note
        return note

    def refresh(self):
        """Says why teencode is missing from the menu, and which apps have each switch on."""
        left_out = self.store.values.get(options.TEENCODE_NEEDS) != "True"
        title = _("Teencode")
        self.teencode_note.set_title(f"{title}: {_(options.TEENCODE_LEFT_OUT)}")
        self.teencode_note.set_visible(left_out)
        for key, row in self.switch_rows.items():
            lines = [_(options.HINTS[key]), self.status.get(key, "")]
            row.set_subtitle("\n".join(line for line in lines if line))

    def refresh_apps(self):
        """Reads which apps have each switch on; the keyboard may have changed them since."""
        self.status = switch_apps(self.store.folder)
        self.refresh()
