# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""Puts the settings, lists and remembered app modes back to what a new install has, as the fcitx5
edition's Restore defaults does."""

from . import backup, ini
from .i18n import _
from .store import KEYMAP_LIST, MACRO_LIST, read_text

# What Đoán dấu learned is a choice about the user's own data, not a preference; the fcitx5 edition
# keeps these too.
KEPT = ("LearnDiacritics", "RetypeAfterSwitch")


def plan(paths, engine):
    """The files to write, as backup.replace takes them. Writes nothing.

    The Vim and LaTeX apps, what Đoán dấu learned and the English marker live in files left out
    here, as the fcitx5 edition keeps them.
    Raises OSError or SubprocessError when a file or the engine cannot be read.
    """
    text = read_text(paths.settings) or ""
    # Every setting the engine knows is written, so the file says the same to any later version.
    for key, value in engine.default_settings().items():
        if key not in KEPT:
            text = ini.set_value(text, key, value)
    changes = {paths.settings: text.encode("utf-8", "surrogateescape")}
    for path, name in ((paths.macros, MACRO_LIST), (paths.keymaps, KEYMAP_LIST)):
        current = read_text(path)
        # The fcitx5 copy may hold sections of its own; only the list is cleared.
        left = ini.replace_list(current or "", name, [])
        changes[path] = left.encode("utf-8", "surrogateescape") if left.strip() else None
    # Without an own list the engine reads the packaged one.
    for path in (
        paths.dictionary,
        paths.app_modes,
        paths.app_switches,
        paths.emoji_words,
        paths.emoji_apps,
        paths.teencode_apps,
        paths.suggest_apps,
    ):
        changes[path] = None
    return changes


def warning(current, defaults):
    """What a reset does beyond the settings the pages show."""
    cleared = _(
        "Macros, words added to the dictionary, custom keys, emoji words and what is"
        " remembered for each app, except Vim mode and LaTeX symbols, are cleared too. You can"
        " undo this right after."
    )
    kept = _(
        "What Đoán dấu learned is kept, and so is whether it learns; Forget all on the Word"
        " guessing page clears it."
    )
    text = f"{cleared} {kept}"
    if current.get("ToggleKey") == defaults.get("ToggleKey"):
        return text
    note = _("The key that switches between Vietnamese and English goes back to Ctrl+Shift.")
    return f"{note} {text}"


def restore(paths, engine):
    """Writes the defaults and returns what the files held before, for undo."""
    changes = plan(paths, engine)
    return backup.replace(changes), changes


def undo(before, restored):
    """Puts back each file that still holds what the reset wrote; returns the others.

    The engine rewrites some files itself, such as the mode remembered for an app. One of them
    changing must not cost the macros and the word list, which nothing else gives back.
    """
    unchanged = {
        path: data for path, data in before.items() if backup.read_bytes(path) == restored[path]
    }
    backup.replace(unchanged)
    return [path for path in before if path not in unchanged]
