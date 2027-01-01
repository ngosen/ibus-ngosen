# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""What the per-app page shows and does, as in the fcitx5 edition."""

import os
import re
from collections import Counter
from dataclasses import dataclass

from . import app_lists, learned, options, page_status, per_app, system_check
from .app_names import AppNames
from .i18n import N_, _
from .per_app import CHARSET, LANGUAGE, LATEX, METHOD, MODE, TEENCODE, VIM

LIKE_OTHERS = ""
# Settings an app can have a value of its own for, with their names there.
CHOICES = {METHOD: ("InputMethod", N_("Input Method")), CHARSET: ("OutputCharset", N_("Charset"))}
SWITCHES = {
    TEENCODE: (N_("Teencode"), N_("Keeps words like zậy, đag and nhữg.")),
    VIM: (N_("Vim mode"), N_("Commands after Esc go through as typed.")),
    LATEX: (N_("LaTeX symbols"), N_("\\alpha gives α.")),
}
# Every Python app is python3 to some toolkits, so a mode picked under that name would reach apps
# the user did not mean. The engine leaves this window out itself.
NOT_OFFERED = re.compile(r"main\.py|python[\d.]*", re.I)


def offered_key(app):
    """The key an app's settings are kept under; empty when it cannot have its own."""
    key = app_lists.app_name(app)
    # The mode file has "app=mode" lines and "#" comments, so it cannot hold such a name.
    if not key or "=" in key or key[0] == "#" or NOT_OFFERED.fullmatch(key):
        return ""
    return key


def shown_name(name):
    """The name as text GTK can show: bytes that are not UTF-8 were kept as surrogates."""
    return name.encode("utf-8", "surrogateescape").decode("utf-8", "replace")


@dataclass
class Switch:
    table: str
    title: str
    hint: str
    on: bool
    # Why it does nothing now; empty when it can be changed.
    locked: str


@dataclass
class Choice:
    table: str
    value: str
    # Every choice as (value, text).
    options: list
    hint: str
    shown: bool
    # Why it does nothing now; empty when it can be changed.
    locked: str


@dataclass
class Row:
    """One app: a line of the page and what opens under it."""

    key: str
    name: str
    summary: str
    mode: str
    modes: list
    mode_hint: str
    choices: list
    switches: list
    # The language the switch key left, as shown; empty when none is remembered.
    language: str


@dataclass
class Offer:
    """What "Add app…" lists: (key, name, already on the page) per app, and what to say above."""

    apps: list
    note: str
    # The note sends the user to the Check my machine page.
    open_check: bool = False


class PerAppList:
    """The apps that have something of their own, and every change the page makes to them.

    values_of maps InputMethod and OutputCharset to the names the engine has; ask reaches the
    running engine."""

    def __init__(self, store, values_of, ask, names=None, env=os.environ):
        self.store = store
        self.values_of = values_of
        self.ask = ask
        self.names = names or AppNames()
        self.env = env
        self.found = {}
        # Why the files could not be read; empty when they were.
        self.failed = ""
        # The Ngó Sen running is from before an app could have an input method of its own.
        self.older = False
        # The apps typed in, or None with why they are not known.
        self._opened, self._unknown = [], ""
        # Added or changed here: an app put back to be like the others stays in sight.
        self._kept = set()

    @property
    def each_app(self):
        return self.store.values.get("ToggleScope") == "Each app"

    def load(self):
        try:
            self.found = {app.name: app.values for app in per_app.read(self.store.folder)}
            self.failed = ""
        except OSError as error:
            self.found = {}
            self.failed = _("Could not read what each app has of its own: {}").format(
                error.strerror or error
            )

    def look(self):
        """Asks the running engine which apps were typed in."""
        answer = self.ask("OpenApps")
        self.older = answer is not None and answer[0] == "unknown"
        self._opened, self._unknown = [], ""
        if answer is None:
            ran = self.ask.ran
            self._unknown = learned.no_reply_line() if ran else learned.not_running_line()
        elif not self.older:
            self._opened = answer[1].split("\n")

    def rows(self):
        if self.failed:
            return []
        # The engine reads the remembered languages only when the switch is kept per app.
        keys = {
            key
            for key, values in self.found.items()
            if any(table != LANGUAGE or self.each_app for table in values)
        }
        names = self._names_of(keys | self._kept)
        rows = [self._row(key, self.found.get(key, {}), name) for key, name in names.items()]
        return sorted(rows, key=lambda row: (row.name.casefold(), row.key))

    def _names_of(self, keys):
        """Each key's app name, followed by the key where several have the same name."""
        names = {key: self.names.name(shown_name(key)) for key in keys}
        count = Counter(names.values())
        return {k: n if count[n] == 1 else f"{n} ({shown_name(k)})" for k, n in names.items()}

    def _row(self, key, values, name):
        off = _("Start in English") if self.each_app else _("No Vietnamese")
        modes = {"Sen": _("Sen"), "Preedit": _("Preedit"), "Off": off}
        mode = values.get(MODE, LIKE_OTHERS)
        silent = mode == "Off" and not self.each_app
        choices = [self._choice(table, values, silent) for table in CHOICES]
        switches = [self._switch(table, values, silent) for table in SWITCHES]
        language = ""
        if self.each_app and LANGUAGE in values:
            language = _("Vietnamese") if values[LANGUAGE] else _("English")
        parts = [modes[mode]] if mode else []
        if not silent:
            parts += [dict(c.options)[c.value] for c in choices if c.value and c.shown]
            parts += [s.title for s in switches if s.on]
        if language:
            parts.append(_("Remembered: {}").format(language))
        still = mode == "Off" and self.each_app
        return Row(
            key=key,
            name=name,
            summary=" · ".join(parts) or _("Like other apps"),
            mode=mode,
            modes=[(LIKE_OTHERS, _("Like other apps")), *modes.items()],
            mode_hint=_("The switch key can still turn Vietnamese on there.") if still else "",
            choices=choices,
            switches=switches,
            language=language,
        )

    def _choice(self, table, values, silent):
        key, _name = CHOICES[table]
        known = self.values_of.get(key, [])
        value = values.get(table, LIKE_OTHERS)
        # The engine leaves out a value it does not know.
        if value not in known:
            value = LIKE_OTHERS
        like = _("Like other apps ({})").format(_(self.store.values.get(key, "")))
        hint = ""
        if value == "Custom" and not self._has_custom_keys():
            hint = page_status.custom_without_keys_line()
        return Choice(
            table,
            value,
            [(LIKE_OTHERS, like), *((name, _(name)) for name in known)],
            hint,
            not self.older,
            _("Nothing to do while the app types no Vietnamese.") if silent else "",
        )

    def _has_custom_keys(self):
        return self.store.values.get("EnableCustomKeymap") == "True" and bool(self.store.keymap)

    def _types_unicode(self, values):
        own = values.get(CHARSET)
        known = own in self.values_of.get("OutputCharset", []) and not self.older
        return (own if known else self.store.values.get("OutputCharset", "Unicode")) == "Unicode"

    def _switch(self, table, values, silent):
        title, hint = SWITCHES[table]
        locked = ""
        if silent:
            locked = _("Nothing to do while the app types no Vietnamese.")
        elif table == TEENCODE and self.store.values.get(options.TEENCODE_NEEDS) == "False":
            locked = _("Not needed while Auto Restore Invalid Words is off.")
        elif table == TEENCODE and values.get(METHOD, self._shared_method()) == "BiAn":
            locked = _("Not in use with BiAn yet.")
        elif table == LATEX and not self._types_unicode(values):
            locked = _("Works only with the Unicode charset.")
        return Switch(table, _(title), _(hint), table in values, locked)

    def _shared_method(self):
        return self.store.values.get("InputMethod")

    def offer(self):
        """The apps typed in since the engine started, this window left out."""
        if self._unknown:
            return Offer([], self._unknown)
        keys = [key for key in dict.fromkeys(map(offered_key, self._opened)) if key]
        listed = {row.key for row in self.rows()}
        names = self._names_of({*keys, *listed})
        if not keys and self._shell_hides_names():
            note = _(
                "GNOME has not told Ngó Sen which app you type in. Check my machine says how to"
                " turn that on."
            )
            return Offer([], note, open_check=True)
        note = _("App not here? Open it, click where you type, then come back.")
        return Offer([(key, names[key], key in listed) for key in keys], note)

    def _shell_hides_names(self):
        on_gnome = "GNOME" in self.env.get("XDG_CURRENT_DESKTOP", "").split(":")
        wayland = self.env.get("XDG_SESSION_TYPE") == "wayland"
        return on_gnome and wayland and not system_check.has_gnome_portal(self.env)

    def add(self, key):
        """Puts the app on the page; nothing is saved until something is changed for it."""
        self._kept.add(key)

    def set_mode(self, key, mode):
        """Returns (message, undo), as every change here does; undo() returns the message to show
        when it could not put everything back, and is None when there is nothing to undo."""
        values = {MODE: mode or None}
        # A remembered language would win over the mode just picked, as in the mode menu.
        if self.each_app:
            values[LANGUAGE] = None
        return self._change(key, values)

    def set_choice(self, key, table, value):
        """Gives the app a value of its own, or LIKE_OTHERS to follow the setting."""
        return self._change(key, {table: value or None})

    def set_switch(self, key, table, on):
        return self._change(key, {table: True if on else None})

    def forget_language(self, key):
        return self._change(key, {LANGUAGE: None})

    def remove(self, key):
        """Makes the app like the others and takes it off the page."""
        tables = [table for table in per_app.ORDER if table != LANGUAGE]
        # Last, so Undo brings it back while the mode is still as it was left.
        return self._change(key, dict.fromkeys([*tables, LANGUAGE]), gone=True)

    def _row_of(self, key):
        return next((row for row in self.rows() if row.key == key), None)

    def _change(self, key, values, gone=False):
        row = self._row_of(key)
        name = row.name if row else shown_name(key)
        try:
            undo = per_app.change(self.store.folder, key, values)
        except OSError as error:
            self.load()
            return _cannot_save(error), None
        was_kept = key in self._kept
        (self._kept.discard if gone else self._kept.add)(key)
        self.load()
        if gone:
            message = _("{} is like other apps now.").format(name)
        else:
            row = self._row_of(key)
            message = _("Saved for {app}: {summary}.").format(
                app=name, summary=row.summary if row else ""
            )

        def take_back():
            try:
                done = undo() if undo else True
            except OSError as error:
                return _cannot_save(error)
            finally:
                if was_kept:
                    self._kept.add(key)
                self.load()
            if done == "kept":
                return _("Not all put back in {}: it was set again from the keyboard.").format(name)
            return ""

        return message, take_back if undo or (gone and was_kept) else None


def _cannot_save(error):
    return _("Cannot save: {}").format(error.strerror or error)


def description():
    return _("Apps not listed here use the common settings. A change takes effect at once.")


def older_text():
    return _(
        "The Ngó Sen running is older than this window. Restart the computer to add apps here;"
        " until then, use the mode menu in each app."
    )


def empty_text(values):
    """What the page says when no app has anything of its own (values: the saved settings)."""
    menu = values.get("ModeMenuKey", "grave")
    label = {**dict(options.MODE_MENU_KEYS), "grave": "`"}.get(menu)
    if not menu or label is None:
        return _("No app has anything of its own yet. Choose “Add app…” to set one up.")
    return _(
        "No app has anything of its own yet. Choose “Add app…”, or press {} in an app while typing"
        " Vietnamese."
    ).format(label)
