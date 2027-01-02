# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks how IBus is set up on this machine and builds the text of a bug report."""

import glob
import os
import re
import subprocess
from dataclasses import dataclass
from urllib.parse import urlencode

from . import fcitx5_leftovers, keys, steam_launcher, update_repo
from .i18n import _

ISSUE_URL = "https://github.com/ngosen/ibus-ngosen/issues/new"
MESSENGER_URL = "https://m.me/61595753582618"
UPDATE_GUIDE_URL = "https://github.com/ngosen/ibus-ngosen#cai-qua-kho"

IM_VARIABLES = ("GTK_IM_MODULE", "QT_IM_MODULE", "XMODIFIERS")

OK, WARN, FAIL = "ok", "warn", "fail"
# Worth knowing but nothing to fix, so it is not counted as a step left.
INFO = "info"

ENGINE = "ngosen"
US_LAYOUT = ("xkb", "us")
# As the engine names it (SettingsPaths::duplicateLayoutMark), so it does not remove the source again.
LAYOUT_MARK = ".us-source-removed"
GNOME_SOURCES = "org.gnome.desktop.input-sources"
IBUS_GENERAL = "org.freedesktop.ibus.general"
FORWARD_KEYS = "forward-keys@ngosen.github.io"

START_IBUS, RESTART_IBUS, ADD_SOURCE = "start-ibus", "restart-ibus", "add-source"
START_IBUS_X11 = "start-ibus-x11"
ENABLE_FORWARD_KEYS = "enable-forward-keys"
CLEAN_FCITX5 = "clean-fcitx5"
ONLY_NGOSEN = "only-ngosen"
ADD_ENGINE = "add-engine"
SET_UP_STEAM, RESET_STEAM = "set-up-steam", "reset-steam"
# Fixes that change the user's files or settings run only from their own button, never from "Fix all".
MANUAL_ONLY = {CLEAN_FCITX5, ONLY_NGOSEN, SET_UP_STEAM, RESET_STEAM}

SEN, PREEDIT = "sen", "preedit"
# As the engine reads ngosen-app-rules.conf (src/ngosen-ibus-app-modes.cpp).
APP_MODE_NUMBERS = {1: SEN, 2: SEN, 3: SEN, 4: SEN, 6: SEN, 8: SEN, 5: PREEDIT}
# GNOME runs it once, when Xwayland starts; restarting IBus stops ibus-x11 and nothing starts it again.
XWAYLAND_IBUS_SCRIPTS = "Xwayland-session.d/*ibus-x11*"
NOT_APPS = ("gnome-shell", "QIBusInputContext", "xim")
INI_SPACE = " \t\r\f\v"


@dataclass
class Facts:
    env: dict
    ibus_running: bool = False
    # fcitx5 wrote its pid into this session's IBus address file, so apps reach fcitx5.
    fcitx_owns_session: bool = False
    # Xwayland runs without ibus-x11, which hands X11 apps to IBus on GNOME Wayland.
    ibus_x11_stopped: bool = False
    # The engine ibus engine names, empty when it could not tell.
    current_engine: str = ""
    # The keys GNOME switches input sources with, as the user reads them.
    switch_keys: list = None
    # False when IBus started before Ngó Sen was installed, so it does not know the engine yet.
    engine_known: bool = True
    # False when ibus list-engine printed no engine, as when IBus hangs and the command times out.
    engine_list_read: bool = True
    engine_replaced: bool = False
    # None outside GNOME, where IBus keeps its own list.
    in_gnome_sources: bool = None
    # That list; None where the desktop keeps the list, or IBus is not running or not installed.
    in_ibus_engines: bool = None
    # English (US) is a GNOME input source next to Ngó Sen, whose toggle key already switches to it.
    duplicate_layout: bool = False
    fcitx_running: bool = False
    # A GTK module of fcitx5 is installed, which GTK may pick on X11 when nothing names one.
    fcitx_gtk_module: bool = False
    distro: str = ""
    ibus_version: str = ""
    ngosen_version: str = ""
    gnome_shell_version: str = ""
    # Sen, which types straight into the app; the underlined mode works around the keys GNOME drops.
    direct_typing: bool = False
    output_charset: str = "Unicode"
    # What gnome-extensions info says; empty when GNOME Shell does not know the extension.
    forward_keys_state: str = ""
    # Distribution builds may leave the extension out (NGOSEN_IBUS_SHELL_EXTENSION=OFF).
    forward_keys_installed: bool = True
    has_gnome_portal: bool = False
    # What the fcitx5 edition's installer left on this account (fcitx5_leftovers.Leftovers).
    leftovers: object = None
    # What the Steam launcher is like (steam_launcher.state).
    steam: str = steam_launcher.MISSING
    # One of update_repo's states: whether new Ngó Sen versions reach this machine.
    update_repo: str = update_repo.NONE
    # Apps with a typing mode of their own, and how many of them picked Sen.
    picked_apps: int = 0
    sen_apps: int = 0
    # The input method's process could not be read, so the variables are this window's.
    env_from_window: bool = False

    @property
    def session(self):
        return self.env.get("XDG_SESSION_TYPE", "").lower()

    @property
    def desktops(self):
        return [d.upper() for d in self.env.get("XDG_CURRENT_DESKTOP", "").split(":") if d]

    @property
    def gnome(self):
        return "GNOME" in self.desktops


@dataclass
class Finding:
    level: str
    title: str
    fix: str = ""
    # What the window can do about it (a fix action above), and the command to copy when that fails.
    action: str = ""
    command: str = ""


def steps(facts):
    """Every check that applies to this machine, passed or not, in the order to fix them."""
    leftovers = _leftover_findings(facts)
    if not facts.ibus_running:
        if facts.fcitx_owns_session:
            first = Finding(
                FAIL,
                _("fcitx5 holds the input method"),
                _("Stop fcitx5 from starting at login, then log out and back in."),
            )
        elif "KDE" in facts.desktops and facts.session == "wayland":
            # KWin starts the input method there; one started by hand gets no text from Wayland apps.
            first = Finding(
                FAIL,
                _("IBus is not running"),
                _(
                    "System Settings › Keyboard › Virtual Keyboard: pick “IBus Wayland”, "
                    "then log out and back in."
                ),
            )
        else:
            first = Finding(
                FAIL,
                _("IBus is not running"),
                _("Log out and back in, or run ibus start."),
                START_IBUS,
                "ibus start",
            )
        # The fcitx5 edition's files are often why IBus does not get the session.
        steam = _steam_findings(facts) if facts.steam == steam_launcher.OURS else []
        return [first] + leftovers + steam
    found = [Finding(OK, _("IBus is running"))]
    if facts.engine_replaced:
        found.append(_restart_finding(_("IBus still runs Ngó Sen from before the update")))
    elif not facts.engine_known:
        found.append(_restart_finding(_("IBus started before Ngó Sen was installed")))
    found += _source_findings(facts)
    found += _engine_findings(facts)
    found += _variable_findings(facts)
    found += _shell_findings(facts)
    found += _charset_findings(facts)
    found += _steam_findings(facts)
    found += leftovers
    if facts.fcitx_running and not _leftovers_start_fcitx5(facts.leftovers):
        found.append(
            Finding(
                WARN,
                _("fcitx5 is running next to IBus"),
                _("Two input methods compete for keys; stop fcitx5 from starting at login."),
            )
        )
    return found


def _leftovers_start_fcitx5(leftovers):
    if leftovers is None:
        return False
    kinds = {kind for kind, _path, _command in leftovers.notes}
    return leftovers.fixable or bool(kinds - {fcitx5_leftovers.KIMPANEL_INSTALLED})


def _leftover_findings(facts):
    found = []
    leftovers = facts.leftovers
    if leftovers is None:
        return found
    if leftovers.fixable:
        found.append(
            Finding(
                WARN,
                _("Settings of the fcitx5 edition are left on this account"),
                _("Remove the files the fcitx5 installer wrote, then log out and back in."),
                CLEAN_FCITX5,
            )
        )
    if leftovers.notes:
        lines = [_note_text(kind, path, command) for kind, path, command in leftovers.notes]
        found.append(Finding(WARN, _("fcitx5 settings that only you can change"), "\n".join(lines)))
    return found


def _note_text(kind, path, command):
    path = _short_path(path)
    if kind == fcitx5_leftovers.EDITED_ENVIRONMENT:
        return _("{} sends apps to fcitx5; remove those lines if you do not use fcitx5.").format(
            path
        )
    if kind == fcitx5_leftovers.EDITED_AUTOSTART:
        return _("{} starts fcitx5 at login; remove it if you do not use fcitx5.").format(path)
    if kind == fcitx5_leftovers.SYSTEM_STARTS_FCITX5:
        return _(
            "The fcitx5 package starts fcitx5 at login for every account. To stop it for this "
            "account only, run: {}"
        ).format(command)
    if kind == fcitx5_leftovers.IM_CONFIG_PICK and command:
        return _(
            "im-config still starts fcitx5 at login. If you do not use fcitx5, run: {}"
        ).format(command)
    if kind == fcitx5_leftovers.IM_CONFIG_PICK:
        return _("{} still starts fcitx5 at login; remove its run_im fcitx5 line.").format(path)
    return _(
        "IBus does not use the Input Method Panel extension the fcitx5 installer added: {}"
    ).format(command)


def _short_path(path):
    home = os.path.expanduser("~")
    return "~" + path[len(home) :] if home != "/" and path.startswith(home + "/") else path


def _restart_finding(title):
    return Finding(
        WARN,
        title,
        _("Restart IBus, or log out and back in, to start the installed version."),
        RESTART_IBUS,
        "ibus restart",
    )


def _source_findings(facts):
    if facts.in_gnome_sources is None:
        return _ibus_engine_findings(facts)
    if facts.in_gnome_sources:
        found = [Finding(OK, _("Ngó Sen is in the input sources"))]
        if facts.duplicate_layout:
            found.append(
                Finding(
                    INFO,
                    _("English (US) is also an input source"),
                    _(
                        "Ngó Sen switches to English with its own key, so one input source is enough."
                    ),
                    ONLY_NGOSEN,
                )
            )
        return found
    return [
        Finding(
            FAIL,
            _("Ngó Sen is not in the input sources"),
            _("Settings › Keyboard › Input Sources: add “Vietnamese (Ngó Sen)”."),
            ADD_SOURCE,
        )
    ]


def _ibus_engine_findings(facts):
    if facts.in_ibus_engines is None:
        return []
    if facts.in_ibus_engines:
        return [Finding(OK, _("Ngó Sen is in the IBus input methods"))]
    return [
        Finding(
            FAIL,
            _("Ngó Sen is not in the IBus input methods"),
            _("IBus Preferences (ibus-setup) › Input Method: add “Vietnamese (Ngó Sen)”."),
            ADD_ENGINE,
        )
    ]


def _engine_findings(facts):
    # Typing English with another source is normal, so this only says how to switch back.
    if (
        facts.current_engine in ("", ENGINE)
        or facts.in_gnome_sources is False
        or facts.in_ibus_engines is False
    ):
        return []
    # GNOME runs xkb:us::eng for every keyboard layout, so the name stays out of the title.
    title = _("Ngó Sen is not the input source in use")
    if not facts.gnome:
        fix = _("Switch to Ngó Sen from the IBus menu.")
    elif facts.switch_keys:
        fix = _("Switch to Ngó Sen with {}.").format(_(" or ").join(facts.switch_keys))
    else:
        fix = _("Switch to Ngó Sen from the input source menu in the top bar.")
    return [Finding(INFO, title, fix)]


def _variable_findings(facts):
    found = []
    for variable, apps in (("GTK_IM_MODULE", _("GTK apps")), ("QT_IM_MODULE", _("Qt apps"))):
        value = facts.env.get(variable, "")
        # The wayland module reaches IBus through the compositor.
        if value and value != "ibus" and not (value == "wayland" and facts.session == "wayland"):
            # GNOME connects apps to IBus itself; elsewhere the variable has to name it.
            if facts.gnome:
                fix = _("Remove {} from the session environment.").format(variable)
            else:
                fix = _("Set {} in the session environment.").format(f"{variable}=ibus")
            title = _("{apps} use another input method ({value})").format(apps=apps, value=value)
            found.append(Finding(FAIL, title, fix))
    # Apps that talk to IBus themselves on Wayland bypass GNOME Shell, and no click on them can be told
    # apart from a reset there.
    if facts.gnome and facts.session == "wayland" and facts.env.get("GTK_IM_MODULE") == "ibus":
        found.append(
            Finding(
                WARN,
                _("GTK apps bypass GNOME Shell: GNOME Wayland does not need GTK_IM_MODULE"),
                _("Remove {} from the session environment.").format("GTK_IM_MODULE"),
            )
        )
    if (
        facts.session == "x11"
        and facts.fcitx_gtk_module
        and not facts.fcitx_running
        and not facts.env.get("GTK_IM_MODULE")
    ):
        found.append(
            Finding(
                WARN,
                _("GTK apps may pick fcitx5, which is not running"),
                _("Set {} in the session environment, or remove fcitx5.").format(
                    "GTK_IM_MODULE=ibus"
                ),
            )
        )
    if facts.env.get("XMODIFIERS") == "@im=ibus" and facts.ibus_x11_stopped:
        found.append(
            Finding(
                WARN,
                _("Games and older X11 apps cannot reach IBus"),
                _("Log out and back in. Restarting IBus on GNOME stops ibus-x11, which they need."),
                START_IBUS_X11,
                _ibus_x11_script(),
            )
        )
    elif facts.env.get("XMODIFIERS") == "@im=ibus":
        found.append(Finding(OK, _("Older X11 apps use IBus")))
    elif facts.env.get("XMODIFIERS") == "@im=fcitx":
        found.append(
            Finding(
                WARN,
                _("Older X11 apps use fcitx5"),
                _("Set {} in the session environment.").format("XMODIFIERS=@im=ibus"),
            )
        )
    else:
        found.append(
            Finding(
                WARN,
                _("Older X11 apps (xterm, Alacritty) have no input method"),
                _("Set {} in the session environment.").format("XMODIFIERS=@im=ibus"),
            )
        )
    return found


def drops_forwarded_keys(version):
    """GNOME 50.0 to 50.3 drop the keys an input method sends on to the app (mutter#4853)."""
    match = re.match(r"50\.(\d+)$", version)
    return match is not None and int(match.group(1)) <= 3


# Users pick another charset by mistake and then report broken typing in terminals and browsers.
def _charset_findings(facts):
    if not facts.output_charset or facts.output_charset == "Unicode":
        return []
    title = _("Output charset is {charset}, not Unicode").format(charset=facts.output_charset)
    fix = _(
        "Most apps expect Unicode. With another charset, terminals and web pages can show stray "
        "tone marks or lose letters. Keep it only for an old document or app that needs it; "
        "otherwise choose Unicode under Advanced › Mode and charset."
    )
    return [Finding(INFO, title, fix)]


def _steam_findings(facts):
    if facts.steam == steam_launcher.MISSING:
        return []
    if facts.steam == steam_launcher.OURS:
        return [Finding(OK, _("Steam starts ready for Vietnamese"), action=RESET_STEAM)]
    if facts.steam == steam_launcher.ALREADY:
        return [Finding(OK, _("Steam starts ready for Vietnamese"))]
    title = _("The Steam window does not type Vietnamese yet")
    if facts.steam == steam_launcher.CUSTOM:
        # The user's own launcher stays as it is.
        text = _(
            "You have your own Steam launcher. Quit Steam fully, then start it with this command: {}"
        )
        return [Finding(INFO, title, text.format(f"{steam_launcher.LC_CTYPE} steam"))]
    return [
        Finding(
            INFO,
            title,
            _(
                "Press Set up Steam, then quit Steam fully and open it again. Games started from "
                "Steam get this setting too."
            ),
            SET_UP_STEAM,
        )
    ]


def _shell_findings(facts):
    if not facts.gnome:
        return []
    found = []
    version = facts.gnome_shell_version
    if (facts.direct_typing or facts.sen_apps) and drops_forwarded_keys(version):
        found.append(
            _forward_keys_finding(facts.forward_keys_state, version, facts.forward_keys_installed)
        )
    # On Wayland only the portal tells which app has the focus.
    if facts.session == "wayland" and not facts.has_gnome_portal:
        found.append(
            Finding(
                WARN,
                _("Ngó Sen cannot tell which app is in use"),
                _(
                    "Install xdg-desktop-portal-gnome, then log out and back in; fixes for single apps and the typing mode picked for each app need it."
                ),
            )
        )
    return found


def _forward_keys_finding(state, version, installed=True):
    if state == "ACTIVE":
        return Finding(OK, _("The fix for GNOME {} is on").format(version))
    title = _("Sen keeps the underline: GNOME {} drops the keys Ngó Sen sends").format(version)
    # Checked before the Shell's state, which can still list an extension an upgrade removed.
    if not installed:
        fix = _(
            "Sen keeps the underline because this package lacks the GNOME extension that fixes dropped keys. Update to GNOME 50.4 or later, or install Ngó Sen's IBus package from GitHub Releases."
        )
        return Finding(WARN, title, fix)
    # GNOME reads a newly installed extension only at login.
    if not state:
        fix = _("Log out and back in. If this stays, update Ngó Sen or update to GNOME 50.4.")
        return Finding(WARN, title, fix)
    fix = _("Turn on the fix: gnome-extensions enable {}. If keys still drop, log out and back in.")
    command = f"gnome-extensions enable {FORWARD_KEYS}"
    return Finding(WARN, title, fix.format(FORWARD_KEYS), ENABLE_FORWARD_KEYS, command)


def fix_label(action):
    return {
        START_IBUS: _("Start IBus"),
        RESTART_IBUS: _("Restart IBus"),
        START_IBUS_X11: _("Turn on"),
        ADD_SOURCE: _("Add Ngó Sen"),
        ADD_ENGINE: _("Add Ngó Sen"),
        ENABLE_FORWARD_KEYS: _("Turn on"),
        CLEAN_FCITX5: _("Remove"),
        ONLY_NGOSEN: _("Use only Ngó Sen"),
        SET_UP_STEAM: _("Set up Steam"),
        RESET_STEAM: _("Put back"),
    }[action]


def fixed_message(action, removed=()):
    if action == CLEAN_FCITX5:
        reset = fcitx5_leftovers.IM_CONFIG_CHANGE in removed
        paths = ", ".join(_short_path(p) for p in removed if p != fcitx5_leftovers.IM_CONFIG_CHANGE)
        if paths and reset:
            return _(
                "Removed {} and set im-config back to its default. Log out and back in."
            ).format(paths)
        if reset:
            return _("Set im-config back to its default. Log out and back in.")
        return _("Removed {}. Log out and back in.").format(paths)
    return {
        START_IBUS: _("Started IBus."),
        RESTART_IBUS: _("Restarted IBus."),
        START_IBUS_X11: _("Turned on. If a game still cannot type, reopen it."),
        ADD_SOURCE: _("Added Ngó Sen to the input sources."),
        # The IBus tray reads its list only when it starts.
        ADD_ENGINE: _(
            "Added Ngó Sen to the IBus input methods. If it is not in the IBus menu yet, log out and back in."
        ),
        ONLY_NGOSEN: _("Removed English (US) from the input sources."),
        ENABLE_FORWARD_KEYS: _("Turned on the GNOME extension."),
        SET_UP_STEAM: _("Set up Steam. Quit Steam fully, then open it from the app menu."),
        RESET_STEAM: _("Put the Steam launcher back. Quit Steam fully, then open it again."),
    }[action]


# IBus takes a moment to come back on the bus after starting.
SETTLE_MS = {START_IBUS: 1500, RESTART_IBUS: 1500, START_IBUS_X11: 500, ENABLE_FORWARD_KEYS: 500}
# A slow machine may need longer; check again this often before calling the fix failed.
RETRY_MS, RETRIES = 500, 8
# Restarting last, so it also picks up the input source just added.
FIX_ORDER = (
    CLEAN_FCITX5,
    START_IBUS,
    ADD_SOURCE,
    ADD_ENGINE,
    ONLY_NGOSEN,
    SET_UP_STEAM,
    RESET_STEAM,
    ENABLE_FORWARD_KEYS,
    START_IBUS_X11,
    RESTART_IBUS,
)


def ready(facts):
    """Whether IBus has Ngó Sen to type with: it knows the engine and an input source lists it.
    Typing English, with Ngó Sen or another source, does not count against it."""
    return (
        facts.ibus_running
        and facts.engine_known
        and facts.in_gnome_sources is not False
        and facts.in_ibus_engines is not False
    )


def summary(found, failed=frozenset()):
    """Heading and text above the steps; failed fixes have no button left."""
    problems = steps_left(found)
    if not problems:
        return _("This machine is ready"), _("Try typing in any app.")
    title = _("Steps left to fix: {}").format(len(problems))
    fixable = sum(1 for f in problems if f.action and f.action not in failed | MANUAL_ONLY)
    if fixable > 1:
        text = _(
            "Use the button on a step, or fix them all at once. Ngó Sen only changes this "
            "account's settings."
        )
    elif fixable:
        text = _("Use the button on the step. Ngó Sen only changes this account's settings.")
    else:
        text = _("Each step says what to do.")
    return title, text


def steps_left(found):
    return [f for f in found if f.level not in (OK, INFO)]


def failed_text(finding):
    if finding.action in (SET_UP_STEAM, RESET_STEAM):
        return _("Could not change the Steam launcher in {}.").format(
            _short_path(os.path.dirname(steam_launcher.user_launcher(os.environ)))
        )
    if finding.action == ONLY_NGOSEN:
        return (
            _("Could not fix this.")
            + " "
            + _("Settings › Keyboard › Input Sources: remove “English (US)”.")
        )
    if not finding.command:
        return finding.fix
    return _("Could not fix this.") + " " + finding.fix


def with_ngosen(sources):
    """The GNOME input sources once Ngó Sen is added after the others."""
    if ("ibus", ENGINE) in sources:
        return list(sources)
    return list(sources) + [("ibus", ENGINE)]


def run_fix(action, sources, config_dir=None):
    """Runs a step's fix. Returns (done, undo), where undo puts things back or is None.

    sources is an object with get() and set(list) for the GNOME input sources; config_dir is the
    engine's settings folder, where removing English (US) is marked as done.
    """
    if action == ADD_SOURCE:
        before = sources.get()
        if before is None or not sources.set(with_ngosen(before)):
            return False, None
        return True, lambda: _remove_ngosen(sources)
    if action == ADD_ENGINE:
        before = sources.ibus_engines()
        if before is None:
            return False, None
        # Added elsewhere since the check, so undoing must not take it away.
        if ENGINE in before:
            return True, None
        if not sources.set_ibus_engines(before + [ENGINE]):
            return False, None
        return True, lambda: _remove_engine(sources)
    if action == ONLY_NGOSEN:
        before = sources.get()
        if before is None or US_LAYOUT not in before:
            return False, None
        # Also kept after an undo, so the engine does not remove the source the user brought back.
        if config_dir and not _mark_layout_handled(config_dir):
            return False, None
        if not sources.set([s for s in before if s != US_LAYOUT]):
            return False, None
        return True, lambda: _add_back_layout(sources, before.index(US_LAYOUT))
    if action == RESTART_IBUS:
        return _succeeds(["ibus", "restart"]), None
    if action == START_IBUS:
        return _succeeds(["ibus", "start"]), None
    if action == START_IBUS_X11:
        script = _ibus_x11_script()
        # It runs on X11 only, and quits when the window was told to use Wayland.
        env = {k: v for k, v in os.environ.items() if k != "GDK_BACKEND"}
        return bool(script) and _succeeds([script], env), None
    if action == ENABLE_FORWARD_KEYS:
        if not _succeeds(["gnome-extensions", "enable", FORWARD_KEYS]):
            return False, None
        return True, lambda: _succeeds(["gnome-extensions", "disable", FORWARD_KEYS])
    if action == SET_UP_STEAM:
        return steam_launcher.set_up(os.environ), lambda: steam_launcher.take_back(os.environ)
    if action == RESET_STEAM:
        return steam_launcher.take_back(os.environ), lambda: steam_launcher.set_up(os.environ)
    return False, None


def _remove_ngosen(sources):
    # Only the added source goes, so changes made in GNOME Settings since then stay.
    current = sources.get()
    return current is not None and sources.set([s for s in current if s != ("ibus", ENGINE)])


def _remove_engine(sources):
    current = sources.ibus_engines()
    return current is not None and sources.set_ibus_engines([e for e in current if e != ENGINE])


def _mark_layout_handled(config_dir):
    try:
        os.makedirs(config_dir, exist_ok=True)
        with open(os.path.join(config_dir, LAYOUT_MARK), "a", encoding="utf-8"):
            return True
    except OSError:
        return False


def _add_back_layout(sources, index):
    current = sources.get()
    if current is None:
        return False
    if US_LAYOUT in current:
        return True
    return sources.set(current[:index] + [US_LAYOUT] + current[index:])


def _succeeds(cmd, env=None):
    # Not pipes: a daemon it starts keeps them open, and reading them would wait for it.
    out = subprocess.DEVNULL
    try:
        # Its own session, so a daemon it starts outlives the terminal this window came from.
        run = subprocess.run(
            cmd, stdout=out, stderr=out, timeout=10, start_new_session=True, env=env
        )
        return run.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


class Fixes:
    """What the check page's fix buttons are doing; the page only draws it."""

    def __init__(self, sources, env=None, config_dir=None):
        self.sources = sources
        self.config_dir = config_dir
        self.env = os.environ if env is None else env
        self.busy = set()
        self.failed = set()
        self.removed = []
        self._retries = 0

    def fixable(self, findings):
        """What "Fix all" runs."""
        skipped = self.failed | MANUAL_ONLY
        return [f.action for f in findings if f.action and f.action not in skipped]

    def run(self, actions):
        """Runs the fixes; returns (done, undos, ms to wait before checking again)."""
        done, undos = [], {}
        for action in sorted(actions, key=FIX_ORDER.index):
            if action == CLEAN_FCITX5:
                ok, undo, self.removed = fcitx5_leftovers.clean(self.env)
            else:
                ok, undo = run_fix(action, self.sources, self.config_dir)
            if not ok:
                self.failed.add(action)
                continue
            done.append(action)
            if undo:
                undos[action] = undo
        return done, undos, max((SETTLE_MS.get(a, 0) for a in done), default=0)

    def settle_again(self, done, findings):
        """ms to wait before checking again while a slow fix may still be taking effect, or 0."""
        left = {f.action for f in findings}
        slow = set(done) & set(SETTLE_MS)
        # ibus-x11 quits unless IBus is back on the bus, so it starts only now.
        if slow & {START_IBUS, RESTART_IBUS} and START_IBUS_X11 in left and START_IBUS not in left:
            if self._retries < RETRIES:
                run_fix(START_IBUS_X11, self.sources, self.config_dir)
            slow = slow | {START_IBUS_X11}
        # A restarted IBus shows as not running until it is back on the bus.
        if slow and left & (slow | {START_IBUS}) and self._retries < RETRIES:
            self._retries += 1
            return RETRY_MS
        self._retries = 0
        return 0

    def finish(self, done, undos, findings):
        """After checking again: the message to show and its undo, empty when nothing got fixed."""
        self.busy = set()
        left = {f.action for f in findings}
        # A fix that ran but left its step did not work.
        self.failed |= left & set(done)
        # While IBus is stopped only the start step shows, whatever these did.
        if START_IBUS in left:
            unproven = set(done) & {RESTART_IBUS, START_IBUS_X11}
            self.failed |= unproven
            left = left | unproven
        self.failed &= left
        fixed = [a for a in done if a not in left]
        if not fixed:
            return "", None
        steps_undone = [undos[a] for a in fixed if a in undos]
        message = " ".join(fixed_message(a, self.removed) for a in fixed)
        return message, self._undo(steps_undone) if steps_undone else None

    @staticmethod
    def _undo(undos):
        def undo():
            return all([step() for step in reversed(undos)])

        return undo


def version_line(facts):
    """Text under the summary, and the page to link when new versions do not reach this machine."""
    version = facts.ngosen_version or "?"
    if facts.update_repo == update_repo.ON:
        text = _(
            "Ngó Sen {}. This machine has the Ngó Sen repository on: new versions come with "
            "system updates."
        )
        return text.format(version), None
    if facts.update_repo == update_repo.OFF:
        text = _(
            "Ngó Sen {}. This machine does not have the Ngó Sen repository, so it gets no new "
            "versions; the problem you hit may already be fixed."
        )
        return text.format(version), UPDATE_GUIDE_URL
    return f"Ngó Sen {version}", None


MARKS = {OK: "OK", INFO: "i", WARN: "!", FAIL: "X"}
AI_HELP_URL = "https://github.com/ngosen/ngosen/blob/main/docs/ai-help.md"


def _report_header(facts):
    desktop = ":".join(facts.desktops) or "?"
    lines = [
        f"Ngó Sen {facts.ngosen_version or '?'}, IBus {facts.ibus_version or '?'}"
        + (f", engine {facts.current_engine}" if facts.current_engine else ""),
        f"{facts.distro or '?'}, {desktop}, {facts.session or '?'}",
        " ".join(f"{v}={facts.env.get(v) or '(unset)'}" for v in IM_VARIABLES)
        + (" (settings window)" if facts.env_from_window else " (input method)"),
    ]
    if facts.gnome_shell_version:
        line = f"GNOME Shell {facts.gnome_shell_version}"
        line += f", forward-keys: {facts.forward_keys_state or 'not found'}"
        line += f", portal: {'installed' if facts.has_gnome_portal else 'not installed'}"
        mode = "Sen" if facts.direct_typing else "underlined"
        lines.append(f"{line}, mode: {mode}, apps with their own mode: {facts.picked_apps}")
    repo = {update_repo.ON: "ngosen repo on", update_repo.OFF: "no ngosen repo"}
    lines.append("Updates: " + repo.get(facts.update_repo, "unknown"))
    return lines


def report(facts, findings, app_test=None):
    """Plain text for the bug report, which the user reviews before sending."""
    lines = _report_header(facts) + [""]
    lines += [f"[{MARKS[f.level]}] {f.title}" for f in findings] or ["[OK] no setup problem found"]
    if app_test:
        lines += ["", "App test: " + app_test.summary()]
    return "\n".join(lines)


def terminal_report(facts, found):
    """The report with each step's fix, for a terminal or an AI assistant."""
    lines = [f"# Ngó Sen (IBus) check. Guide for AI assistants: {AI_HELP_URL}"]
    lines += _report_header(facts) + [""]
    for f in found:
        lines.append(f"[{MARKS[f.level]}] {f.title}")
        if f.fix and f.level != OK:
            lines.append(f"    {f.fix}")
    return "\n".join(lines)


def issue_url(facts, text):
    query = {"template": "bug_report.yml", "setup": text}
    if facts.ngosen_version:
        query["version"] = facts.ngosen_version
    if facts.distro:
        query["distro"] = facts.distro
    return f"{ISSUE_URL}?{urlencode(query)}"


def collect(
    sources,
    ngosen_version="",
    env=None,
    proc="/proc",
    direct_typing=False,
    app_modes_file=None,
    toggle_key=False,
    output_charset="Unicode",
):
    env = dict(os.environ if env is None else env)
    facts = Facts(env={k: v for k, v in env.items() if k.startswith("XDG_")})
    session = session_environ(env, proc)
    facts.env.update({k: v for k, v in (session or env).items() if k in IM_VARIABLES})
    facts.env_from_window = not session
    facts.ngosen_version = ngosen_version
    facts.direct_typing = direct_typing
    facts.output_charset = output_charset
    facts.distro = _distro()
    owner = session_owner(env, proc)
    facts.ibus_running = owner == "ibus"
    facts.fcitx_owns_session = owner == "fcitx5"
    if facts.ibus_running:
        facts.ibus_version = _output(["ibus", "version"]).strip().removeprefix("IBus ")
        engines = _output(["ibus", "list-engine"])
        facts.engine_known = engine_listed(engines)
        facts.engine_list_read = bool(engine_names(engines))
        facts.current_engine = engine_in_use()
    modes = app_modes(_read(app_modes_file)) if app_modes_file else {}
    facts.picked_apps = len(modes)
    facts.sen_apps = sum(1 for mode in modes.values() if mode == SEN)
    facts.engine_replaced = runs_replaced_engine(proc)
    facts.ibus_x11_stopped = facts.ibus_running and ibus_x11_stopped(facts, proc)
    facts.fcitx_running = bool(_pids_named("fcitx5", proc))
    facts.fcitx_gtk_module = bool(_fcitx_gtk_modules())
    if facts.gnome:
        facts.gnome_shell_version = _output(["gnome-shell", "--version"]).strip()
        facts.gnome_shell_version = facts.gnome_shell_version.removeprefix("GNOME Shell ")
        info = _output(["gnome-extensions", "info", FORWARD_KEYS])
        facts.forward_keys_state = extension_state(info)
        facts.forward_keys_installed = extension_installed(env, info)
        facts.has_gnome_portal = has_gnome_portal(env)
        current = sources.get()
        facts.in_gnome_sources = None if current is None else ("ibus", ENGINE) in current
        facts.duplicate_layout = bool(
            toggle_key and facts.in_gnome_sources and US_LAYOUT in current
        )
        facts.switch_keys = switch_key_names(*sources.switch_keys())
    # IBus's own panel runs only where IBus keeps the list; Cinnamon 6.6 keeps its own, as GNOME does.
    elif facts.ibus_running and _pids_named("ibus-ui-gtk3", proc):
        engines = sources.ibus_engines()
        facts.in_ibus_engines = None if engines is None else ENGINE in engines
    facts.leftovers = fcitx5_leftovers.find(env)
    facts.steam = steam_launcher.state(env)
    facts.update_repo = update_repo.state()
    return facts


def _read(path):
    try:
        # The engine splits lines at \n only.
        with open(path, encoding="utf-8", errors="replace", newline="") as f:
            return f.read()
    except OSError:
        return ""


def app_modes(text):
    """The typing mode each app picked, read as the engine reads ngosen-app-rules.conf."""
    modes = {}
    for line in text.split("\n"):
        if not line or line[0] == "#":
            continue
        app, equals, number = line.partition("=")
        number = number.strip(INI_SPACE) if equals else ""
        if not (0 < len(number) <= 2 and all(c in "0123456789" for c in number)):
            continue
        app = mode_app_name(app.strip(INI_SPACE))
        mode = APP_MODE_NUMBERS.get(int(number))
        if mode and app:
            modes[app] = mode
    return modes


def mode_app_name(program):
    name = program
    while len(name) > len(".desktop") and name.endswith(".desktop"):
        name = name[: -len(".desktop")]
    # As the core names an IBus client: "gtk3-im:firefox", and a snap's "firefox_firefox".
    colon = name.find(":")
    if colon != -1 and name[:colon].endswith("-im"):
        name = name[colon + 1 :]
    underscore = name.find("_")
    if underscore != -1 and name[:underscore] == name[underscore + 1 :]:
        name = name[:underscore]
    return "" if name in NOT_APPS else name


def engine_in_use():
    """The engine ibus engine names, or empty when the command failed or printed something else."""
    code, out = _run(["ibus", "engine"])
    words = out.split()
    if code != 0 or len(words) != 1 or not re.fullmatch(r"[\w:.@+-]+", words[0]):
        return ""
    return words[0]


def switch_key_names(accelerators, xkb_options):
    """GNOME's switch-input-source keys and xkb layout toggles, written as the user reads them."""
    # XF86 keys are special keys most keyboards do not have.
    chords = [keys.accelerator(a) for a in accelerators if "XF86" not in a]
    chords += [keys.xkb_toggle(option) for option in xkb_options]
    names = []
    for chord in chords:
        name = chord and keys.label(keys.value(chord))
        if name and name not in names:
            names.append(name)
    return names


def extension_state(text):
    """The State line of gnome-extensions info, which prints nothing for an unknown extension."""
    match = re.search(r"^\s*State:\s*(.+?)\s*$", text, re.M)
    return match.group(1) if match else ""


def _data_dirs(env):
    home = env.get("XDG_DATA_HOME") or os.path.join(env.get("HOME", ""), ".local", "share")
    return [
        d
        for d in [home]
        + (env.get("XDG_DATA_DIRS") or "/usr/local/share").split(":")
        + ["/usr/share"]
        if d
    ]


def has_gnome_portal(env):
    """Whether xdg-desktop-portal-gnome is installed, which D-Bus starts when asked."""
    name = "dbus-1/services/org.freedesktop.impl.portal.desktop.gnome.service"
    return any(os.path.exists(os.path.join(d, name)) for d in _data_dirs(env))


def extension_installed(env, info=""):
    """Whether the forward-keys extension is on disk, for the system or the user."""
    # The Shell's path first: this process may not share the Shell's data dirs. A stale path
    # falls back to the scan, which can still find a system copy.
    match = re.search(r"^\s*Path:\s*(.+?)\s*$", info, re.M)
    if match and os.path.exists(os.path.join(match.group(1), "metadata.json")):
        return True
    name = os.path.join("gnome-shell", "extensions", FORWARD_KEYS, "metadata.json")
    return any(os.path.exists(os.path.join(d, name)) for d in _data_dirs(env))


def engine_listed(text):
    """Whether ibus list-engine names Ngó Sen; a list that could not be read does not count."""
    names = engine_names(text)
    return not names or ENGINE in names


def engine_names(text):
    """Engine names in what ibus list-engine prints: an indented "name - long name" each."""
    return re.findall(r"^\s+(\S+) - ", text, re.M)


def _distro():
    try:
        with open("/etc/os-release", encoding="utf-8") as f:
            for line in f:
                if line.startswith("PRETTY_NAME="):
                    return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return ""


def _output(cmd):
    return _run(cmd)[1]


def _run(cmd):
    """(exit status, stdout); a command that could not run counts as failed."""
    env = {**os.environ, "LC_ALL": "C"}
    try:
        done = subprocess.run(cmd, capture_output=True, text=True, timeout=3, env=env)
    except (OSError, subprocess.SubprocessError):
        return -1, ""
    return done.returncode, done.stdout


def _fcitx_gtk_modules():
    patterns = (
        "/usr/lib*/gtk-[34].0/*/immodules/*fcitx5*.so",
        "/usr/lib/*/gtk-[34].0/*/immodules/*fcitx5*.so",
    )
    return [path for pattern in patterns for path in glob.glob(pattern)]


def is_program(comm, name):
    """Whether comm, a process name as the kernel cuts it, is the program called name.

    NixOS moves a program it wraps to .name-wrapped.
    """
    return comm == name or comm == f".{name}-wrapped"[:15]


def _pids_named(name, proc="/proc"):
    """Directories under proc of this user's processes called name."""
    try:
        pids = [p for p in os.listdir(proc) if p.isdigit()]
    except OSError:
        return []
    uid = os.getuid()
    found = []
    for pid in pids:
        path = os.path.join(proc, pid)
        try:
            if os.stat(path).st_uid != uid:
                continue
            # Any process can pick a name that is not UTF-8.
            with open(os.path.join(path, "comm"), encoding="utf-8", errors="replace") as f:
                if is_program(f.read().strip(), name):
                    found.append(path)
        except OSError:
            continue
    return found


def _machine_id():
    for path in ("/var/lib/dbus/machine-id", "/etc/machine-id"):
        try:
            with open(path, encoding="utf-8") as f:
                return f.read().strip()
        except OSError:
            continue
    return ""


def _ibus_address_name(env):
    """Display part of the address file name, as IBus builds it."""
    if env.get("WAYLAND_DISPLAY"):
        return "unix-" + env["WAYLAND_DISPLAY"]
    host, _sep, rest = env.get("DISPLAY", ":0").partition(":")
    return f"{host or 'unix'}-{rest.split('.')[0] or '0'}"


def _address_pid(env, machine_id=None):
    """The pid in this session's IBus address file; None when there is no such file."""
    path = env.get("IBUS_ADDRESS_FILE")
    if not path:
        config_home = env.get("XDG_CONFIG_HOME") or os.path.join(env.get("HOME", ""), ".config")
        name = f"{machine_id or _machine_id()}-{_ibus_address_name(env)}"
        path = os.path.join(config_home, "ibus", "bus", name)
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            match = re.search(r"^IBUS_DAEMON_PID=(\d+)", f.read(), re.M)
    except FileNotFoundError:
        return None
    except OSError:
        return ""
    return match.group(1) if match else ""


def session_owner(env, proc="/proc", machine_id=None):
    """Which of ibus or fcitx5 wrote its running pid into this session's IBus address file.

    fcitx5 writes its own pid there when it takes the session. Empty when neither does.
    """
    pid = _address_pid(env, machine_id)
    if pid is None:
        # IBus started with IBUS_ADDRESS or under another display name writes no file found here.
        return "ibus" if _pids_named("ibus-daemon", proc) else ""
    return _owner_of(pid, proc)


def _owner_of(pid, proc):
    if not pid:
        return ""
    try:
        with open(os.path.join(proc, pid, "comm"), encoding="utf-8", errors="replace") as f:
            comm = f.read().strip()
    except OSError:
        return ""
    if is_program(comm, "ibus-daemon"):
        return "ibus"
    return "fcitx5" if is_program(comm, "fcitx5") else ""


def session_environ(env, proc="/proc", machine_id=None):
    """The environment the input method of this session started with; empty when it cannot be read.

    The desktop starts it at login like the apps; the settings window may come from a terminal.
    """
    pid = _address_pid(env, machine_id)
    # A stale address file can name a pid another program now has.
    if not _owner_of(pid, proc):
        return {}
    try:
        with open(os.path.join(proc, pid, "environ"), "rb") as f:
            data = f.read()
    except OSError:
        return {}
    pairs = (item.decode("utf-8", "replace").partition("=") for item in data.split(b"\0") if item)
    return {name: value for name, _sep, value in pairs if name}


def _ibus_x11_script():
    """The script GNOME runs for ibus-x11, from the folders it searches."""
    folders = os.environ.get("XDG_CONFIG_DIRS") or "/etc/xdg"
    for folder in folders.split(":"):
        for path in sorted(glob.glob(os.path.join(folder, XWAYLAND_IBUS_SCRIPTS))):
            if os.access(path, os.X_OK):
                return path
    return ""


def ibus_x11_stopped(facts, proc="/proc"):
    """Whether X11 apps run on GNOME Wayland without the ibus-x11 GNOME started for them.

    Before the first X11 app opens there is no Xwayland, and so no ibus-x11 either.
    """
    return bool(
        facts.gnome
        and facts.session == "wayland"
        and _ibus_x11_script()
        and _pids_named("Xwayland", proc)
        and not _pids_named("ibus-x11", proc)
    )


def runs_replaced_engine(proc="/proc"):
    """Whether the running engine is a program an update has replaced.

    Updating the package does not restart the engine, so it keeps typing with the old code.
    """
    # The kernel keeps the first 15 characters of a program name.
    for path in _pids_named("ibus-engine-ngosen"[:15], proc):
        try:
            if os.readlink(os.path.join(path, "exe")).endswith(" (deleted)"):
                return True
        except OSError:
            continue
    return False
