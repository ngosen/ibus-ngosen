# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The files that list apps for one mode, such as Teen code or LaTeX, one app per line."""

from . import ini

TEENCODE_APPS_HEADER = "# Apps where Ngó Sen keeps teencode, one per line"
LATEX_APPS_HEADER = "# Apps where Ngó Sen turns LaTeX commands into symbols, one per line"


def app_name(name):
    """An app as the engine names it, so names fcitx5 saved for the same app count as one."""
    # As the engine trims: other spaces, such as U+00A0, are part of the name.
    name = name.strip(" \t\r\f\v")
    while len(name) > len(".desktop") and name.endswith(".desktop"):
        name = name[: -len(".desktop")]
    head, colon, rest = name.partition(":")
    if colon and head.endswith("-im"):
        name = rest
    head, underscore, rest = name.partition("_")
    if underscore and head == rest:
        name = head
    return "" if name in ("gnome-shell", "QIBusInputContext", "xim", "wayland") else name


def parse_apps(text):
    apps = []
    for line in ini.lines(text or ""):
        if line.startswith("#"):
            continue
        app = app_name(line)
        if app and app not in apps:
            apps.append(app)
    return apps


def apps_text(apps, header):
    return header + "\n" + "".join(app + "\n" for app in apps)
