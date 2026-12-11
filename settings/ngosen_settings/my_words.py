# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The file of words and phrases the user adds for Đoán dấu and suggestions: they never fade.

The engine reads it beside what Đoán dấu learned, as the fcitx5 edition does, so both editions
share it."""

import os
import tempfile

# The first line of the file, as the engine reads it.
HEADER = "ngosen-my-words 1"
# A phrase longer than this is a sentence, which suggestions never offer whole.
MAX_WORDS = 6


def path(env=os.environ):
    data_home = env.get("XDG_DATA_HOME") or os.path.join(env.get("HOME", ""), ".local", "share")
    return os.path.join(data_home, "ngosen", "my-words")


def tidy(phrase):
    """The phrase with single spaces between its words."""
    return " ".join(str(phrase).split())


def joined(found, more):
    """`found` and the phrases of `more` it lacks, case aside."""
    out = list(found)
    for phrase in (tidy(p) for p in more):
        if phrase and phrase.casefold() not in {p.casefold() for p in out}:
            out.append(phrase)
    return out


def parse(text):
    """The phrases of a file's text; none when it is of another kind."""
    first, _sep, rest = str(text).partition("\n")
    return joined([], rest.splitlines()) if first.strip() == HEADER else []


def text(phrases):
    return HEADER + "\n" + "".join(f"{phrase}\n" for phrase in phrases)


def read(file):
    try:
        with open(file, encoding="utf-8", errors="replace") as f:
            return parse(f.read())
    except FileNotFoundError:
        return []


def write(file, phrases):
    """Replaces the file whole, readable by the user only."""
    folder = os.path.dirname(file)
    os.makedirs(folder, mode=0o700, exist_ok=True)
    # mkstemp makes the file private and its name unique to this writer.
    descriptor, unfinished = tempfile.mkstemp(dir=folder, suffix=".tmp")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as f:
            f.write(text(phrases))
        os.replace(unfinished, file)
    except BaseException:
        os.unlink(unfinished)
        raise
