# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""The user's own copy of the Steam launcher, which starts Steam so that it hands keys to IBus.

Steam's window passes no keys to the input method unless LC_CTYPE is a CJK one (#130).
"""

import os
import re
import tempfile

LAUNCHER = "steam.desktop"
LC_CTYPE = "LC_CTYPE=zh_CN.UTF-8"
MARK = "X-NgoSen-Steam=true"
_EXEC = re.compile(r"^(Exec\s*=\s*)", re.M)
_CJK = re.compile(r"^Exec\s*=.*\bLC_(?:CTYPE|ALL)=(?:zh|ja|ko)_", re.M)
_HEADER = re.compile(r"^\[Desktop Entry\][ \t]*$", re.M)

# No Steam package, its launcher as it came, ours, one the user set up the same way, and any other.
MISSING, PLAIN, OURS, ALREADY, CUSTOM = "", "plain", "ours", "already", "custom"


def _data_home(env):
    return env.get("XDG_DATA_HOME") or os.path.join(env.get("HOME", ""), ".local", "share")


def user_launcher(env):
    return os.path.join(_data_home(env), "applications", LAUNCHER)


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return ""


def _system_launcher(env):
    # Flatpak and Snap name theirs otherwise, and are left alone.
    folders = (env.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
    for folder in folders:
        text = _read(os.path.join(folder, "applications", LAUNCHER)) if folder else ""
        if _HEADER.search(text) and _EXEC.search(text):
            return text
    return ""


def state(env):
    system = _system_launcher(env)
    if not system:
        return MISSING
    path = user_launcher(env)
    if not os.path.lexists(path):
        return ALREADY if _CJK.search(system) else PLAIN
    text = _read(path)
    if MARK in text.splitlines():
        return OURS
    return ALREADY if _CJK.search(text) else CUSTOM


def set_up(env):
    """Writes the copy, which the desktop then uses in place of the package's launcher."""
    if state(env) != PLAIN:
        return False
    text = _EXEC.sub(rf"\1env {LC_CTYPE} ", _system_launcher(env))
    text = _HEADER.sub(f"[Desktop Entry]\n{MARK}", text, count=1)
    path = user_launcher(env)
    temp = None
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        fd, temp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".steam-")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.chmod(temp, 0o644)
        os.replace(temp, path)
        return True
    except OSError:
        if temp and os.path.exists(temp):
            os.unlink(temp)
        return False


def take_back(env):
    if state(env) != OURS:
        return False
    try:
        os.unlink(user_launcher(env))
        return True
    except OSError:
        return False
