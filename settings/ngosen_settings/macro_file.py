# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""Macro lists in the text file Unikey, EVKey and ibus-bamboo read: one `key:text` per line,
read and written as the fcitx5 edition does.

A text of several lines stays on its line, with EVKey's mark for each line break."""

import os
from typing import NamedTuple

from . import options
from .i18n import N_, _

# Unikey reads the version from this line; 1 means UTF-8 text.
HEADER = ";DO NOT DELETE THIS LINE*** version=1 ***"
# EVKey reads Unikey's files but writes its own: this starts the first line, `key||text` the rest.
EVKEY_HEADER = "\x04<<"
# EVKey keeps a macro's text on one line by writing this for each line break in it.
EVKEY_LINE_BREAK = "\ufffe"
FILE_NAME = "ngosen-macros.txt"
FILTER_NAME = N_("Macro Lists (*.txt)")
HINT = N_("Bring your macros from Unikey, EVKey or ibus-bamboo, or take them to another computer.")
# A message names this many keys or line numbers, then says how many more there are.
MOST_NAMED = 5


# A line that limits the keys after its scope word to one kind of typing. It holds no colon, so
# Unikey skips it, as it skips every line without one.
SCOPE_LINE = ";ngosen"
SCOPE_WORDS = {"vietnamese": "Vietnamese", "english": "English"}


class Read(NamedTuple):
    macros: list  # (key, text) pairs, one per key
    skipped: list  # line numbers that hold no usable macro
    scopes: dict  # the scope of each key the file limits


class Merged(NamedTuple):
    macros: list
    added: int
    differing: list  # (key, text) from the file, for keys the user already had


def plain_breaks(text):
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _decode(data, name):
    # Unikey on Windows can save UTF-16; only a byte order mark tells it apart.
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError(
            _(
                "Could not add from “{}”: it is not Unicode text. If it came from Unikey, open"
                " its macro table there and save it again, then add that file."
            ).format(name)
        ) from None


def _one_per_key(macros):
    """One entry per key, ignoring case as the engine does; the last text wins."""
    merged = {}
    for key, text in macros:
        first = merged.get(key.lower(), (key, text))[0]
        merged[key.lower()] = (first, text)
    return list(merged.values())


def parse(text):
    macros, skipped, scopes = [], [], {}
    evkey = text.startswith(EVKEY_HEADER)
    separator = "||" if evkey else ":"
    # splitlines() would also break at U+2028 and other separators a macro's text may hold.
    for number, line in enumerate(text.split("\n"), 1):
        line = line.strip()
        header = number == 1 and (evkey or "DO NOT DELETE THIS LINE" in line)
        if not header and ":" not in line and line.split(" ")[0] == SCOPE_LINE:
            word, *keys = line.split()[1:] or [""]
            if word in SCOPE_WORDS:
                scopes.update({key.lower(): SCOPE_WORDS[word] for key in keys})
            continue
        if not line or header or line.startswith((";", "#")):
            continue
        key, found, value = line.partition(separator)
        key, value = key.strip(), value.strip()
        value = value.replace(EVKEY_LINE_BREAK, "\n")
        control = any(ord(c) < 32 and c not in "\t\n" for c in value)
        if not value.strip("\n") or control or not options.valid_macro_key(key):
            skipped.append(number)
            continue
        macros.append((key, value))
    macros = _one_per_key(macros)
    limited = {key: scopes[key.lower()] for key, _text in macros if key.lower() in scopes}
    return Read(macros, skipped, limited)


def read(path):
    """The macros in a file; raises OSError, or ValueError with a line for the user."""
    with open(path, "rb") as f:
        data = f.read()
    name = os.path.basename(path)
    found = parse(_decode(data, name))
    if not found.macros:
        raise ValueError(
            _(
                "No macros found in “{}”. Each line needs the form abbreviation:full text,"
                " for example hn:Hà Nội."
            ).format(name)
        )
    return found


def merge(own, found):
    """Adds the file's macros to the user's; a key the user already has keeps the user's text."""
    have = {key.lower(): text for key, text in own}
    macros = list(own)
    added, differing = 0, []
    for key, text in found:
        mine = have.get(key.lower())
        if mine is None:
            macros.append((key, text))
            added += 1
        elif mine != text:
            differing.append((key, text))
    return Merged(macros, added, differing)


def take_from_file(macros, differing):
    """The user's macros with the file's text for the keys that differed."""
    theirs = {key.lower(): text for key, text in differing}
    return [(key, theirs.get(key.lower(), text)) for key, text in macros]


def _scope_lines(macros, scopes):
    for word, scope in SCOPE_WORDS.items():
        keys = [key for key, _text in macros if scopes.get(key) == scope]
        # A colon would make the line a macro to Unikey, and a space would split the key in two.
        keys = [key for key in keys if ":" not in key and not any(c.isspace() for c in key)]
        if keys:
            yield " ".join([SCOPE_LINE, word, *keys])


def added_scopes(own, found):
    """The scopes a file gives the macros it adds; one the user already has keeps its own."""
    have = {key.lower() for key, _text in own}
    return {key: scope for key, scope in found.scopes.items() if key.lower() not in have}


def write(path, macros, scopes=None):
    lines = [HEADER, *_scope_lines(macros, scopes or {})]
    for key, text in macros:
        text = plain_breaks(text).replace("\n", EVKEY_LINE_BREAK)
        lines.append(f"{key}:{text}")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def _some(items):
    shown = ", ".join(str(item) for item in items[:MOST_NAMED])
    if len(items) > MOST_NAMED:
        shown += " " + _("and {} more").format(len(items) - MOST_NAMED)
    return shown


def added_text(name, merged):
    return _("Added {} macros from “{}”.").format(merged.added, name)


def details_text(merged, skipped):
    """What the user may want to check after adding a file: kept texts and unusable lines."""
    parts = []
    if merged.differing:
        keys = [key for key, _text in merged.differing]
        parts.append(_("Kept your text where the file differs: {}.").format(_some(keys)))
    if skipped:
        parts.append(_("Skipped lines that hold no macro: {}.").format(_some(skipped)))
    return " ".join(parts)


def took_text(keys):
    return _("Now using the file's text for: {}.").format(_some(keys))


def nothing_new_text(path):
    return _("Nothing to add from “{}”: you already have every macro in it.").format(
        os.path.basename(path)
    )


def saved_text(name, count):
    return _("Saved {} macros to “{}”.").format(count, name)


def error_text(path, error):
    if isinstance(error, ValueError):
        return str(error)
    return _("Could not open “{}”: {}").format(os.path.basename(path), error.strerror or error)
