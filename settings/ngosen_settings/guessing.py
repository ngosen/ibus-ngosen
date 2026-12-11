# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The Word guessing page: Đoán dấu, what it learned, and the apps with word suggestions."""

from gi.repository import Adw, Gtk

from . import keys, learned, options
from .i18n import _
from .learned_words import LearnedWords
from .pages import preferences_group


def suggest_hint(menu_key, suggest_key):
    """How to turn word suggestions on for one app, with the keys the user set (ModeMenuKey,
    ShortcutSuggest)."""
    entries = (menu_key or "").split()
    if not entries or not suggest_key:
        return _(
            "Set a mode menu key and a word suggestions key on the Keys page to turn word"
            " suggestions on."
        )
    return _(
        "With Đoán dấu on, a small list under the cursor shows words the word being typed may"
        " become. The ; key takes the first, Tab the second. In the app you are typing in,"
        " press {menu} then {key} to turn it on or off for that app."
    ).format(menu=keys.label(entries[0]), key=suggest_key)


class GuessingPage:
    """show_message(text) shows a toast; on_suggest_off(app) turns word suggestions off in app;
    file_actions holds the functions that ask for a file of learned words to save or add."""

    def __init__(self, store, rows, ask, show_message, on_suggest_off, file_actions):
        self.store = store
        self.ask = ask
        self.show_message = show_message
        self.on_suggest_off = on_suggest_off
        self.file_actions = file_actions
        self.learned = learned.Learned(ask)
        self.corrections = learned.Corrections(ask)
        self.correction_entries = None
        self.correction_rows = []
        self.page = Adw.PreferencesPage(
            title=_("Word guessing"), icon_name="object-select-symbolic"
        )
        notes = preferences_group()
        notes.searchable = False
        self.table_note = Adw.ActionRow(
            title=_("The guessing table is not installed, so Đoán dấu cannot add marks yet."),
            use_markup=False,
            visible=False,
            css_classes=["warning"],
        )
        notes.add(self.table_note)
        self.page.add(notes)
        for title, names in options.GUESSING_GROUPS:
            group = preferences_group(title)
            for key in names:
                group.add(rows.build(key))
            if title == options.LEARNING_GROUP:
                self._add_learned(group)
            elif title == options.SUGGESTIONS_GROUP:
                self._add_suggest_apps(group)
            self.page.add(group)
        # What the engine holds changes as the user types, so it is read each time the page shows.
        self.page.connect("map", lambda _page: self.show_learned())

    def _add_learned(self, group):
        # Not greyed with learning off: what was learned can still be seen and forgotten.
        self.learned_row = Adw.ActionRow(title=_("Learned"), use_markup=False)
        self.view_button = Gtk.Button(label=_("View"), valign=Gtk.Align.CENTER)
        self.view_button.connect("clicked", lambda _b: self.toggle_view())
        forget = Gtk.Button(label=_("Forget all…"), valign=Gtk.Align.CENTER)
        forget.add_css_class("destructive-action")
        forget.connect("clicked", lambda _b: self.confirm_forget())
        self.learned_row.add_suffix(self.view_button)
        self.learned_row.add_suffix(forget)
        group.add(self.learned_row)
        self.learned_text = Gtk.TextView(
            editable=False,
            cursor_visible=False,
            monospace=True,
            top_margin=8,
            bottom_margin=8,
            left_margin=8,
            right_margin=8,
        )
        self.learned_text.update_property(
            [Gtk.AccessibleProperty.LABEL], [_("What Đoán dấu learned")]
        )
        self.learned_view = Gtk.ScrolledWindow(
            child=self.learned_text,
            min_content_height=160,
            max_content_height=320,
            propagate_natural_height=True,
            css_classes=["card"],
            margin_top=12,
            visible=False,
        )
        # The user's own words are not settings to find.
        self.learned_view.searchable = False
        group.add(self.learned_view)
        self.corrections_list = Adw.ExpanderRow(title=_("Words it changes"), use_markup=False)
        self.corrections_list.searchable = False
        group.add(self.corrections_list)
        self.learned_words = LearnedWords(self.ask, group, self.show_message, *self.file_actions)
        how = Adw.ExpanderRow(title=_("How it learns and where it is kept"), use_markup=False)
        for text in learned.how_it_learns():
            label = Gtk.Label(
                label=text, wrap=True, xalign=0, selectable=True, margin_top=8, margin_bottom=8
            )
            label.set_margin_start(12)
            label.set_margin_end(12)
            how.add_row(label)
        group.add(how)

    def _add_suggest_apps(self, group):
        self.suggest_group = group
        self.suggest_hint = Adw.ActionRow(use_markup=False, activatable=False)
        self.suggest_hint.add_css_class("dim-label")
        self.suggest_hint.searchable = False
        group.add(self.suggest_hint)
        self.apps = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
        # App names are the user's own entries, not settings to find.
        self.apps.searchable = False
        self.apps.set_margin_top(12)
        group.add(self.apps)

    def refresh(self):
        values = self.store.values
        self.suggest_hint.set_title(
            suggest_hint(values.get("ModeMenuKey", ""), values.get("ShortcutSuggest", ""))
        )
        self.apps.remove_all()
        for app in self.store.suggest_apps:
            row = Adw.ActionRow(title=app, use_markup=False)
            button = Gtk.Button(label=_("Turn off"), valign=Gtk.Align.CENTER)
            button.update_property(
                [Gtk.AccessibleProperty.LABEL], [_("Turn word suggestions off in {}").format(app)]
            )
            button.connect("clicked", lambda _b, app=app: self.on_suggest_off(app))
            row.add_suffix(button)
            self.apps.append(row)
        if not self.store.suggest_apps:
            empty = Adw.ActionRow(title=_("Not on in any app."), css_classes=["dim-label"])
            empty.set_activatable(False)
            self.apps.append(empty)

    def show_learned(self):
        status = self.learned.status()
        self.learned_row.set_subtitle(status.line)
        self.table_note.set_visible(status.table_missing)
        self._show_corrections()
        self.learned_words.refresh()
        if self.learned_view.get_visible():
            self._fill_view()

    def _show_corrections(self):
        entries, why = self.corrections.entries()
        self.corrections_list.set_subtitle(why or learned.corrections_line(entries))
        self.corrections_list.set_enable_expansion(bool(entries))
        if entries == self.correction_entries:
            return
        self.correction_entries = entries
        for row in self.correction_rows:
            self.corrections_list.remove(row)
        self.correction_rows = [self._correction_row(entry) for entry in entries or []]
        for row in self.correction_rows:
            self.corrections_list.add_row(row)

    def _correction_row(self, entry):
        row = Adw.ActionRow(title=entry.typed, subtitle=entry.meant, use_markup=False)
        button = Gtk.Button(label=_("Stop changing"), valign=Gtk.Align.CENTER)
        button.update_property(
            [Gtk.AccessibleProperty.LABEL], [_("Stop changing {}").format(entry.typed)]
        )
        button.connect("clicked", lambda _b: self.drop_correction(entry.typed))
        row.add_suffix(button)
        return row

    def drop_correction(self, typed):
        _done, line = self.corrections.drop(typed)
        self.show_message(line)
        self._show_corrections()

    def _fill_view(self):
        text, failed = self.learned.view()
        if failed:
            self._hide_view()
            self.show_message(failed)
            return
        self.learned_text.get_buffer().set_text(text)
        self.learned_view.set_visible(True)
        self.view_button.set_label(_("Hide"))

    def _hide_view(self):
        self.learned_view.set_visible(False)
        self.learned_text.get_buffer().set_text("")
        self.view_button.set_label(_("View"))

    def toggle_view(self):
        if self.learned_view.get_visible():
            self._hide_view()
        else:
            self._fill_view()

    def confirm_forget(self):
        dialog = Adw.AlertDialog(
            heading=_("Forget what Đoán dấu learned?"),
            body=_(
                "Đoán dấu will guess from its table alone, as on a new machine, and keep only"
                " your own words. This cannot be undone."
            ),
        )
        dialog.add_response("cancel", _("Cancel"))
        dialog.add_response("forget", _("Forget all"))
        dialog.set_response_appearance("forget", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")
        dialog.connect("response", lambda _d, response: response == "forget" and self.forget())
        dialog.present(self.page.get_root())
        return dialog

    def forget(self):
        _forgot, line = self.learned.forget()
        self.show_message(line)
        self.show_learned()


class ChatShorthandGroup:
    """The chat abbreviations on the Macro page, those the user took back first."""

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
        row = Adw.ActionRow(title=entry.key, subtitle=entry.text, use_markup=False)
        if entry.kept:
            button = Gtk.Button(label=_("Expand again"), valign=Gtk.Align.CENTER)
            button.update_property(
                [Gtk.AccessibleProperty.LABEL], [_("Expand {} again").format(entry.key)]
            )
            button.connect("clicked", lambda _b: self.expand_again(entry.key))
            row.add_suffix(button)
        return row

    def expand_again(self, key):
        _done, line = self.shorthand.expand_again(key)
        self.show_message(line)
        self.show()
