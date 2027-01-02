# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""What each app has of its own: one row per app that opens to its settings."""

from gi.repository import Adw, GLib, Gtk

from . import options, per_app_list, search
from .i18n import _
from .pages import preferences_group, whole_value_factory

ICON = "view-list-symbolic"


def _focus_row(row):
    # child_focus() would move on from a focus already inside the row.
    root = row.get_root()
    focus = root.get_focus() if root else None
    if focus is not None and focus.is_ancestor(row):
        return
    # grab_focus() on an expander row does nothing on libadwaita 1.5; this reaches its header.
    row.child_focus(Gtk.DirectionType.TAB_FORWARD)


def _boxed_list():
    return Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])


def _with_button(label, on_click):
    """A line with one button at its end, as (row, button)."""
    row = Adw.ActionRow(use_markup=False)
    row.set_title_lines(0)
    row.set_subtitle_lines(0)
    button = Gtk.Button(label=label, valign=Gtk.Align.CENTER)
    button.connect("clicked", lambda _b: on_click())
    row.add_suffix(button)
    return row, button


class ValueRow(Adw.ComboRow):
    """A choice of one value, with a hint below its name when there is something to say."""

    def __init__(self, name, on_pick):
        super().__init__(title=name, use_markup=False)
        self.set_subtitle_lines(0)
        # The default factory still draws the popup list, with its check marks.
        self.set_list_factory(self.get_factory())
        self.set_factory(whole_value_factory())
        self._on_pick = on_pick
        # Setting it from here must not count as the user changing it.
        self._filling = False
        self._options = []
        self._value = ""
        self.connect("notify::selected", self._picked)

    def show_value(self, value, options, hint):
        self._value = value
        self._filling = True
        if options != self._options:
            self._options = options
            self.set_model(Gtk.StringList.new([text for _value, text in options]))
        self.set_selected([held for held, _text in options].index(value))
        self.set_subtitle(hint)
        self._filling = False

    def _picked(self, *_args):
        at = self.get_selected()
        if self._filling or at >= len(self._options):
            return
        value = self._options[at][0]
        # A choice put back after a failed save is reported late, once _filling is over.
        if value != self._value:
            self._on_pick(value)


class AppRow(Adw.ExpanderRow):
    """One app. Its controls stay for as long as the app is listed, so focus stays on them too."""

    def __init__(self, page, key):
        super().__init__(use_markup=False)
        self.app_key = key
        self._page = page
        # Setting a switch from here must not count as the user changing it.
        self._filling = False
        self.mode = ValueRow(_("Mode"), lambda value: page.change("set_mode", key, value))
        self.add_row(self.mode)
        self.choices = {}
        for table, (_key, name) in per_app_list.CHOICES.items():
            choice = ValueRow(_(name), lambda v, t=table: page.change("set_choice", key, t, v))
            self.add_row(choice)
            self.choices[table] = choice
        self.switches = {}
        for table in per_app_list.SWITCHES:
            switch = Adw.SwitchRow(use_markup=False)
            switch.set_subtitle_lines(0)
            switch.connect("notify::active", self._switched, table)
            self.add_row(switch)
            self.switches[table] = switch
        self.language, self.forget = _with_button(_("Forget"), lambda: page.forget_language(key))
        self.language.set_title(_("Language by the switch key"))
        self.add_row(self.language)
        self.ident, self.remove_button = _with_button(
            _("Remove own settings"), lambda: page.change("remove", key)
        )
        self.remove_button.add_css_class("destructive-action")
        self.add_row(self.ident)

    def update_from(self, row):
        self._row = row
        self._filling = True
        self.set_title(row.name)
        self.set_subtitle(row.summary)
        self.mode.show_value(row.mode, row.modes, row.mode_hint)
        for choice in row.choices:
            box = self.choices[choice.table]
            box.show_value(choice.value, choice.options, choice.locked or choice.hint)
            box.set_sensitive(not choice.locked)
            box.set_visible(choice.shown)
        for held in row.switches:
            switch = self.switches[held.table]
            switch.set_title(held.title)
            switch.set_subtitle(held.locked or held.hint)
            switch.set_active(held.on)
            switch.set_sensitive(not held.locked)
        self.language.set_subtitle(row.language)
        self.language.set_visible(bool(row.language))
        self.ident.set_title(_("The app calls itself {}").format(per_app_list.shown_name(row.key)))
        # Each starts with the button's own words, so voice control finds it by them.
        for button, label in (
            (self.remove_button, _("Remove own settings of {}")),
            (self.forget, _("Forget the language of {}")),
        ):
            button.update_property([Gtk.AccessibleProperty.LABEL], [label.format(row.name)])
        self._filling = False

    def _switched(self, switch, _pspec, table):
        held = next(s.on for s in self._row.switches if s.table == table)
        if not self._filling and switch.get_active() != held:
            self._page.change("set_switch", self.app_key, table, switch.get_active())


class PerAppPage:
    """The apps with something of their own, then the keys that change an app from the keyboard.

    show_message(text, undo) shows a toast with Undo when undo is given; open_check() shows the
    Check my machine page.
    """

    def __init__(self, apps, rows, show_message, open_check):
        self.list = apps
        self.show_message = show_message
        self.open_check = open_check
        self.dialog = None
        # What "Add app…" lists while open, and its rows by app key.
        self._offer = None
        self.offered = {}
        self.app_rows = {}
        self.page = Adw.PreferencesPage(title=_("Per app"), icon_name=ICON)
        self.group = Adw.PreferencesGroup(title=_("Apps with own settings"))
        self.add_button = Gtk.Button(label=_("Add app…"), valign=Gtk.Align.CENTER)
        self.add_button.connect("clicked", lambda _b: self.show_offer())
        self.group.set_header_suffix(self.add_button)
        # App names are the user's own entries, not settings to find.
        self.group.searchable = False
        self.apps_box = _boxed_list()
        self.empty = Adw.ActionRow(use_markup=False, css_classes=["dim-label"], activatable=False)
        self.empty.set_title_lines(0)
        self.apps_box.append(self.empty)
        self.group.add(self.apps_box)
        self.page.add(self.group)
        for title, keys in options.PER_APP_GROUPS:
            group = preferences_group(
                title, _(options.MENU_LINE) if title == options.MENU_GROUP else None
            )
            for key in keys:
                group.add(rows.build(key))
            self.page.add(group)
        self.teencode = rows.rows["ShowModeTeencode"]
        self.page.connect("map", lambda _page: self._mapped())
        self.refresh()

    def _mapped(self):
        self.refresh()
        # An engine that does not answer would hold back the page itself.
        GLib.idle_add(self.look)

    def look(self):
        """Reads the files again and asks the engine, while the page is on screen."""
        if not self.page.get_mapped():
            return
        self.list.look()
        self.refresh()
        if self._offer is not None:
            self._fill_offer()

    def refresh(self):
        """Shows what the files hold now; rows still listed keep their controls and focus."""
        self.list.load()
        self._show()

    def _show(self):
        self._say_teencode_left_out()
        older = self.list.older
        self.group.set_description(
            per_app_list.older_text() if older else per_app_list.description()
        )
        self.add_button.set_sensitive(not older and not self.list.failed)
        rows = self.list.rows()
        self.empty.set_title(self.list.failed or per_app_list.empty_text(self.list.store.values))
        self.empty.set_visible(not rows)
        self._drop({row.key for row in rows})
        for place, row in enumerate(rows):
            widget = self.app_rows.get(row.key)
            if widget is None:
                widget = self.app_rows[row.key] = AppRow(self, row.key)
                # The empty text is the first row, shown or not.
                self.apps_box.insert(widget, place + 1)
            widget.update_from(row)

    def _say_teencode_left_out(self):
        needed = options.TEENCODE_NEEDS
        hint = _(options.HINTS["ShowModeTeencode"])
        if self.list.store.values.get(needed) != "True":
            hint = _(options.TEENCODE_LEFT_OUT).format(_(options.LABELS[needed]))
        self.teencode.set_subtitle(hint)

    def _drop(self, listed):
        root = self.page.get_root()
        focus = root.get_focus() if root else None
        for widget in [w for key, w in self.app_rows.items() if key not in listed]:
            at = widget.get_index()
            held = focus is not None and (focus is widget or focus.is_ancestor(widget))
            del self.app_rows[widget.app_key]
            self.apps_box.remove(widget)
            if held:
                self._focus_near(at, listed)

    def _focus_near(self, at, listed):
        # The app now in its place, else the one before, else the button that adds one.
        left = sorted(
            (w for key, w in self.app_rows.items() if key in listed), key=lambda w: w.get_index()
        )
        if left:
            _focus_row(next((w for w in left if w.get_index() >= at), left[-1]))
        else:
            self.add_button.grab_focus()

    def show_offer(self):
        """Lists the apps typed in, to add one or go to its row."""
        self.dialog = dialog = Adw.Dialog(title=_("Choose an open app"), content_width=420)
        self._offer_group = Adw.PreferencesGroup()
        self._offer_rows = _boxed_list()
        self._offer_rows.set_sort_func(
            lambda a, b: self._places[a.app_key] - self._places[b.app_key]
        )
        self._offer_group.add(self._offer_rows)
        self._offer_check = Gtk.Button(label=_("Check my machine"), halign=Gtk.Align.START)
        self._offer_check.connect("clicked", lambda _b: self._leave_for_check())
        self._offer_group.add(self._offer_check)
        page = Adw.PreferencesPage()
        page.add(self._offer_group)
        view = Adw.ToolbarView(content=page)
        view.add_top_bar(Adw.HeaderBar())
        dialog.set_child(view)
        self.offered = {}
        self.list.look()
        self._fill_offer()
        dialog.connect("closed", self._offer_closed)
        dialog.present(self.page.get_root())

    def _offer_closed(self, _dialog):
        self._offer = None

    def _fill_offer(self):
        """Shows what is open now; rows still listed stay, so focus stays on them."""
        self._offer = offer = self.list.offer()
        self._offer_group.set_description(offer.note)
        self._offer_rows.set_visible(bool(offer.apps))
        self._offer_check.set_visible(offer.open_check)
        listed_now = [key for key, _name, _listed in offer.apps]
        self._places = {key: place for place, key in enumerate(listed_now)}
        for key in [key for key in self.offered if key not in listed_now]:
            self._offer_rows.remove(self.offered.pop(key))
        for key, name, listed in offer.apps:
            row = self.offered.get(key)
            if row is None:
                row = self.offered[key] = Adw.ActionRow(use_markup=False, activatable=True)
                row.app_key = key
                row.connect("activated", lambda _r, k=key: self.pick(k))
                self._offer_rows.append(row)
            row.set_title(name)
            row.set_subtitle(_("Already here, choose to change it") if listed else "")
        self._offer_rows.invalidate_sort()

    def _leave_for_check(self):
        self.dialog.close()
        self.open_check()

    def open_app(self, app):
        """Opens the row of the app the menu was opened in; an app that cannot have one is ignored."""
        key = per_app_list.offered_key(app)
        if not key:
            return
        if self._offer is not None:
            self.pick(key)
            return
        self._open_row(key)
        if key in self.app_rows:
            search.focus_when_laid_out(self.app_rows[key])

    def _open_row(self, key):
        self.list.add(key)
        self.refresh()
        # Rows left open above would push this one's settings out of sight.
        for name, row in self.app_rows.items():
            row.set_expanded(name == key)

    def pick(self, key):
        """Opens the app's row, adding it when it is new."""
        self._open_row(key)
        # Once closed, libadwaita gives focus back to the button that opened the dialog.
        self.dialog.connect("closed", lambda _d: GLib.idle_add(self._refocus, key))
        self.dialog.close()

    def _refocus(self, key):
        # The window may have closed, or the user moved to another page, while this waited.
        if self.page.get_mapped() and key in self.app_rows:
            _focus_row(self.app_rows[key])
        return GLib.SOURCE_REMOVE

    def change(self, action, *args):
        """Runs a change of self.list, then shows and tells what came of it."""
        message, undo = getattr(self.list, action)(*args)
        self._show()
        self.show_message(message, self._undo(undo) if undo else None)

    def forget_language(self, key):
        self.change("forget_language", key)
        # The button goes with the language.
        row = self.app_rows.get(key)
        if row is not None and self.page.get_mapped():
            _focus_row(row)

    def _undo(self, undo):
        def take_back():
            message = undo()
            self._show()
            if message:
                self.show_message(message, None)

        return take_back
