# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The apps that have something of their own, each thing with a button that takes it off."""

from gi.repository import Adw, Gtk

from . import options, per_app
from .i18n import _
from .per_app import EMOJI, LANGUAGE, LATEX, MODE, SUGGEST, TEENCODE, VIM

ICON = "view-list-symbolic"


def _titles():
    return {
        MODE: _("Mode"),
        LANGUAGE: _("Language by the switch key"),
        EMOJI: _("Emoji suggestions"),
        TEENCODE: _("Teencode"),
        SUGGEST: _("Word suggestions"),
        VIM: _("Vim mode"),
        LATEX: _("LaTeX symbols"),
    }


def shown_name(name):
    """The name as text GTK can show: bytes that are not UTF-8 were kept as surrogates."""
    return name.encode("utf-8", "surrogateescape").decode("utf-8", "replace")


def value_text(table, value):
    if table == MODE:
        return {"Sen": _("Sen"), "Preedit": _("Preedit")}.get(value, _("OFF"))
    if table == LANGUAGE:
        return _("Vietnamese") if value else _("English")
    return _("On")


def button_text(table):
    return {MODE: _("Remove own mode"), LANGUAGE: _("Forget")}.get(table, _("Turn off"))


def accessible_name(table, app):
    """The button's words first, so voice control finds it by them."""
    names = {
        MODE: _("Remove own mode of {}"),
        LANGUAGE: _("Forget the language of {}"),
        EMOJI: _("Turn off emoji in {}"),
        TEENCODE: _("Turn off teencode in {}"),
        SUGGEST: _("Turn off word suggestions in {}"),
        VIM: _("Turn off Vim mode in {}"),
        LATEX: _("Turn off LaTeX symbols in {}"),
    }
    return names[table].format(app)


def done_text(table, app):
    texts = {
        MODE: _("{} has no mode of its own now."),
        LANGUAGE: _("The switch key forgot the language of {}."),
        EMOJI: _("Emoji are off in {}."),
        TEENCODE: _("Teencode is off in {}."),
        SUGGEST: _("Word suggestions are off in {}."),
        VIM: _("Vim mode is off in {}."),
        LATEX: _("LaTeX symbols are off in {}."),
    }
    return texts[table].format(app)


def shown_tables(app, each_app):
    """The engine reads the remembered languages only when the switch is kept per app."""
    return [t for t in per_app.ORDER if t in app.values and (t != LANGUAGE or each_app)]


def description(each_app):
    text = _(
        "What each app has of its own, set from the mode menu in that app. To add an app, do it"
        " there."
    )
    if each_app:
        text += " " + _(
            "An app without its own mode still gets the language the switch key remembered for it."
        )
    return text


def empty_text(values):
    menu = values.get("ModeMenuKey", "grave")
    label = dict(options.MODE_MENU_KEYS).get(menu)
    if not menu or label is None:
        return _(
            "No app has anything of its own yet. Set a mode menu key on the Typing page, then"
            " press it in an app while typing Vietnamese to give that app its own mode or turn"
            " Emoji, Teencode or word suggestions on there."
        )
    return _(
        "No app has anything of its own yet. In the app you are typing in, press {} while typing"
        " Vietnamese to give it its own mode or turn Emoji, Teencode or word suggestions on there."
    ).format(_(label))


class PerAppPage:
    """show_message(text, undo) shows a toast with Undo when undo is given; on_change() runs after
    a change, for the pages that list the same apps."""

    def __init__(self, store, show_message, on_change):
        self.store = store
        self.show_message = show_message
        self.on_change = on_change
        self.page = Adw.PreferencesPage(title=_("Per app"), icon_name=ICON)
        self.group = Adw.PreferencesGroup()
        self.rows = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
        self.group.add(self.rows)
        self.page.add(self.group)
        self.buttons = {}
        self._shown = None
        self.page.connect("map", lambda _page: self.refresh())
        self.refresh()

    def _each_app(self):
        return self.store.values.get("ToggleScope") == "Each app"

    def _read(self):
        """(apps, None) or (None, why they cannot be shown)."""
        try:
            return per_app.read(self.store.folder), None
        except OSError as error:
            return None, _("Could not read what each app has of its own: {}").format(
                error.strerror or error
            )

    def refresh(self):
        """Shows what the files hold now; the keyboard may have changed them since."""
        apps, failed = self._read()
        each_app = self._each_app()
        listed = [(app, shown_tables(app, each_app)) for app in apps or []]
        listed = [(app, tables) for app, tables in listed if tables]
        apps = [(a.name, [(t, a.values[t]) for t in ts]) for a, ts in listed]
        shown = (failed, each_app, empty_text(self.store.values), apps)
        if shown == self._shown:
            return
        self._shown = shown
        focus = self._focused()
        expanded = {row.app for row in self._app_rows() if row.get_expanded()}
        self.group.set_description(description(each_app))
        self.rows.remove_all()
        self.buttons = {}
        for app, tables in listed:
            self.rows.append(self._app_row(app, tables, app.name in expanded))
        if not listed:
            empty = Adw.ActionRow(
                title=failed or empty_text(self.store.values),
                use_markup=False,
                css_classes=["dim-label"],
            )
            empty.set_title_lines(0)
            empty.set_activatable(False)
            self.rows.append(empty)
        self._refocus(focus)

    def _app_rows(self):
        rows = []
        child = self.rows.get_first_child()
        while child is not None:
            if isinstance(child, Adw.ExpanderRow):
                rows.append(child)
            child = child.get_next_sibling()
        return rows

    def _app_row(self, app, tables, expanded):
        titles = _titles()
        row = Adw.ExpanderRow(title=shown_name(app.name), use_markup=False, expanded=expanded)
        row.app = app.name
        row.set_subtitle(" · ".join(titles[t] for t in tables))
        for table in tables:
            line = Adw.ActionRow(
                title=titles[table], subtitle=value_text(table, app.values[table]), use_markup=False
            )
            button = Gtk.Button(label=button_text(table), valign=Gtk.Align.CENTER)
            button.update_property(
                [Gtk.AccessibleProperty.LABEL], [accessible_name(table, shown_name(app.name))]
            )
            button.connect("clicked", lambda _b, t=table, a=app.name: self.remove(t, a))
            line.add_suffix(button)
            row.add_row(line)
            self.buttons[(app.name, table)] = button
        return row

    def _focused(self):
        root = self.page.get_root()
        widget = root.get_focus() if root else None
        order = list(self.buttons)
        for place, button in self.buttons.items():
            if button is widget:
                return place, order.index(place)
        # On an app's own row: its header, which a redraw replaces.
        for row in self._app_rows():
            if widget is not None and (widget is row or widget.is_ancestor(row)):
                return (row.app, None), None
        return None

    def _refocus(self, focus):
        # The same button, else the one now in its place, else the list: never lost to the window.
        if focus is None:
            return
        place, index = focus
        if index is None:
            row = next((r for r in self._app_rows() if r.app == place[0]), None)
            if row is not None:
                # grab_focus() on an expander row does nothing on libadwaita 1.5.
                row.child_focus(Gtk.DirectionType.TAB_FORWARD)
            else:
                self.rows.grab_focus()
            return
        order = list(self.buttons)
        if place not in self.buttons and order:
            place = order[min(index, len(order) - 1)]
        button = self.buttons.get(place)
        if button is None:
            self.rows.grab_focus()
            return
        button.get_ancestor(Adw.ExpanderRow).set_expanded(True)
        button.grab_focus()

    def remove(self, table, app):
        try:
            undo = per_app.remove(self.store.folder, table, app)
        except OSError as error:
            self.show_message(_("Cannot save: {}").format(error.strerror or error), None)
            self.refresh()
            return
        self.refresh()
        self.on_change()
        if undo is None:
            # Taken off from the keyboard since the page drew.
            return
        self.show_message(done_text(table, shown_name(app)), self._undo(undo, shown_name(app)))

    def _undo(self, undo, app):
        def take_back():
            try:
                done = undo()
            except OSError as error:
                self.show_message(_("Cannot save: {}").format(error.strerror or error), None)
                return
            self.refresh()
            self.on_change()
            if done == "kept":
                self.show_message(
                    _("Not put back in {}: it was set again from the keyboard.").format(app), None
                )

        return take_back
