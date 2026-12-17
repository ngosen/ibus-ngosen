# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The Modes page: the mode menu keys, then the typing styles and the per-app switches in the
order the menu shows them, as the fcitx5 edition lays it out."""

from gi.repository import Adw, Gdk, GLib, GObject, Gtk

from . import options, per_app
from .i18n import N_, _
from .per_app_page import shown_name

ICON = "view-list-symbolic"
# The file of each switch, to say which apps have it on.
SWITCH_TABLES = {
    "Emoji": per_app.EMOJI,
    "Suggest": per_app.SUGGEST,
    "Teencode": per_app.TEENCODE,
    "Vim": per_app.VIM,
    "Latex": per_app.LATEX,
}
LIST_HELP = N_(
    "Drag a mode onto another, or press Alt+Up or Alt+Down, to reorder the menu; a right click or"
    " the Menu key shows the same moves. Use the check boxes to show or hide a mode, and type a"
    " letter or digit to set its key."
)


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
        mode: apps_on_text([app.name for app in found if table in app.values])
        for mode, table in SWITCH_TABLES.items()
    }


class ModePage:
    """on_change(key, value) saves a setting; open_setting(key) shows the row of another one."""

    def __init__(self, store, rows, on_change, open_setting):
        self.store = store
        self.on_change = on_change
        self.open_setting = open_setting
        self.page = Adw.PreferencesPage(title=_("Modes"), icon_name=ICON)
        group = Adw.PreferencesGroup(title=_(options.MODE_MENU_GROUP))
        for key in ("ModeMenuKey", "CycleModeKey"):
            group.add(rows.build(key))
        self.page.add(group)
        self.mode_rows = {}
        self.notes = {}
        self._menu = None
        self.lists = []
        for title, names, hint in (
            (options.TYPING_STYLES_GROUP, options.TYPING_STYLES, options.HINTS["ModeOrder"]),
            (options.MODE_SWITCHES_GROUP, options.MODE_SWITCHES, options.MODE_SWITCHES_HINT),
        ):
            self.page.add(self._list(rows, title, names, hint))
        self.page.connect("map", lambda _page: self.refresh_apps())
        self.refresh()

    def _list(self, rows, title, names, hint):
        group = Adw.PreferencesGroup(title=_(title), description=_(hint))
        modes = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
        modes.set_sort_func(self._sort)
        modes.names = names
        self.lists.append(modes)
        group.add(modes)
        for name in names:
            modes.append(self._mode_row(rows, name))
            if name in options.HIDDEN_FROM_MENU:
                group.add(self._hidden_note(name))
        if names == options.MODE_SWITCHES:
            group.add(
                Gtk.Label(
                    label=_(LIST_HELP),
                    wrap=True,
                    xalign=0,
                    margin_top=12,
                    css_classes=["dim-label"],
                )
            )
        return group

    def _mode_row(self, rows, name):
        row = Adw.ActionRow(title=_(options.MODE_TITLES[name]), use_markup=False)
        row.mode = name
        row.add_prefix(rows.mode_check(options.MODE_SHOWN[name]))
        row.add_suffix(rows.mode_shortcut(options.MODE_SHORTCUTS[name]))
        source = Gtk.DragSource(actions=Gdk.DragAction.MOVE)
        source.connect("prepare", lambda *_a: Gdk.ContentProvider.new_for_value(name))
        row.add_controller(source)
        target = Gtk.DropTarget.new(GObject.TYPE_STRING, Gdk.DragAction.MOVE)
        target.connect("drop", lambda _t, value, _x, _y: self.move(value, name))
        row.add_controller(target)
        keys = Gtk.EventControllerKey()
        keys.connect(
            "key-pressed", lambda _c, keyval, _code, state: self.on_key(name, keyval, state)
        )
        row.add_controller(keys)
        click = Gtk.GestureClick(button=Gdk.BUTTON_SECONDARY)
        click.connect("pressed", lambda *_a: self.open_menu(name))
        row.add_controller(click)
        self.mode_rows[name] = row
        return row

    def _hidden_note(self, mode):
        # A row would join the group's own list, above the modes it is about.
        note = Gtk.Box(spacing=12, margin_top=12, visible=False)
        note.text = Gtk.Label(wrap=True, xalign=0, hexpand=True, css_classes=["dim-label"])
        note.button = Gtk.Button(label=_("Open setting"), valign=Gtk.Align.CENTER)
        note.button.connect("clicked", lambda _b: self._open_hidden_setting(mode))
        note.append(note.text)
        note.append(note.button)
        self.notes[mode] = note
        return note

    def _open_hidden_setting(self, mode):
        found = options.hidden_note(mode, self.store.values)
        if found:
            self.open_setting(found[1])

    def order(self):
        return options.mode_order(self.store.values.get("ModeOrder", ""))

    def _sort(self, first, second):
        order = self.order()
        return order.index(first.mode) - order.index(second.mode)

    def move(self, name, onto):
        """Puts mode name where onto is, as a drop does; False when it cannot go there."""
        order = self.order()
        if name == onto or name not in order or onto not in order:
            return False
        # The engine lists typing styles before the switches, so a drop across them would not stick.
        if options.mode_group(name) != options.mode_group(onto):
            return False
        # Dragged down it lands below the row, dragged up above it.
        below = order.index(onto) > order.index(name)
        order.remove(name)
        order.insert(order.index(onto) + below, name)
        self.on_change("ModeOrder", ",".join(order))
        self.refresh()
        return True

    def on_key(self, name, keyval, state):
        """Alt+Up and Alt+Down move the mode; Menu and Shift+F10 show the moves."""
        state &= Gtk.accelerator_get_default_mod_mask()
        if state == Gdk.ModifierType.ALT_MASK and keyval in (Gdk.KEY_Up, Gdk.KEY_Down):
            self.step(name, -1 if keyval == Gdk.KEY_Up else 1)
            return True
        if (keyval, state) in ((Gdk.KEY_Menu, 0), (Gdk.KEY_F10, Gdk.ModifierType.SHIFT_MASK)):
            self.open_menu(name)
            return True
        return False

    def step(self, name, step):
        """Moves a mode one place up or down within its list. Sorting keeps the focus where it is."""
        group = [n for n in self.order() if options.mode_group(n) == options.mode_group(name)]
        to = group.index(name) + step
        if not 0 <= to < len(group):
            return False
        return self.move(name, group[to])

    def _focus(self):
        root = self.page.get_root()
        return root.get_focus() if root else None

    def open_menu(self, name):
        menu = self.row_menu(name)
        menu.opener = self._focus()
        menu.popup()

    def row_menu(self, name):
        """Move up and Move down for a mode, the keyboard's way to what a drag does."""
        if self._menu is None:
            self._menu = Gtk.Popover()
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            self._menu.up = Gtk.Button(label=_("Move up"), css_classes=["flat"])
            self._menu.down = Gtk.Button(label=_("Move down"), css_classes=["flat"])
            self._menu.up.connect("clicked", lambda _b: self._menu_step(-1))
            self._menu.down.connect("clicked", lambda _b: self._menu_step(1))
            box.append(self._menu.up)
            box.append(self._menu.down)
            self._menu.set_child(box)
            self._menu.opener = None
            self._menu.connect("closed", self._on_menu_closed)
        if self._menu.get_parent() is not None:
            self._menu.unparent()
        self._menu.set_parent(self.mode_rows[name])
        self._menu.mode = name
        group = [n for n in self.order() if options.mode_group(n) == options.mode_group(name)]
        self._menu.up.set_sensitive(group.index(name) > 0)
        self._menu.down.set_sensitive(group.index(name) < len(group) - 1)
        return self._menu

    def _on_menu_closed(self, menu):
        opener = menu.opener
        if opener is not None:
            # Newer GTK puts the focus on the popover's parent after "closed" runs.
            GLib.idle_add(self._refocus, opener, menu)

    def _refocus(self, opener, menu):
        menu.opener = None
        focus = self._focus()
        # Focus the user moved on to stays where it is.
        left_behind = focus is None or focus is menu.get_parent() or focus.is_ancestor(menu)
        if left_behind and opener.get_root() is not None:
            opener.grab_focus()
        return GLib.SOURCE_REMOVE

    def _menu_step(self, step):
        self._menu.popdown()
        self.step(self._menu.mode, step)

    def refresh(self):
        """Puts the rows in the saved order and says why a switch is missing from the menu."""
        for modes in self.lists:
            modes.invalidate_sort()
        for mode, note in self.notes.items():
            found = options.hidden_note(mode, self.store.values)
            title = _(options.MODE_TITLES[mode])
            note.text.set_label(f"{title}: {_(found[0])}" if found else "")
            note.set_visible(found is not None)

    def refresh_apps(self):
        """Says which apps have each switch on; the keyboard may have changed them since."""
        status = switch_apps(self.store.folder)
        for mode, row in self.mode_rows.items():
            if mode in SWITCH_TABLES:
                row.set_subtitle(status.get(mode, ""))
