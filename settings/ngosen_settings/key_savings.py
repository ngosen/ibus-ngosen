# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""How many fewer keys the Quick typing settings take than typing in full, in percent of all keys.

The figures are the fcitx5 edition's. Settings overlap, so the totals are looked up rather than added.
"""

from . import options
from .i18n import _

SHORT_TYPING_KEYS = ("ShortFinals", "ShortOnsets")
VOWEL_KEYS = ("W2U", "BracketTransform")
KEYS = VOWEL_KEYS + SHORT_TYPING_KEYS

# By the key that types ư, then finals * 2 + onsets. Brackets type all w does.
_PERCENT = {
    None: (0, 3, 3, 5),
    "W2U": (1, 3, 4, 6),
    "BracketTransform": (2, 5, 5, 8),
}


def _percent(on):
    vowels = next((key for key in reversed(VOWEL_KEYS) if key in on), None)
    index = 0
    for key in SHORT_TYPING_KEYS:
        index = index * 2 + (key in on)
    return _PERCENT[vowels][index]


def alone(key):
    return _percent({key})


def total(value_of):
    """What the settings save together; value_of(key) is None for a setting not saved."""
    on = {key for key in KEYS if str(value_of(key)) not in ("None", "False", "Disabled")}
    return _percent(on)


def _has_short_typing(value_of):
    # The core has short typing for these two only, and the figures were measured for them.
    return value_of("InputMethod") in ("Telex", "VNI")


def savings_line(value_of):
    if not _has_short_typing(value_of):
        return ""
    return _("You now press about {} fewer keys than typing every word in full.").format(
        f"{total(value_of)}%"
    )


def short_typing_line(value_of):
    if _has_short_typing(value_of):
        return _("Words typed in full still come out right.")
    return _("No effect now: choose Telex or VNI in {} on the Typing page.").format(
        _(options.LABELS["InputMethod"])
    )


def hint(key, value_of):
    """The hint under one of KEYS, with what it saves alone."""
    vni = value_of("InputMethod") == "VNI"
    text = _(options.VNI_HINTS[key] if vni and key in options.VNI_HINTS else options.HINTS[key])
    if _has_short_typing(value_of):
        text += " " + _("Saves about {} of the keys.").format(f"{alone(key)}%")
    return options.with_example(text, options.example(key, vni))
