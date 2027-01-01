# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The pages of the window. Each control saves as soon as it changes."""

from gi.repository import Adw, Gdk, GLib, Gtk, Pango

from . import key_savings, keymap, keys, macro_file, macro_templates, options, page_status
from . import store as stored
from .i18n import N_, _

# The last toggle key choice, which asks for keys instead of saving.
OTHER_KEYS = "\0other"
# Alone, or with Shift, these move between the buttons of the dialog instead of being recorded.
NAVIGATION = {"Tab", "ISO_Left_Tab", "Return", "KP_Enter", "Escape"}


def whole_value_factory():
    """Shows the chosen value in full; libadwaita's label shrinks to "C…" beside a wrapped subtitle."""
    factory = Gtk.SignalListItemFactory()
    factory.connect("setup", lambda _f, item: item.set_child(Gtk.Label(xalign=1)))
    factory.connect(
        "bind", lambda _f, item: item.get_child().set_label(item.get_item().get_string())
    )
    return factory


class SettingRows:
    """Builds a row for each setting and puts the saved values back into them."""

    def __init__(self, store, names, on_change, taken_keys=set):
        self.store = store
        self.names = names  # Values the engine accepts for InputMethod and OutputCharset.
        self.on_change = on_change
        self.taken_keys = taken_keys  # GNOME's shortcuts, which a toggle key may not use.
        self.loading = False
        self.rows = {}
        self.pairs = {}  # What each combo row lists, as (value, label).

    def build(self, key):
        if key == "DirectTyping":
            row = self._mode_row(key)
        elif key in options.ON_OFF:
            row = Adw.SwitchRow()
            row.connect("notify::active", lambda r, _p: self._on_off_changed(key, r))
        elif options.is_switch(key):
            row = Adw.SwitchRow()
            row.connect(
                "notify::active",
                lambda r, _p: self._changed(key, "True" if r.get_active() else "False"),
            )
        else:
            row = Adw.ComboRow()
            # The default factory still draws the popup list, with its check marks.
            row.set_list_factory(row.get_factory())
            row.set_factory(whole_value_factory())
            row.connect("notify::selected", lambda r, _p: self._changed(key, self._choice(key, r)))
        if key in options.ON_OFF:
            row.set_title(options.on_off_label(self.store.values.get(key, "")))
        else:
            row.set_title(_(options.LABELS[key]))
        vni = self.store.values.get("InputMethod") == "VNI"
        show_hint(row, key, _(options.HINTS[key]) if key in options.HINTS else "", vni)
        if key in options.MORE:
            _offer_more(row, key)
        # Search opens the setting itself, and tests count where each key shows.
        row.setting_key = key
        row.search_words = self._search_words(key)
        self.rows[key] = row
        return row

    def _search_words(self, key):
        words = list(options.SEARCH_WORDS.get(key, []))
        words += [
            label
            for _value, label in options.CHOICES.get(key, [])
            if label not in options.COMMON_CHOICES
        ]
        # The names the engine knows, such as VNI or TCVN3, are what people look for.
        names = self.names.get("OutputCharset" if key in options.CHARSET_KEYS else key, [])
        return [*words, *(_(word) for word in words), *names]

    def _mode_row(self, key):
        """Linked buttons, as the fcitx5 edition shows its Mode, so the other choice is in view."""
        row = Adw.ActionRow()
        box = Gtk.Box(css_classes=["linked"], valign=Gtk.Align.CENTER)
        first = None
        self.mode_buttons = {}
        for value, label, _hint in options.TYPING_MODES:
            button = Gtk.ToggleButton(label=_(label), css_classes=["mode-button"])
            button.set_group(first)
            first = first or button
            button.connect("toggled", self._mode_toggled, key, value)
            box.append(button)
            self.mode_buttons[value] = button
        row.add_suffix(box)
        return row

    def _mode_toggled(self, button, key, value):
        if button.get_active():
            hints = {v: hint for v, _label, hint in options.TYPING_MODES}
            self.rows[key].set_subtitle(_(hints[value]))
            self._changed(key, value)

    def choices(self, key):
        """(value, label) pairs; a value saved by hand that is not in the list stays offered."""
        if key in options.CHOICES:
            # Each language keeps its own name, as in fcitx5.
            translate = (lambda label: label) if key == "UiLanguage" else _
            pairs = [(value, translate(label)) for value, label in options.CHOICES[key]]
        else:
            names = self.names["OutputCharset" if key in options.CHARSET_KEYS else key]
            pairs = [(value, value) for value in names]
        current = self.store.values.get(key, "")
        if current not in (value for value, _label in pairs):
            shown = (
                keys.label(current)
                if key in ("ToggleKey", "ModeMenuKey", "ConvertKey")
                else current
            )
            pairs.append((current, shown))
        if key == "ToggleKey":
            pairs.append((OTHER_KEYS, _("Other keys…")))
        return pairs

    def _choice(self, key, row):
        index = row.get_selected()
        pairs = self.pairs.get(key, [])
        return pairs[index][0] if index < len(pairs) else None

    def _changed(self, key, value):
        if key == "InputMethod":
            self._show_example()
        if key in options.VALUE_HINTS:
            self._show_value_hint(key)
        if self.loading or value is None:
            return
        if value == OTHER_KEYS:
            self.capture = KeyCapture(self.taken_keys(), self._save_toggle_key, self.refresh)
            self.capture.present(self.rows[key].get_root())
            return
        self.on_change(key, value)
        self._apply_depends()

    def _apply_depends(self):
        """Greys a setting that does nothing while the one it depends on, or that one's own, is off."""

        def on(key):
            needed = options.controllers(key)
            return not needed or any(
                options.is_on(self.store.values.get(other)) and on(other) for other in needed
            )

        for key, row in self.rows.items():
            if key in options.DEPENDS:
                row.set_sensitive(on(key))

    def _on_off_changed(self, key, row):
        on, off = options.ON_OFF[key]
        value = on if row.get_active() else off
        if not self.loading:
            row.set_title(options.on_off_label(value))
        self._changed(key, value)

    def _save_toggle_key(self, value):
        self.on_change("ToggleKey", value)
        self.refresh()

    def _show_example(self):
        row = self.rows.get("InputMethod")
        if row is not None:
            row.set_subtitle(options.TYPING_EXAMPLES.get(self._choice("InputMethod", row), ""))

    def show_method_hints(self):
        vni = self.store.values.get("InputMethod") == "VNI"
        # The hints that count saved keys follow the input method on the Quick typing page.
        follows = options.VNI_HINTS.keys() | options.VNI_EXAMPLES.keys()
        for key in follows - set(key_savings.KEYS) & self.rows.keys():
            names = options.VNI_HINTS if vni and key in options.VNI_HINTS else options.HINTS
            show_hint(self.rows[key], key, _(names[key]) if key in names else "", vni)

    def _show_value_hint(self, key):
        row = self.rows[key]
        row.set_subtitle(options.value_hint(key, self._choice(key, row)))

    def refresh(self):
        self.loading = True
        try:
            self.show_method_hints()
            for key, row in self.rows.items():
                value = self.store.values.get(key, "")
                if key in options.ON_OFF:
                    row.set_active(value != options.ON_OFF[key][1])
                    row.set_title(options.on_off_label(value))
                    continue
                if isinstance(row, Adw.SwitchRow):
                    row.set_active(value == "True")
                    continue
                if key == "DirectTyping":
                    # Anything but False types with Sen, as the engine reads it.
                    self.mode_buttons["False" if value == "False" else "True"].set_active(True)
                    continue
                pairs = self.pairs[key] = self.choices(key)
                row.set_model(Gtk.StringList.new([label for _value, label in pairs]))
                row.set_selected([v for v, _label in pairs].index(value))
            self._show_example()
            for key in options.VALUE_HINTS.keys() & self.rows.keys():
                self._show_value_hint(key)
            self._apply_depends()
        finally:
            self.loading = False


def show_hint(row, key, hint, vni=False):
    """Sets a row's hint and keys to try, keeping the rest of the hint once it was asked for."""
    row.hint_parts = (hint, vni)
    if getattr(row, "rest_shown", False):
        hint = f"{hint} {_(options.MORE[key])}"
    row.set_subtitle(options.with_example(hint, options.example(key, vni)))


def _offer_more(row, key):
    """A button that shows the rest of a hint in place, as in fcitx5."""
    button = Gtk.Button(
        icon_name="help-about-symbolic",
        tooltip_text=_("Learn more"),
        valign=Gtk.Align.CENTER,
        css_classes=["flat"],
    )
    button.update_property([Gtk.AccessibleProperty.LABEL], [_("Learn more")])

    def show_all(_button):
        row.rest_shown = True
        show_hint(row, key, *row.hint_parts)
        button.set_visible(False)

    button.connect("clicked", show_all)
    row.more_button = button
    row.add_suffix(button)


def open_url(widget, url):
    Gtk.UriLauncher(uri=url).launch(widget.get_root(), None, None, None)


def status_row():
    """A row saying why what a page holds is not in use right now."""
    row = Adw.ActionRow(use_markup=False, css_classes=["dim-label"], visible=False)
    # It explains a state; search should not offer it as a setting.
    row.searchable = False
    return row


def note_row():
    """A row under an entry saying why what is typed there cannot be added."""
    row = Adw.ActionRow(use_markup=False, visible=False)
    row.searchable = False
    return row


def show_refusal(entry, note, error, text=""):
    """Marks the entry for an error; text alone says why there is nothing to add."""
    for widget in (entry, note):
        if error:
            widget.add_css_class("error")
        else:
            widget.remove_css_class("error")
    entry.set_tooltip_text(error or None)
    show_status(note, error or text)


class PageList(Gtk.ListBox):
    """The pages of the window, passed with one Tab; the arrow keys move between them."""

    def __init__(self):
        super().__init__(css_classes=["navigation-sidebar"])

    def do_focus(self, direction):
        # GtkListBox stops at each row and selects it. Its tab-behavior needs GTK 4.18.
        tab = direction in (Gtk.DirectionType.TAB_FORWARD, Gtk.DirectionType.TAB_BACKWARD)
        if tab and self.get_focus_child() is not None:
            return False
        return Gtk.ListBox.do_focus(self, direction)


def clear_list(box):
    """remove_all() takes the placeholder away with the rows."""
    while (row := box.get_row_at_index(0)) is not None:
        box.remove(row)


def show_status(row, text):
    row.set_title(text)
    row.set_visible(bool(text))


class KeyCapture:
    """Asks for a toggle key: the keys held together when the last of them comes up."""

    def __init__(self, taken, on_save, on_cancel):
        self.taken = taken
        self.on_save = on_save
        self.on_cancel = on_cancel
        # By key code, since a key can come up under another name (Alt as Meta, 1 as ! with Shift).
        self.held = set()
        self.pressed = {}
        self.value = None
        self.parent = None
        self.watch = None
        self.navigating = False
        self.dialog = Adw.AlertDialog(
            heading=_("Press the new keys"), body=_("Hold the keys together, then let go.")
        )
        self.shown = Gtk.Label()
        self.shown.add_css_class("title-2")
        self.note = Gtk.Label(wrap=True, justify=Gtk.Justification.CENTER)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.append(self.shown)
        box.append(self.note)
        self.dialog.set_extra_child(box)
        self.dialog.add_response("cancel", _("Cancel"))
        self.dialog.add_response("save", _("Save"))
        self.dialog.set_response_appearance("save", Adw.ResponseAppearance.SUGGESTED)
        self.dialog.set_response_enabled("save", False)
        self.dialog.set_close_response("cancel")
        self.dialog.connect("response", lambda _d, response: self._answer(response))
        # Captures keys before the buttons do; Tab, Enter and Escape alone still reach them.
        keyboard = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        keyboard.connect(
            "key-pressed", lambda _c, k, code, _s: self.press(Gdk.keyval_name(k), code)
        )
        keyboard.connect("key-released", lambda _c, _k, code, _s: self.release(code))
        self.dialog.add_controller(keyboard)

    def present(self, parent):
        self.parent = parent
        # A release that went to another window, after Alt+Tab, would keep a key held forever.
        self.watch = parent.connect("notify::is-active", lambda *_: self.forget())
        self.dialog.present(parent)

    def forget(self):
        self.held.clear()
        self.pressed.clear()
        self.navigating = False

    def press(self, name, code):
        if name is None:
            return True
        if name in NAVIGATION and all(self.pressed[c].startswith("Shift") for c in self.held):
            # These keys move between the buttons; the round they were in records nothing.
            self.navigating = bool(self.held)
            return False
        if not self.held:
            self.pressed.clear()
        self.held.add(code)
        self.pressed.setdefault(code, name)
        return True

    def release(self, code):
        if code not in self.held:
            return
        self.held.discard(code)
        if self.held:
            return
        if self.navigating:
            self.navigating = False
            return
        names = list(self.pressed.values())
        chord = keys.from_pressed(names)
        error, warning = keys.problem(chord, self.taken)
        if not error and not _modifiers_first(names):
            error = keys.MODIFIERS_FIRST
        self.value = None if error else keys.value(chord)
        self.shown.set_label(keys.label(keys.value(chord)) if chord else "")
        # gettext answers the empty string with the catalog header.
        self.note.set_label(_(error or warning) if error or warning else "")
        if error:
            self.note.add_css_class("error")
        else:
            self.note.remove_css_class("error")
        self.dialog.set_response_enabled("save", self.value is not None)

    def _answer(self, response):
        if self.watch is not None:
            self.parent.disconnect(self.watch)
            self.watch = None
        if response == "save" and self.value is not None:
            self.on_save(self.value)
        else:
            self.on_cancel()


def _modifiers_first(names):
    """The engine matches a key with the modifiers held at its press, and Shift changes its name."""
    others = [i for i, n in enumerate(names) if n not in keys.MODIFIER_KEYS]
    return not others or all(i < others[0] for i, n in enumerate(names) if n in keys.MODIFIER_KEYS)


def preferences_group(title=None, description=None):
    group = Adw.PreferencesGroup()
    if title:
        group.set_title(_(title))
    if description:
        group.set_description(description)
    return group


SCOPE_LABELS = {
    "Both": N_("Both"),
    "Vietnamese": N_("Typing Vietnamese"),
    "English": N_("Typing English"),
}


def scope_hint(values):
    # Those who keep macros off while Vietnamese is off still get the ones set to English.
    if values.get("EnableMacroInOffMode") == "False":
        return _("On this install “Both” expands only while typing Vietnamese.")
    return _("“Typing English” is while Vietnamese is turned off.")


class MacroPage:
    """The macro switches and the list, which saves on every add, edit and removal."""

    def __init__(self, store, rows, on_list_change, files, page, chat=None, open_templates=None):
        """page holds the macros after what it already has; chat, a group, comes before the editor.
        open_templates() shows the page for texts of several lines and returns it."""
        self.store = store
        self.on_list_change = on_list_change
        self.open_templates = open_templates
        # The text typed before the box showed a macro of several lines, which it cannot edit.
        self._set_aside = None
        # Set while the page itself changes the text box.
        self._filling = False
        self.on_export, self.on_import, self.on_take = files
        self.page = page
        group = preferences_group(options.MACROS_GROUP)
        for key in options.MACRO_SWITCHES + ["TimeFormat", "DateFormat"]:
            group.add(rows.build(key))
        self.page.add(group)
        if chat is not None:
            self.page.add(chat)
        # The files come first: below a long list they would be out of reach.
        self.page.add(self._files())
        self.page.add(self._editor())
        self.page.add(self._list())

    def _files(self):
        group = preferences_group(N_("Macro Files"))
        self.file_row = Adw.ActionRow(
            title=_("Bring or take your macros"), subtitle=_(macro_file.HINT), use_markup=False
        )
        for label, tooltip, run in (
            (_("Save…"), _("Save to a file…"), lambda: self.on_export()),
            (_("Add…"), _("Add from a file…"), lambda: self.on_import()),
        ):
            button = Gtk.Button(label=label, valign=Gtk.Align.CENTER, tooltip_text=tooltip)
            button.connect("clicked", lambda _b, run=run: run())
            self.file_row.add_suffix(button)
        group.add(self.file_row)
        # What to check after adding a file; the toast has room for Undo only.
        self.details_row = Adw.ActionRow(use_markup=False, visible=False)
        self.use_file_button = Gtk.Button(
            label=_("Use the File's Text"), valign=Gtk.Align.CENTER, visible=False
        )
        self.use_file_button.connect("clicked", lambda _b: self.on_take(self.differing))
        self.details_row.add_suffix(self.use_file_button)
        group.add(self.details_row)
        self.differing = []
        return group

    def show_details(self, text="", differing=()):
        self.differing = list(differing)
        self.details_row.set_title(text)
        self.details_row.set_visible(bool(text))
        self.use_file_button.set_visible(bool(self.differing))

    def _editor(self):
        group = preferences_group(N_("Your macros"))
        self.key_row = Adw.EntryRow(title=_("Abbreviation (e.g. kg)"))
        self.key_note = note_row()
        self.value_row = Adw.EntryRow(title=_("Full text (e.g. khô gà)"))
        self.value_row.add_css_class("typed")
        self._scope_is_of_row = False
        self.scope_row = Adw.ComboRow(
            title=_("Use when"),
            subtitle=scope_hint(self.store.values),
            model=Gtk.StringList.new([_(SCOPE_LABELS[scope]) for scope in stored.SCOPES]),
        )
        self.add_button = Gtk.Button(label=_("Add"), valign=Gtk.Align.CENTER)
        self.add_button.add_css_class("suggested-action")
        self.add_button.connect("clicked", lambda _b: self._add())
        self.scope_row.add_suffix(self.add_button)
        self.key_row.connect("changed", lambda _r: self._show_scope_of_key())
        for row in (self.key_row, self.value_row):
            row.connect("changed", lambda _r: self._on_typed())
            row.connect("entry-activated", lambda _r: self._add())
        self.templates_row = Adw.ActionRow(
            title=_(macro_templates.OPEN).rstrip("…"),
            subtitle=_(macro_templates.OPEN_HINT),
            activatable=True,
            use_markup=False,
        )
        self.templates_row.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
        self.templates_row.connect("activated", lambda _r: self.open_templates().open_first())
        for row in (
            self.key_row,
            self.key_note,
            self.value_row,
            self.scope_row,
            self.templates_row,
        ):
            group.add(row)
        self._check()
        return group

    def _list(self):
        group = preferences_group()
        self.search = Gtk.SearchEntry(placeholder_text=_("Search macros..."))
        self.search.connect("search-changed", lambda _s: self._filter())
        group.set_header_suffix(self.search)
        # The user's own entries are not settings to find.
        self.list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        self.list.searchable = False
        self.list.add_css_class("boxed-list")
        self.empty = Gtk.Label(margin_top=12, margin_bottom=12)
        self.list.set_placeholder(self.empty)
        self.list.set_filter_func(self._matches)
        group.add(self.list)
        return group

    def _show_scope_of_key(self):
        """Shows the scope of the macro whose key is typed, so Update keeps it unless it is changed."""
        key = self.key_row.get_text()
        key = self._template_key(key) or key
        exists = any(k == key for k, _v in self.store.macros)
        if exists:
            self.scope_row.set_selected(stored.SCOPES.index(self.store.scope_of(key)))
        elif self._scope_is_of_row:
            self.scope_row.set_selected(0)
        # A scope picked for a new key stays while that key is corrected.
        self._scope_is_of_row = exists

    def _template_key(self, key):
        """The key of the macro of several lines that key stands for, as the engine ignores case."""
        texts = dict(self.store.macros)
        if key not in texts:
            key = next((k for k in texts if k.lower() == key.lower()), None)
        return key if key is not None and macro_templates.has_lines(texts[key]) else None

    def _on_typed(self):
        if self._filling:
            return
        text = self.value_row.get_text()
        if macro_templates.has_lines(text) and self._set_aside is None:
            self._take_lines(macro_templates.clean(text))
        else:
            self._check()

    def _take_lines(self, text):
        """Takes a pasted text of several lines to the page that has room for it."""
        if not macro_templates.has_lines(text):
            # Not while the entry is still putting the paste in.
            GLib.idle_add(self.value_row.set_text, text)
            return
        self._filling = True
        key = self.key_row.get_text().strip()
        scope = stored.SCOPES[self.scope_row.get_selected()]

        def move():
            self._clear_editor()
            page = self.open_templates()
            if page.templates.find(key) is None:
                page.open_new(key, text, scope)
            else:
                page.open_key(key, text, scope)

        GLib.idle_add(move)

    def _clear_editor(self):
        # A text of several lines is still there when the key goes, and must not move twice.
        self._filling = True
        self.key_row.set_text("")
        self.value_row.set_text("")
        self.value_row.set_editable(True)
        self._set_aside = None
        self._filling = False
        self.scope_row.set_selected(0)
        self._check()

    def _show_lines(self, template):
        """Shows the first line of a macro of several lines without letting one line replace it."""
        if template is not None:
            if self._set_aside is None:
                self._set_aside = self.value_row.get_text()
            shown = macro_templates.summary(dict(self.store.macros)[template])
        elif self._set_aside is not None:
            shown, self._set_aside = self._set_aside, None
        else:
            return
        self.value_row.set_editable(template is None)
        self._filling = True
        self.value_row.set_text(shown)
        self._filling = False

    def _check(self):
        key = self.key_row.get_text()
        template = self._template_key(key)
        self._show_lines(template)
        bad = bool(key) and not options.valid_macro_key(key)
        show_refusal(self.key_row, self.key_note, _(options.INVALID_MACRO_KEY) if bad else "")
        if template is not None:
            self.add_button.set_label(_("Edit template…"))
            self.add_button.set_sensitive(True)
            return
        exists = any(k == key for k, _v in self.store.macros)
        self.add_button.set_label(_("Update") if exists else _("Add"))
        self.add_button.set_sensitive(bool(key) and not bad and bool(self.value_row.get_text()))

    def _add(self):
        if not self.add_button.get_sensitive():
            return
        key, value = self.key_row.get_text(), self.value_row.get_text()
        template = self._template_key(key)
        if template is not None:
            scope = stored.SCOPES[self.scope_row.get_selected()]
            self._open_template(template, scope)
            return
        macros = list(self.store.macros)
        index = next((i for i, (k, _v) in enumerate(macros) if k == key), None)
        if index is None:
            macros.append((key, value))
        else:
            macros[index] = (key, value)
        scopes = {
            **self.store.macro_scopes,
            key: stored.SCOPES[self.scope_row.get_selected()],
        }
        if self.on_list_change(macros, key, scopes):
            self._clear_editor()
            self.key_row.grab_focus()

    def _remove(self, key):
        self.on_list_change([(k, v) for k, v in self.store.macros if k != key], key)

    def _open_template(self, key, scope=None):
        # The text typed before the key turned out to be a template's is not saved anywhere.
        typed = self._set_aside
        self._clear_editor()
        if typed:
            self.value_row.set_text(typed)
        # A scope not picked here must not undo one picked there and not saved yet.
        self.open_templates().open_key(
            key, scope=scope if scope != self.store.scope_of(key) else None
        )

    def _edit(self, key, value):
        if macro_templates.has_lines(value):
            self._open_template(key)
            return
        self.key_row.set_text(key)
        self.value_row.set_text(value)
        # A key that was already typed sends no change.
        self._show_scope_of_key()
        self.value_row.grab_focus()

    def _matches(self, row):
        needle = self.search.get_text().casefold()
        return not needle or needle in row.macro[0].casefold() or needle in row.macro[1].casefold()

    def _filter(self):
        self.empty.set_label(_("No macros found.") if self.store.macros else _("No macros yet."))
        self.list.invalidate_filter()

    def refresh(self):
        clear_list(self.list)
        for key, value in self.store.macros:
            self.list.append(self._macro_row(key, value))
        self.scope_row.set_subtitle(scope_hint(self.store.values))
        self._filter()
        self._check()

    def _macro_row(self, key, value):
        row = Adw.ActionRow(use_markup=False, activatable=True)
        row.set_title(key)
        scope = self.store.scope_of(key)
        limited = scope != stored.SCOPES[0]
        text = macro_templates.summary(value)
        row.set_subtitle(f"{text} · {_(SCOPE_LABELS[scope])}" if limited else text)
        row.macro = (key, value)
        row.connect("activated", lambda _r: self._edit(key, value))
        remove = Gtk.Button(
            icon_name="user-trash-symbolic", valign=Gtk.Align.CENTER, tooltip_text=_("Remove")
        )
        remove.add_css_class("flat")
        remove.connect("clicked", lambda _b: self._remove(key))
        row.add_suffix(remove)
        return row


class DictionaryPage:
    """The custom dictionary switch and its word list, saved on every add and removal."""

    # Thousands of rows make GTK slow, so the list shows search results only.
    SHOWN = 100

    def __init__(self, store, rows, on_list_change):
        self.store = store
        self.on_list_change = on_list_change
        self.page = Adw.PreferencesPage(
            title=_("Dictionary"), icon_name="accessories-dictionary-symbolic"
        )
        group = preferences_group()
        self.status = status_row()
        group.add(self.status)
        self.switch = rows.build("EnableDictionary")
        group.add(self.switch)
        self.page.add(group)
        self.editor = preferences_group()
        self.word_row = Adw.EntryRow(title=_("Word (e.g. ngoãy)"))
        self.word_row.add_css_class("typed")
        self.add_button = Gtk.Button(label=_("Add"), valign=Gtk.Align.CENTER)
        self.add_button.add_css_class("suggested-action")
        self.add_button.connect("clicked", lambda _b: self._add())
        self.word_row.add_suffix(self.add_button)
        self.word_row.connect("changed", lambda _r: self._check())
        self.word_row.connect("entry-activated", lambda _r: self._add())
        self.editor.add(self.word_row)
        self.word_note = note_row()
        self.editor.add(self.word_note)
        self.page.add(self.editor)
        self.page.add(self._list())
        self.switch.connect("notify::active", lambda _r, _p: self._enable())

    def _list(self):
        self.list_group = preferences_group()
        self.search = Gtk.SearchEntry(placeholder_text=_("Search words..."))
        self.search.connect("search-changed", lambda _s: self._show())
        self.list_group.set_header_suffix(self.search)
        self.list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        self.list.searchable = False
        self.list.add_css_class("boxed-list")
        self.list_group.add(self.list)
        return self.list_group

    def _check(self):
        word = self.word_row.get_text().strip()
        bad = any(c.isspace() for c in word)
        listed = word in self.store.words
        show_refusal(
            self.word_row,
            self.word_note,
            _("One word, without spaces.") if bad else "",
            _("This word is already in the dictionary.") if listed else "",
        )
        self.add_button.set_sensitive(bool(word) and not bad and not listed)

    def _add(self):
        if not self.add_button.get_sensitive():
            return
        word = self.word_row.get_text().strip()
        if self.on_list_change(self.store.words + [word]):
            self.word_row.set_text("")
            self.search.set_text(word)
            self._show()  # The search entry reports the change only after a delay.

    def _remove(self, word):
        self.on_list_change([w for w in self.store.words if w != word])

    def _enable(self):
        on = self.switch.get_active()
        self.editor.set_sensitive(on)
        self.list_group.set_sensitive(on)

    def _show(self):
        self.list.remove_all()
        needle = self.search.get_text().strip().casefold()
        if not needle:
            count = len(self.store.words)
            text = _("{} words. Search to see them.").format(count) if count else _("No words yet.")
            self.list_group.set_description(text)
            return
        found = [w for w in self.store.words if needle in w.casefold()]
        for word in found[: self.SHOWN]:
            self.list.append(self._word_row(word))
        if not found:
            text = _("No words found.")
        elif len(found) > self.SHOWN:
            text = _("Showing {} of {} words found.").format(self.SHOWN, len(found))
        else:
            text = None
        self.list_group.set_description(text)

    def refresh(self):
        self._show()
        self._check()
        self._enable()
        self.refresh_status()

    def refresh_status(self):
        show_status(self.status, page_status.dictionary_line(self.store.values.get))

    def _word_row(self, word):
        row = Adw.ActionRow(use_markup=False, title=word)
        remove = Gtk.Button(
            icon_name="user-trash-symbolic", valign=Gtk.Align.CENTER, tooltip_text=_("Remove")
        )
        remove.add_css_class("flat")
        remove.connect("clicked", lambda _b: self._remove(word))
        row.add_suffix(remove)
        return row


class KeymapPage:
    """The custom keymap switch, its presets and the key list, saved on every change."""

    def __init__(self, store, rows, on_list_change):
        self.store = store
        self.on_list_change = on_list_change
        self.page = Adw.PreferencesPage(
            title=_("Keymap"), icon_name="preferences-desktop-keyboard-symbolic"
        )
        group = preferences_group()
        self.status = status_row()
        group.add(self.status)
        group.add(rows.build("EnableCustomKeymap"))
        self.preset = Adw.ComboRow(title=_("Original Input Method:").rstrip(":"), use_markup=False)
        self.preset.set_model(Gtk.StringList.new([_(name) for name, _keys in keymap.PRESETS]))
        apply = Gtk.Button(label=_("Apply Preset"), valign=Gtk.Align.CENTER)
        apply.connect("clicked", lambda _b: self.apply_preset())
        self.preset.add_suffix(apply)
        group.add(self.preset)
        self.page.add(group)
        self.page.add(self._editor())
        self.page.add(self._list())

    def _editor(self):
        self.editor = preferences_group()
        self.key_row = Adw.EntryRow(title=_("Key (Example: s)"))
        self.key_row.add_css_class("typed")
        self.add_button = Gtk.Button(label=_("Add"), valign=Gtk.Align.CENTER)
        self.add_button.add_css_class("suggested-action")
        self.add_button.connect("clicked", lambda _b: self._add())
        self.key_row.add_suffix(self.add_button)
        self.key_row.connect("changed", lambda _r: self._check())
        self.key_row.connect("entry-activated", lambda _r: self._add())
        self.editor.add(self.key_row)
        self.key_note = note_row()
        self.editor.add(self.key_note)
        self.action = Adw.ComboRow(title=_("Action"), use_markup=False)
        self.action.set_model(Gtk.StringList.new([_(label) for _code, label in keymap.ACTIONS]))
        self.action.connect("notify::selected", lambda _r, _p: self._check())
        self.editor.add(self.action)
        return self.editor

    def _list(self):
        group = preferences_group()
        self.search = Gtk.SearchEntry(placeholder_text=_("Search keys..."))
        self.search.connect("search-changed", lambda _s: self._filter())
        group.set_header_suffix(self.search)
        self.list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        self.list.searchable = False
        self.list.add_css_class("boxed-list")
        self.empty = Gtk.Label(margin_top=12, margin_bottom=12)
        self.list.set_placeholder(self.empty)
        self.list.set_filter_func(self._matches)
        group.add(self.list)
        return group

    def _show_scope_of_key(self):
        """Shows the scope of the macro whose key is typed, so Update keeps it unless it is changed."""
        key = self.key_row.get_text()
        exists = any(k == key for k, _v in self.store.macros)
        if exists:
            self.scope_row.set_selected(stored.SCOPES.index(self.store.scope_of(key)))
        elif self._scope_is_of_row:
            self.scope_row.set_selected(0)
        # A scope picked for a new key stays while that key is corrected.
        self._scope_is_of_row = exists

    def _check(self):
        key = self.key_row.get_text()
        bad = bool(key) and not keymap.valid_key(key)
        error = _("A key is one character, not a space.") if bad else ""
        show_refusal(self.key_row, self.key_note, error)
        action = next((v for k, v in self.store.keymap if k == key), None) if key else None
        # Adding a key that is already listed replaces its action instead of adding it twice.
        self.editor.set_description(
            _("{key} already does “{action}”; Update replaces it.").format(
                key=GLib.markup_escape_text(key),
                action=GLib.markup_escape_text(_(keymap.action_label(action))),
            )
            if action is not None
            else None
        )
        self.add_button.set_label(_("Update") if action is not None else _("Add"))
        chosen = self.action.get_selected() < len(keymap.ACTION_CODES)
        self.add_button.set_sensitive(bool(key) and not bad and chosen)

    def _add(self):
        selected = self.action.get_selected()
        if not self.add_button.get_sensitive() or selected >= len(keymap.ACTION_CODES):
            return
        key = self.key_row.get_text()
        action = keymap.ACTION_CODES[selected]
        entries = list(self.store.keymap)
        index = next((i for i, (k, _v) in enumerate(entries) if k == key), None)
        if index is None:
            entries.append((key, action))
        else:
            entries[index] = (key, action)
        if self.on_list_change(entries):
            self.key_row.set_text("")
            self.key_row.grab_focus()

    def _remove(self, key):
        self.on_list_change([(k, v) for k, v in self.store.keymap if k != key])

    def _edit(self, key, action):
        self.key_row.set_text(key)
        self._drop_unknown_action()
        if action in keymap.ACTION_CODES:
            self.action.set_selected(keymap.ACTION_CODES.index(action))
        else:
            # ComboRow cannot show no choice; an action this window does not know is shown as
            # is and must be replaced by a listed one before Update, so it is not lost unseen.
            self.action.get_model().append(action)
            self.action.set_selected(len(keymap.ACTION_CODES))
        self.action.grab_focus()

    def _drop_unknown_action(self):
        actions = self.action.get_model()
        if actions.get_n_items() > len(keymap.ACTION_CODES):
            if self.action.get_selected() >= len(keymap.ACTION_CODES):
                self.action.set_selected(0)
            actions.remove(len(keymap.ACTION_CODES))

    def apply_preset(self):
        # The toast offers to undo, so replacing the list needs no confirmation.
        self.on_list_change(list(keymap.PRESETS[self.preset.get_selected()][1]))

    def _matches(self, row):
        needle = self.search.get_text().casefold()
        key = row.entry[0]
        return not needle or needle in key.casefold() or needle in row.get_subtitle().casefold()

    def _filter(self):
        self.empty.set_label(_("No keys found.") if self.store.keymap else _("No keys yet."))
        self.list.invalidate_filter()

    def refresh(self):
        clear_list(self.list)
        for key, action in self.store.keymap:
            self.list.append(self._key_row(key, action))
        self._filter()
        self._drop_unknown_action()
        self._check()
        self.refresh_status()

    def refresh_status(self):
        show_status(self.status, page_status.keymap_line(self.store.values.get))

    def _key_row(self, key, action):
        row = Adw.ActionRow(use_markup=False, activatable=True)
        row.set_title(key)
        row.set_subtitle(_(keymap.action_label(action)))
        row.entry = (key, action)
        row.connect("activated", lambda _r: self._edit(key, action))
        remove = Gtk.Button(
            icon_name="user-trash-symbolic", valign=Gtk.Align.CENTER, tooltip_text=_("Remove")
        )
        remove.add_css_class("flat")
        remove.connect("clicked", lambda _b: self._remove(key))
        row.add_suffix(remove)
        return row


FCITX5_ONLY = [
    N_("Cứu dấu on selected text in every app"),
    N_("Converting selected text in LibreOffice"),
]
FULL_EDITION_URL = "https://github.com/ngosen/ngosen"
# The window only hands the command over: the installer needs a terminal for sudo.
FULL_EDITION_COMMAND = (
    "curl -fsSL https://raw.githubusercontent.com/ngosen/ngosen/main/install.sh | bash"
)
PROJECT_URL = "https://github.com/ngosen/ibus-ngosen"
# The name and its link stay on one line: it is the only place this project may name it.
FORK = ("fcitx5-lotus", "https://github.com/LotusInputMethod/fcitx5-lotus")
VMK = ("VMK", "https://github.com/thanhpy2009/VMK")
FEATURE_REQUEST_URL = PROJECT_URL + "/issues/new?template=feature_request.yml"
LOGO = "io.github.ngosen.IBusNgoSen"


def _centered(text, *css, markup=False):
    label = Gtk.Label(wrap=True, justify=Gtk.Justification.CENTER, max_width_chars=50)
    if markup:
        label.set_markup(text)
    else:
        label.set_text(text)
    for name in css:
        label.add_css_class(name)
    return label


def about_page(version, *groups):
    """The About entry of the sidebar, laid out as in the fcitx5 edition; groups follow it."""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
    box.append(Gtk.Image(icon_name=LOGO, pixel_size=80))
    box.append(_centered("Ngó Sen", "wordmark"))
    box.append(_centered(_("Version {}").format(version), "dim-label"))
    box.append(_centered(_("Vietnamese input method for IBus")))
    link = GLib.markup_escape_text(PROJECT_URL)
    box.append(_centered(f'<a href="{link}">{link}</a>', markup=True))
    request = Gtk.Button(label=_("Request Feature"), css_classes=["pill"], halign=Gtk.Align.CENTER)
    request.connect(
        "clicked",
        lambda b: Gtk.UriLauncher(uri=FEATURE_REQUEST_URL).launch(b.get_root(), None, None, None),
    )
    box.append(request)
    box.append(Gtk.Separator())
    box.append(_centered(_("Developed by Nguyen Phi")))
    credit = _("Based on the code of {fork} and {vmk}.").format(
        fork=f'<a href="{FORK[1]}">{FORK[0]}</a>', vmk=f'<a href="{VMK[1]}">{VMK[0]}</a>'
    )
    box.append(_centered(credit, "dim-label", markup=True))
    box.append(Gtk.Separator())
    box.append(_centered(_("Licensed under the GNU General Public License v3.0"), "dim-label"))
    group = Adw.PreferencesGroup()
    group.add(box)
    page = Adw.PreferencesPage(title=_("About"), icon_name="help-about-symbolic")
    page.add(group)
    for extra in groups:
        page.add(extra)
    return page


def teencode_hint(menu_key, shown):
    """How to turn teencode on for one app (ModeMenuKey, ShowModeTeencode)."""
    entries = (menu_key or "").split()
    if not entries or shown != "True":
        return _(
            "To use teencode, set a mode menu key and turn on “Show teencode” on the Advanced page."
        )
    return _(
        "Teencode keeps words like zậy, đag and nhữg instead of restoring the keys typed. In the"
        " app you are typing in, press {menu} then t to turn it on or off for that app."
    ).format(menu=keys.label(entries[0]))


class TeencodeGroup:
    """The apps where teencode is on, added to holder; on_off(app) turns it off in one of them."""

    def __init__(self, store, on_off, holder):
        self.store = store
        self.on_off = on_off
        self.box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=6,
            margin_top=12,
            margin_bottom=12,
            margin_start=12,
            margin_end=12,
        )
        self.hint = Gtk.Label(wrap=True, xalign=0, css_classes=["dim-label"])
        self.box.append(self.hint)
        self.apps = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
        self.box.append(self.apps)
        # App names are the user's own entries, not settings to find.
        self.box.searchable = False
        holder.add(self.box)
        # A folded group wraps it in a row of its list, which would light up as if it did something.
        wrapper = self.box.get_parent()
        if isinstance(wrapper, Gtk.ListBoxRow):
            wrapper.set_activatable(False)
        self.refresh()

    def refresh(self):
        values = self.store.values
        self.hint.set_label(
            teencode_hint(values.get("ModeMenuKey", ""), values.get("ShowModeTeencode", "True"))
        )
        self.apps.remove_all()
        for app in self.store.teencode_apps:
            row = Adw.ActionRow(title=app, use_markup=False)
            button = Gtk.Button(label=_("Turn off"), valign=Gtk.Align.CENTER)
            button.update_property(
                [Gtk.AccessibleProperty.LABEL], [_("Turn teencode off in {}").format(app)]
            )
            button.connect("clicked", lambda _b, app=app: self.on_off(app))
            row.add_suffix(button)
            self.apps.append(row)
        if not self.store.teencode_apps:
            empty = Adw.ActionRow(title=_("Not on in any app."), css_classes=["dim-label"])
            empty.set_activatable(False)
            self.apps.append(empty)


def fcitx5_group(show_toast, back_up):
    group = preferences_group(
        N_("In the fcitx5 edition"),
        _("Ngó Sen for fcitx5 also has these. It runs on fcitx5 instead of IBus."),
    )
    for text in FCITX5_ONLY:
        group.add(Adw.ActionRow(title=_(text), use_markup=False))
    switch = Adw.ActionRow(
        title=_("Switch to the fcitx5 edition"),
        subtitle=_("Shows the install command to copy."),
        activatable=True,
    )
    switch.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
    switch.connect("activated", lambda r: show_switch_dialog(r.get_root(), show_toast, back_up))
    group.add(switch)
    group.add(
        _link_row(
            _("Ngó Sen full edition"), _("Runs on fcitx5 and has all of these."), FULL_EDITION_URL
        )
    )
    return group


def show_switch_dialog(parent, show_toast, back_up=None):
    dialog = Adw.AlertDialog(
        heading=_("Switch to the fcitx5 edition"),
        body=_(
            "Run this command in a terminal, then log out and back in. On Debian, Ubuntu and "
            "Fedora it replaces this edition. On openSUSE and Arch, copy the command, remove "
            "ibus-ngosen (or ibus-ngosen-bin, the prebuilt AUR package), then run it; this window "
            "goes with the package."
        )
        + "\n\n"
        + _(
            "Settings made here are not copied over. Back them up, then restore the file in the "
            "fcitx5 edition."
        ),
    )
    command = Gtk.Label(label=FULL_EDITION_COMMAND, selectable=True, wrap=True, xalign=0)
    command.set_wrap_mode(Pango.WrapMode.CHAR)
    # A hyphen at the break would read as part of the command.
    attributes = Pango.AttrList()
    attributes.insert(Pango.attr_insert_hyphens_new(False))
    command.set_attributes(attributes)
    command.add_css_class("monospace")
    dialog.set_extra_child(command)
    dialog.add_response("close", _("Close"))
    if back_up is not None:
        dialog.add_response("backup", _("Back Up First…"))
    dialog.add_response("copy", _("Copy command"))
    dialog.set_response_appearance("copy", Adw.ResponseAppearance.SUGGESTED)
    dialog.set_default_response("copy")
    dialog.set_close_response("close")
    dialog.connect(
        "response", lambda d, response: _switch_response(d, response, show_toast, back_up)
    )
    dialog.present(parent)
    return dialog


def _switch_response(dialog, response, show_toast, back_up):
    if response == "backup":
        back_up()
        return
    if response != "copy":
        return
    dialog.get_clipboard().set(FULL_EDITION_COMMAND)
    show_toast(Adw.Toast(title=_("Command copied.")))


def _link_row(title, subtitle, url):
    row = Adw.ActionRow(title=title, activatable=True)
    if subtitle:
        row.set_subtitle(subtitle)
    row.add_suffix(Gtk.Image(icon_name="adw-external-link-symbolic"))
    row.connect(
        "activated", lambda r: Gtk.UriLauncher(uri=url).launch(r.get_root(), None, None, None)
    )
    return row
