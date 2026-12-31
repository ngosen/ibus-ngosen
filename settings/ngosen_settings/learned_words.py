# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The new words Đoán dấu learned, the user's own words, and a file of both, on the Learned words
page."""

from gi.repository import Adw, Gtk

from . import learned
from .i18n import _

# More rows than this make the page slow to draw; the search finds the rest.
MOST_SHOWN = 300


def _without_auto_capitals(entry):
    """Asks the input method to leave the case as typed, so a word gemini is not saved as Gemini."""
    # Qt WebEngine sends lower case alone for any text box, so Ngó Sen wants the second hint too.
    entry.get_delegate().set_input_hints(Gtk.InputHints.LOWERCASE | Gtk.InputHints.NO_SPELLCHECK)


def _button(label, name, clicked):
    button = Gtk.Button(label=label, valign=Gtk.Align.CENTER)
    button.update_property([Gtk.AccessibleProperty.LABEL], [name])
    button.connect("clicked", lambda _b: clicked())
    return button


class LearnedWords:
    """Adds the new words, the user's own and the file to a group each; show_message(text) shows
    a toast. choose_export() and choose_import() ask for a file, then call export_to or
    import_from."""

    def __init__(self, ask, groups, show_message, choose_export, choose_import):
        group, mine_group, file_group = groups
        self.show_message = show_message
        self.new_words = learned.NewWords(ask)
        self.learned = learned.Learned(ask)
        self.mine = learned.MyWords(ask)
        self.entries = None
        self.word_rows = []
        self.phrase_rows = []
        self.phrases = None
        self.list = Adw.ExpanderRow(title=_("New words it learned"), use_markup=False)
        # The user's own words are not settings to find.
        self.list.searchable = False
        self.search = Adw.EntryRow(title=_("Find a word"))
        _without_auto_capitals(self.search)
        self.search.connect("changed", lambda _e: self._fill())
        self.list.add_row(self.search)
        group.add(self.list)
        self.mine_list = Adw.ExpanderRow(
            title=_("Your words"),
            subtitle=_("Đoán dấu knows them, and they never fade."),
            use_markup=False,
        )
        self.mine_list.searchable = False
        self.phrase = Adw.EntryRow(title=_("Add a word or phrase"), show_apply_button=True)
        self.phrase.add_css_class("typed")
        _without_auto_capitals(self.phrase)
        self.phrase.connect("apply", lambda _e: self.add())
        self.phrase.connect("entry-activated", lambda _e: self.add())
        self.mine_list.add_row(self.phrase)
        mine_group.add(self.mine_list)
        self.file_row = Adw.ActionRow(
            title=_("File of what it learned"),
            subtitle=_("It can show sentences you typed."),
            use_markup=False,
        )
        self.file_row.add_suffix(
            _button(_("Save…"), _("Save what Đoán dấu learned to a file"), choose_export)
        )
        self.file_row.add_suffix(
            _button(_("Add…"), _("Add learned words from a file"), choose_import)
        )
        file_group.add(self.file_row)

    def refresh(self):
        entries, why = self.new_words.entries()
        if why:
            self.list.set_subtitle(why)
        elif entries:
            self.list.set_subtitle(_("New words learned: {}.").format(len(entries)))
        else:
            self.list.set_subtitle(_("No new words learned yet."))
        self.list.set_enable_expansion(bool(entries))
        if entries != self.entries:
            self.entries = entries
            self._fill()
        self._fill_mine()

    def _fill(self):
        for row in self.word_rows:
            self.list.remove(row)
        wanted = self.search.get_text().strip().casefold()
        shown = [(w, c) for w, c in self.entries or [] if wanted in w.casefold()]
        self.word_rows = [self._word_row(w, c) for w, c in shown[:MOST_SHOWN]]
        for row in self.word_rows:
            self.list.add_row(row)

    def _word_row(self, word, count):
        row = Adw.ActionRow(
            title=word, subtitle=_("Learned {} times").format(count), use_markup=False
        )
        row.add_suffix(_button(_("Forget"), _("Forget {}").format(word), lambda: self.forget(word)))
        return row

    def forget(self, word):
        _done, line = self.new_words.forget(word)
        self.show_message(line)
        self.refresh()

    def _fill_mine(self):
        phrases, why = self.mine.phrases()
        if why:
            self.show_message(why)
        if phrases == self.phrases:
            return
        self.phrases = phrases
        for row in self.phrase_rows:
            self.mine_list.remove(row)
        self.phrase_rows = [self._phrase_row(p) for p in phrases or []]
        for row in self.phrase_rows:
            self.mine_list.add_row(row)

    def _phrase_row(self, phrase):
        row = Adw.ActionRow(title=phrase, use_markup=False)
        row.add_suffix(
            _button(_("Remove"), _("Remove {}").format(phrase), lambda: self.remove(phrase))
        )
        return row

    def add(self):
        done, line = self.mine.add(self.phrase.get_text())
        self.show_message(line)
        if done:
            self.phrase.set_text("")
        self.refresh()

    def remove(self, phrase):
        _done, line = self.mine.remove(phrase)
        self.show_message(line)
        self.refresh()

    def export_to(self, path):
        _done, line = self.learned.export(path)
        self.show_message(line)

    def import_from(self, path):
        try:
            data = learned.load(path)
        except (OSError, ValueError) as e:
            self.show_message(
                _("Could not open the file: {}").format(getattr(e, "strerror", None) or e)
            )
            return
        _done, line = self.learned.take_in(data)
        self.show_message(line)
        self.refresh()
