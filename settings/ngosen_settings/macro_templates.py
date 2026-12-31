# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The macros as the page for multi-line texts edits them: one draft per macro, saved when whole."""

from typing import NamedTuple

from . import options
from .i18n import N_, _
from .macro_file import plain_breaks
from .store import SCOPES

OPEN = N_("Multi-line templates…")
OPEN_HINT = N_("For a text of several lines, such as a message you send often.")
TERMINAL_NOTE = N_("Texts of several lines do not expand in terminals or in this window.")
# A longer text saved before stays usable, and can be edited as long as it does not grow.
MOST_CHARS = 2000
# Characters of a first line shown in a list, so the number of lines after it stays in sight.
SUMMARY_CHARS = 32


class Macro(NamedTuple):
    key: str
    text: str
    scope: str = SCOPES[0]


def has_lines(text):
    return "\n" in plain_breaks(text)


def lines_text(text):
    return _("{} lines").format(plain_breaks(text).count("\n") + 1)


def first_line(text):
    return next((line.strip() for line in plain_breaks(text).split("\n") if line.strip()), "")


def summary(text):
    """A text on one line: whole, or its first line and how many there are."""
    if not has_lines(text):
        return text
    line = first_line(text)
    if len(line) > SUMMARY_CHARS:
        line = line[:SUMMARY_CHARS].rstrip(" ,.") + "…"
    return f"{line} ({lines_text(text)})"


def clean(text):
    """The text as saved: plain line breaks, none around it, and no other control character."""
    return "".join(c for c in plain_breaks(text) if ord(c) >= 32 or c in "\t\n").strip()


def length_text(text):
    return _("{}/2,000").format(len(clean(text)))


def unsaved_text(keys):
    return _("These templates are not saved and will be lost: {}.").format(", ".join(keys))


class Draft:
    """A macro on the page; `saved` is None until it is first saved."""

    def __init__(self, macro=None):
        self.key, self.text, self.scope = Macro("", "")
        self.saved = None
        # The text as it was typed when last saved, which then lost what clean() drops.
        self.text_saved = ""
        if macro:
            self.show(macro)

    def show(self, macro):
        self.saved = macro
        self.key, self.text, self.scope = macro
        self.text_saved = macro.text

    def follow(self, macro):
        """Takes what changed elsewhere, except in the parts edited here."""
        old, self.saved = self.saved, macro
        if self.key == old.key:
            self.key = macro.key
        if self.text == self.text_saved:
            self.text = macro.text
        self.text_saved = macro.text
        if self.scope == old.scope:
            self.scope = macro.scope

    def macro(self):
        # An added file may hold line breaks around a text, which only an edit of it drops.
        edited = self.saved is None or self.text != self.text_saved
        text = clean(self.text) if edited else self.saved.text
        return Macro(self.key.strip(), text, self.scope)

    def is_blank(self):
        return not self.key.strip() and not clean(self.text)

    def is_changed(self):
        if self.saved is None:
            return not self.is_blank()
        return self.macro() != self.saved._replace(key=self.saved.key.strip())


class Templates:
    """`store` holds the saved macros: macros() lists them, each key once, and put(macros, text)
    saves them, shows the text and says whether it could."""

    def __init__(self, store):
        self.store = store
        self.drafts = [Draft(macro) for macro in store.macros()]

    def sync(self):
        """Follows macros changed elsewhere, keeping what is typed here and not saved yet."""
        old = {d.saved.key: d for d in self.drafts if d.saved}
        drafts = []
        for macro in self.store.macros():
            draft = old.pop(macro.key, None) or Draft(macro)
            if draft.saved != macro:
                if draft.is_changed():
                    draft.follow(macro)
                else:
                    draft.show(macro)
            drafts.append(draft)
        for draft in self.drafts:
            if draft.saved is None:
                drafts.append(draft)
            elif draft.saved.key in old and draft.is_changed():
                draft.saved = None
                drafts.append(draft)
        self.drafts = drafts

    def find(self, key):
        """The saved macro of a key, or the one whose key differs only in case."""
        key = key.strip()
        saved = [d for d in self.drafts if d.saved]
        return next(
            (d for d in saved if d.saved.key == key),
            next((d for d in saved if d.saved.key.lower() == key.lower()), None),
        )

    def add(self, key="", text="", scope=SCOPES[0]):
        """A new draft at the end, or the empty one already there."""
        draft = next((d for d in self.drafts if d.saved is None and d.is_blank()), None)
        if draft is None:
            draft = Draft()
            self.drafts.append(draft)
        draft.key, draft.text, draft.scope = key, text, scope
        return draft

    def drop_blank(self):
        """Forgets a new macro nothing was typed in."""
        self.drafts = [d for d in self.drafts if d.saved or not d.is_blank()]

    def unsaved(self):
        return [d for d in self.drafts if d.is_changed()]

    def missing(self, draft):
        """What a draft still needs before it can be saved, or an empty line."""
        if draft.is_blank() and draft.saved is None:
            return ""
        if not draft.key.strip():
            return _("Not saved yet: type an abbreviation.")
        return "" if clean(draft.text) else _("Not saved yet: type the text.")

    def key_problem(self, draft):
        key = draft.key.strip()
        if not key or draft.saved and key == draft.saved.key.strip():
            return ""
        if not options.valid_macro_key(key):
            return _(options.INVALID_MACRO_KEY)
        # The engine ignores case in keys, so one of the two would never expand.
        for other in self.drafts:
            keys = {other.key.strip().lower(), other.saved.key.lower() if other.saved else ""}
            if other is not draft and key.lower() in keys:
                return _("Not saved: “{}” is already an abbreviation in this list.").format(key)
        return ""

    def text_problem(self, draft):
        length = len(clean(draft.text))
        most = max(MOST_CHARS, len(draft.saved.text) if draft.saved else 0)
        if length <= most:
            return ""
        return _("Not saved: too long by {} characters.").format(length - most)

    def problem(self, draft):
        """Why a draft cannot be saved now, or an empty line."""
        return self.missing(draft) or self.key_problem(draft) or self.text_problem(draft)

    def commit(self, draft):
        """Saves a whole draft: True once saved, False when it failed, None with nothing to save."""
        if not draft.is_changed() or self.problem(draft):
            return None
        macro = draft.macro()
        macros = self.store.macros()
        index = self._index(macros, draft)
        if index is None:
            macros.append(macro)
        else:
            macros[index] = macro
        if not self.store.put(macros, _("Saved “{}”.").format(macro.key)):
            return False
        draft.saved, draft.text_saved = macro, draft.text
        return True

    def remove(self, draft):
        """Takes a macro out; False when that could not be saved."""
        macros = self.store.macros()
        index = self._index(macros, draft)
        if index is not None:
            removed = macros.pop(index)
            if not self.store.put(macros, _("Removed “{}”.").format(removed.key)):
                return False
        self.drafts.remove(draft)
        return True

    @staticmethod
    def _index(macros, draft):
        key = draft.saved.key if draft.saved else None
        return next((i for i, macro in enumerate(macros) if macro.key == key), None)
