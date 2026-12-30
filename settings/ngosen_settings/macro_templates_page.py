# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The user's macros with room for texts of several lines, as in the fcitx5 edition: the list, and
the macro picked in it."""

from gi.repository import Adw, Gio, GLib, Gtk, Pango

from . import macro_templates, pages, search
from .i18n import _
from .store import SCOPES

# Below this the list and the macro show one at a time.
NARROW = "max-width: 520sp"
SCROLL_TRIES = 40


def _dim(label="", **properties):
    return Gtk.Label(label=label, css_classes=["dim-label", "caption"], **properties)


class _Row(Gtk.ListBoxRow):
    def __init__(self, draft):
        super().__init__()
        self.draft = draft
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin_top=6, margin_bottom=6)
        top = Gtk.Box(spacing=6)
        self.name = Gtk.Label(xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END)
        self.note = _dim()
        top.append(self.name)
        top.append(self.note)
        box.append(top)
        self.line = _dim(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        box.append(self.line)
        self.set_child(box)
        self.show_draft()

    def show_draft(self):
        draft = self.draft
        self.name.set_label(draft.key.strip() or _("Untitled template"))
        has_lines = macro_templates.has_lines(draft.text)
        lines = macro_templates.lines_text(draft.text) if has_lines else ""
        self.note.set_label(_("Not saved") if draft.is_changed() else lines)
        self.line.set_label(macro_templates.first_line(draft.text))


class MacroTemplatesPage:
    """Edits the macros of `store`, as macro_templates.Templates takes it. on_import() and
    on_export() ask for a macro file."""

    def __init__(self, store, on_import, on_export):
        self.on_import = on_import
        self.on_export = on_export
        self.templates = macro_templates.Templates(store)
        self.draft = None
        self._showing = False
        self.split = Adw.NavigationSplitView(
            min_sidebar_width=200, max_sidebar_width=300, sidebar_width_fraction=0.38
        )
        self.split.set_sidebar(Adw.NavigationPage(title=_("Your macros"), child=self._list_pane()))
        self.split.set_content(Adw.NavigationPage(title=_("Macro"), child=self._text_pane()))
        self.page = Adw.BreakpointBin(child=self.split, width_request=300, height_request=150)
        narrow = Adw.Breakpoint.new(Adw.BreakpointCondition.parse(NARROW))
        narrow.add_setter(self.split, "collapsed", True)
        self.page.add_breakpoint(narrow)
        self.page.connect("unmap", lambda _w: self._leave())
        self.refresh()

    def _list_pane(self):
        pane = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=8,
            margin_top=12,
            margin_bottom=12,
            margin_start=12,
            margin_end=12,
        )
        self.search = Gtk.SearchEntry(placeholder_text=_("Find an abbreviation or text"))
        self.search.connect("search-changed", lambda _s: self._fill())
        pane.append(self.search)
        self.list = pages.PageList()
        self.list.update_property([Gtk.AccessibleProperty.LABEL], [_("Your macros")])
        self.list.set_placeholder(
            Gtk.Label(
                label=_("No macros found."),
                wrap=True,
                margin_top=12,
                margin_bottom=12,
                css_classes=["dim-label"],
            )
        )
        self.list.connect("row-selected", self._on_selected)
        self.list.connect("row-activated", lambda _l, _row: self.split.set_show_content(True))
        self.scroller = Gtk.ScrolledWindow(
            child=self.list, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER
        )
        pane.append(self.scroller)
        buttons = Gtk.Box(spacing=8)
        self.add_button = Gtk.Button(label=_("New template"), hexpand=True, halign=Gtk.Align.START)
        self.add_button.connect("clicked", lambda _b: self.open_new())
        buttons.append(self.add_button)
        buttons.append(self._file_button())
        pane.append(buttons)
        return pane

    def _file_button(self):
        menu = Gio.Menu()
        actions = Gio.SimpleActionGroup()
        self.actions = {}
        for name, label, run in (
            ("import", _("Add from a file…"), self.on_import),
            ("export", _("Save to a file…"), self.on_export),
        ):
            menu.append(label, f"macros.{name}")
            action = self.actions[name] = Gio.SimpleAction.new(name, None)
            action.connect("activate", lambda *_args, run=run: (self.commit(), run()))
            actions.add_action(action)
        button = Gtk.MenuButton(label=_("File"), menu_model=menu)
        button.insert_action_group("macros", actions)
        return button

    def _text_pane(self):
        page = Adw.PreferencesPage()
        self.detail = pages.preferences_group()
        page.add(self.detail)
        self.key_row = Adw.EntryRow(title=_("Abbreviation (e.g. kg)"))
        self.key_row.connect("changed", lambda _r: self._on_typed())
        self.key_row.connect("entry-activated", lambda _r: self.commit())
        self._commit_on_leave(self.key_row)
        self.key_note = pages.note_row()
        self.text_note = pages.note_row()
        self.text_note.add_css_class("error")
        self.note = pages.status_row()
        self.scope_row = Adw.ComboRow(
            title=_("Use when"),
            model=Gtk.StringList.new([_(pages.SCOPE_LABELS[scope]) for scope in SCOPES]),
        )
        self.scope_row.connect("notify::selected", lambda *_a: self._on_scope())
        for row in (
            self.key_row,
            self.key_note,
            self._text_row(),
            self.text_note,
            self.note,
            self.scope_row,
        ):
            self.detail.add(row)
        self.remove_button = Gtk.Button(
            label=_("Remove template"), halign=Gtk.Align.END, css_classes=["destructive-action"]
        )
        self.remove_button.connect("clicked", lambda _b: self._remove())
        last = pages.preferences_group()
        last.add(self.remove_button)
        page.add(last)
        return page

    def _text_row(self):
        row = Adw.PreferencesRow(activatable=False, focusable=False)
        box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=6,
            margin_top=10,
            margin_bottom=10,
            margin_start=12,
            margin_end=12,
        )
        line = Gtk.Box(spacing=6)
        title = _dim(_("Expanded Text"), xalign=0, hexpand=True)
        line.append(title)
        self.count = _dim()
        line.append(self.count)
        box.append(line)
        self.text = Gtk.TextView(
            wrap_mode=Gtk.WrapMode.WORD_CHAR, accepts_tab=False, css_classes=["typed", "inline"]
        )
        self.text.update_property([Gtk.AccessibleProperty.LABEL], [title.get_label()])
        self.text.get_buffer().connect("changed", lambda _b: self._on_typed())
        self._commit_on_leave(self.text)
        box.append(
            Gtk.ScrolledWindow(
                child=self.text,
                min_content_height=180,
                max_content_height=360,
                propagate_natural_height=True,
                hscrollbar_policy=Gtk.PolicyType.NEVER,
            )
        )
        row.set_child(box)
        return row

    def _commit_on_leave(self, widget):
        focus = Gtk.EventControllerFocus()
        focus.connect("leave", lambda _c: self.commit())
        widget.add_controller(focus)

    # The list

    def refresh(self):
        """Shows the macros as they are saved now, with what is typed here and not saved yet."""
        self.templates.sync()
        self._fill()

    def _found(self):
        needle = search.fold(self.search.get_text().strip())
        return [
            d
            for d in self.templates.drafts
            if needle in search.fold(d.key)
            or needle in search.fold(d.text)
            # What is typed and not saved stays in sight.
            or (d is self.draft and d.is_changed())
        ]

    def _fill(self):
        found = self._found()
        old = [row.draft for row in self._rows()]
        if old != found:
            self._showing = True
            pages.clear_list(self.list)
            for draft in found:
                self.list.append(_Row(draft))
            self._showing = False
        self.actions["export"].set_enabled(any(d.saved for d in self.templates.drafts))
        draft = self.draft
        if draft not in found:
            # The one in its place, as after a removal or an undo.
            place = old.index(draft) if draft in old else 0
            draft = found[min(place, len(found) - 1)] if found else None
        self._pick(draft)

    def _rows(self):
        rows = []
        while (row := self.list.get_row_at_index(len(rows))) is not None:
            rows.append(row)
        return rows

    def _on_selected(self, _list, row):
        if row is not None and not self._showing and row.draft is not self.draft:
            self._pick(row.draft)

    def _pick(self, draft):
        switched = draft is not self.draft
        if switched:
            self.commit()
            self.draft = draft
        self._showing = True
        row = next((r for r in self._rows() if r.draft is draft), None)
        if self.list.get_selected_row() is not row:
            self.list.select_row(row)
            # A row just added has no place yet.
            tries = iter(range(SCROLL_TRIES))
            GLib.timeout_add(
                50, lambda: not self._scroll_to_picked() and next(tries, None) is not None
            )
        self._showing = False
        self._show(switched)

    def _scroll_to_picked(self):
        """False while the row has no place in the list yet."""
        row = self.list.get_selected_row()
        if row is None:
            return True
        known, box = row.compute_bounds(self.list)
        bar = self.scroller.get_vadjustment()
        bottom = box.origin.y + box.size.height
        if not known or row.get_height() == 0 or bottom > bar.get_upper():
            return False
        bar.clamp_page(box.origin.y, bottom)
        return True

    def _show(self, switched=False):
        draft = self.draft or macro_templates.Draft()
        self._showing = True
        if self.key_row.get_text() != draft.key:
            self.key_row.set_text(draft.key)
        # Setting the same text again still drops the undo steps of the macro shown before.
        if switched or self._typed_text() != draft.text:
            self.text.get_buffer().set_text(draft.text)
        self.scope_row.set_selected(SCOPES.index(draft.scope))
        self._showing = False
        self.detail.set_sensitive(self.draft is not None)
        self.remove_button.set_sensitive(self.draft is not None)
        self._show_state()

    def _show_state(self):
        """What the draft shown still needs, under the box it is about."""
        draft = self.draft or macro_templates.Draft()
        key_problem = self.templates.key_problem(draft)
        text_problem = self.templates.text_problem(draft)
        pages.show_refusal(self.key_row, self.key_note, key_problem)
        pages.show_status(self.text_note, text_problem)
        self.count.set_label(macro_templates.length_text(draft.text) if draft.text else "")
        note = ""
        if not key_problem and not text_problem:
            note = self.templates.missing(draft)
            if not note and macro_templates.has_lines(draft.text):
                note = _(macro_templates.TERMINAL_NOTE)
        pages.show_status(self.note, note)
        for row in self._rows():
            row.show_draft()

    # Editing

    def _typed_text(self):
        buffer = self.text.get_buffer()
        return buffer.get_text(*buffer.get_bounds(), False)

    def _on_typed(self):
        if self._showing or self.draft is None:
            return
        self.draft.key = self.key_row.get_text()
        self.draft.text = self._typed_text()
        self._show_state()

    def _on_scope(self):
        if not self._showing and self.draft is not None:
            self.draft.scope = SCOPES[self.scope_row.get_selected()]
            self.commit()

    def _leave(self):
        # Newer libadwaita also unmaps the page for a moment while it lays it out, still shown.
        holder = self.page.get_parent()
        if isinstance(holder, Adw.ViewStack) and holder.get_visible_child() is self.page:
            return
        self.commit()
        self.templates.drop_blank()
        self._fill()

    def commit(self):
        """Saves the draft shown once it is whole; it is not saved while a key is being typed."""
        # Filling the boxes moves the focus, with one box still holding the previous macro.
        if self.draft is None or self._showing:
            return
        self.templates.commit(self.draft)
        self._show_state()

    def _remove(self):
        if self.templates.remove(self.draft):
            self._fill()
            self.split.set_show_content(False)

    # From the window and the Quick typing page

    def back(self):
        """Goes from the macro to the list where only one shows; False when there is no such step."""
        if not (self.split.get_collapsed() and self.split.get_show_content()):
            return False
        self.commit()
        self.split.set_show_content(False)
        return True

    def show_list(self):
        self.split.set_show_content(False)

    def open_key(self, key, text=None, scope=None):
        """Shows a saved macro, with a new text or scope for it when one is given."""
        self.search.set_text("")
        self.refresh()
        draft = self.templates.find(key)
        if text is not None and draft.is_changed():
            # What is typed there and not saved stays; the new text waits beside it.
            self.open_new(key, text, scope)
            return
        self._pick(draft)
        draft.text = draft.text if text is None else text
        draft.scope = scope or draft.scope
        self._show()
        self.split.set_show_content(True)
        self.text.grab_focus()

    def open_first(self):
        """Starts a macro when there is none to show."""
        if not self.templates.drafts:
            self.open_new()

    def open_new(self, key="", text="", scope=None):
        self.commit()
        self.search.set_text("")
        draft = self.templates.add(key, text, scope or SCOPES[0])
        self._fill()
        self._pick(draft)
        self.split.set_show_content(True)
        (self.text if key else self.key_row).grab_focus()

    def unsaved_keys(self):
        """Names what would be lost if the window closed now."""
        self.commit()
        return [d.key.strip() or _("Untitled template") for d in self.templates.unsaved()]
