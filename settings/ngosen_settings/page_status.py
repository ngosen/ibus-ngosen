# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The line a page shows when what it holds is not in use right now, and why, as in fcitx5."""

from . import options, system_check
from .i18n import _


def stopped(facts):
    """Whether Ngó Sen cannot type yet; not claimed when IBus gave no answer to tell by."""
    answered = facts.engine_list_read or not facts.ibus_running
    return answered and not system_check.ready(facts)


def running_line(facts, method):
    """The Typing page opens with this, from what the Check page found; empty when IBus gave
    no answer to tell by."""
    if facts.ibus_running and not facts.engine_list_read:
        return ""
    if stopped(facts):
        return _("Ngó Sen is not running.")
    return _("Ngó Sen is running, typing {method}.").format(method=method)


def _off(value_of, key):
    value = value_of(key)
    return value is not None and value != "True"


def _name(key):
    return _(options.LABELS[key])


def _turn_on(value_of, keys):
    off = [_name(key) for key in keys if _off(value_of, key)]
    return _("Not in use now: turn on {}.").format(", ".join(off)) if off else ""


def dictionary_line(value_of):
    # The engine reads the words only while Auto Restore checks a word.
    return _turn_on(value_of, ("EnableDictionary", "AutoNonVnRestore"))


def keymap_line(value_of):
    method = value_of("InputMethod")
    other_method = method is not None and method != "Custom"
    if other_method and _off(value_of, "EnableCustomKeymap"):
        return _("Not in use now: turn on {} and choose Custom in {}.").format(
            _name("EnableCustomKeymap"), _name("InputMethod")
        )
    if other_method:
        return _("Not in use now: choose Custom in {}.").format(_name("InputMethod"))
    return _turn_on(value_of, ("EnableCustomKeymap",))


def custom_without_keys_line():
    return _("Custom has no keys yet: turn on {} and add keys on its page.").format(
        _name("EnableCustomKeymap")
    )
