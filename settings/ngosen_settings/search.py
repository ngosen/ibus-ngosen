# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""Finds settings by the row titles shown on screen."""

import unicodedata

from gi.repository import Adw, Gtk


def fold(text):
    """Lower case without tone marks, so "chinh ta" finds "Chính tả"."""
    text = text.replace("đ", "d").replace("Đ", "D")
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()


def find(pages, query):
    """Returns (title, row, page) for each row whose title, or old_page, holds every word of the
    query, then for those whose title and search_words together hold them.

    A group whose title matches comes after those, and leads to its first row. A widget with
    searchable = False is skipped with everything inside it, so lists of the user's own entries
    do not show up as settings.
    """
    words = fold(query).split()
    if not words:
        return []
    found, known, groups = [], [], []
    for page in pages:
        first_rows = {}
        for row in _rows(page):
            first_rows.setdefault(_fold_of(row) or row.get_ancestor(Adw.PreferencesGroup), row)
            if not getattr(row, "group_only", False):
                if not _match(found, words, row, row, page):
                    _match_known(known, words, row, page)
        for group, row in first_rows.items():
            if group is not None:
                _match(groups, words, group, row, page)
    found += known
    shown = {(title, page) for title, _row, page in found}
    return found + [g for g in groups if (g[0], g[2]) not in shown]


def _fold_of(row):
    folded = row.get_ancestor(Adw.ExpanderRow)
    return folded if getattr(folded, "folds", False) else None


def _match(found, words, titled, row, page):
    title = (titled.get_title() or "").strip().rstrip(":")
    if not title or len(title) > 80:
        return False
    # A setting moved off a page that went is also found by that page's name.
    for name in (title, getattr(titled, "old_page", "")):
        if name and all(w in fold(name) for w in words):
            found.append((title, row, page))
            return True
    return False


def _match_known(found, words, row, page):
    title = (row.get_title() or "").strip().rstrip(":")
    names = [fold(name) for name in getattr(row, "search_words", ())]
    if title and all(any(w in name for name in (fold(title), *names)) for w in words):
        found.append((title, row, page))


def find_commands(commands, query):
    """The (label, name) pairs of the window menu whose label holds every word of the query."""
    words = fold(query).split()
    plain = [(label.replace("_", ""), name) for label, name in commands]
    return [
        (label, name) for label, name in plain if words and all(w in fold(label) for w in words)
    ]


def _rows(widget, expander=None):
    child = widget.get_first_child()
    while child is not None:
        if child.get_visible() and getattr(child, "searchable", True):
            # An expander row draws its title with a row of its own inside.
            if isinstance(child, Adw.PreferencesRow) and not getattr(child, "folds", False):
                inner = (
                    expander is not None
                    and not hasattr(child, "setting_key")
                    and child.get_title() == expander.get_title()
                )
                if not inner:
                    yield child
            inside = child if isinstance(child, Adw.ExpanderRow) else expander
            yield from _rows(child, inside)
        child = child.get_next_sibling()


def focus_when_opened(row):
    """Focuses a row, first opening the folded group holding it."""
    group = row.get_ancestor(Adw.ExpanderRow)
    revealer = row.get_ancestor(Gtk.Revealer)
    if group is None or revealer is None or group.get_expanded():
        focus_when_laid_out(row)
        return
    group.set_expanded(True)
    if revealer.get_child_revealed():
        focus_when_laid_out(row)
        return

    # Scrolling to the row while the group slides open would stop short of it.
    def revealed(revealer, _param):
        if revealer.get_child_revealed():
            revealer.disconnect(handler)
            focus_when_laid_out(row)

    handler = revealer.connect("notify::child-revealed", revealed)


def focus_when_laid_out(row):
    """Focuses a row and scrolls to it, waiting for a page that was never shown to get its size."""
    _take_focus(row)
    scrolled = row.get_ancestor(Gtk.ScrolledWindow)
    adjustment = scrolled.get_vadjustment() if scrolled else None
    if adjustment is None or adjustment.get_page_size() > 0:
        return

    def laid_out(adjustment):
        if adjustment.get_page_size() == 0:
            return
        adjustment.disconnect(handler)
        root = row.get_root()
        if root is None:
            return
        # A row already holding the focus is not scrolled to again.
        root.set_focus(None)
        _take_focus(row)

    handler = adjustment.connect("changed", laid_out)


def _take_focus(row):
    if isinstance(row, Adw.ExpanderRow):
        # grab_focus() on an expander row does nothing on libadwaita 1.5; this reaches its header.
        row.child_focus(Gtk.DirectionType.TAB_FORWARD)
    else:
        row.grab_focus()
