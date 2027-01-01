# Types into the engine through a real ibus-daemon, as an IBus client that keeps the text a simple
# app would show. The daemon commits the preedit itself on reset and focus out, as an app does when
# the engine asks for it. Run by run-with-daemon.sh.
import ctypes
import glob
import itertools
import os
import re
import struct
import sys
import threading
import time
import warnings

import gi

gi.require_version("IBus", "1.0")
from gi.repository import Gio, GLib, GObject, IBus  # noqa: E402

failures = 0

# PyGObject reports GLib criticals as Python warnings. One here means the test touched a freed
# object, which only sometimes crashes, so it fails every time instead.
glib_warnings = []
warnings.showwarning = lambda message, *_args, **_kwargs: glib_warnings.append(str(message))

# IBus checks the text or property it passed to a signal once the handlers return, and frees it if
# it is still floating. PyGObject takes that floating reference and drops it with the Python
# object, so the check would read freed memory unless the test keeps the object.
kept = []


def listen(ic, signal, handler):
    def keep(*args):
        kept.extend(arg for arg in args if isinstance(arg, GObject.Object) and arg is not ic)
        return handler(*args)

    ic.connect(signal, keep)


def pump(ms):
    context = GLib.MainContext.default()
    end = time.monotonic() + ms / 1000
    while time.monotonic() < end:
        context.iteration(False)
        time.sleep(0.001)


# A slow runner can take longer than a fixed wait to reload the settings file.
def pump_until(done, ms):
    context = GLib.MainContext.default()
    end = time.monotonic() + ms / 1000
    while not done() and time.monotonic() < end:
        context.iteration(False)
        time.sleep(0.001)


def file_has(path, text):
    try:
        with open(path) as f:
            return text in f.read()
    except FileNotFoundError:
        return False


def connect():
    IBus.init()
    end = time.monotonic() + 10
    while time.monotonic() < end:
        bus = IBus.Bus()
        if bus.is_connected():
            return bus
        time.sleep(0.1)
    sys.exit("cannot connect to ibus-daemon")


bus = connect()

# Telex and VNI expect US keys, and GNOME applies no layout for "default".
(engine_desc,) = bus.get_engines_by_names(["ngosen"])
if engine_desc.get_layout() != "us":
    sys.exit(f"the engine asks for layout {engine_desc.get_layout()!r}, not us")

xlib = ctypes.CDLL("libX11.so.6")
xtst = ctypes.CDLL("libXtst.so.6")
xlib.XOpenDisplay.restype = ctypes.c_void_p
xlib.XOpenDisplay.argtypes = [ctypes.c_char_p]
xlib.XFlush.argtypes = [ctypes.c_void_p]
xtst.XTestFakeButtonEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
# The private X server run-with-daemon.sh starts, where the engine watches clicks.
no_x = bool(os.environ.get("NGOSEN_TEST_NO_X"))
display = None if no_x else xlib.XOpenDisplay(None)
if not no_x and not display:
    sys.exit("cannot open the X display")


def click():
    xtst.XTestFakeButtonEvent(display, 1, True, 0)
    xtst.XTestFakeButtonEvent(display, 1, False, 0)
    xlib.XFlush(display)
    pump(100)


class App:
    # False while the app has left focus: GNOME Shell then sends IBus no keys, and ibus-daemon would take
    # one as a sign that focus is back.
    focused = True

    # app_commits: the app commits the preedit itself on reset and focus out, as the GTK modules of
    # IBus do; otherwise ibus-daemon does it for the app.
    def __init__(
        self,
        name,
        purpose=IBus.InputPurpose.FREE_FORM,
        app_commits=False,
        hints=0,
        surrounding=True,
        qt_through_shell=False,
        resets_after_key=False,
        reports_anchor=True,
    ):
        self.text = ""
        self.commits = []
        self.preedit = ""
        self.preedits = []
        # GNOME Shell turns a deletion into bytes using the text the app last reported. Qt on Wayland
        # sends no text right after a deletion, only after the next commit.
        self.qt_through_shell = qt_through_shell
        # Firefox on X11 resets the input context after each key the engine lets through.
        self.resets_after_key = resets_after_key
        # The GTK 3 module reports the cursor alone, with no selection.
        self.reports_anchor = reports_anchor
        # A terminal passes a committed DEL to the shell, which erases a character with it.
        self.terminal = purpose == IBus.InputPurpose.TERMINAL
        self.reported = ""
        # None keeps the cursor at the end of the text; select() moves it and sets an anchor.
        self.cursor = None
        self.anchor = None
        self.preedit_mode = IBus.PreeditFocusMode.CLEAR
        self.passed = []
        # Commits and forwarded presses in the order the app gets them.
        self.events = []
        self.requests = 0
        self.app_commits = app_commits
        self.ic = bus.create_input_context(name)
        caps = IBus.Capabilite.FOCUS | IBus.Capabilite.PREEDIT_TEXT
        if surrounding:
            caps |= IBus.Capabilite.SURROUNDING_TEXT
        self.ic.set_capabilities(caps)
        listen(self.ic, "commit-text", self.on_commit)
        listen(self.ic, "delete-surrounding-text", self.on_delete)
        listen(self.ic, "require-surrounding-text", self.on_require)
        listen(self.ic, "forward-key-event", self.on_forward)
        if app_commits:
            self.ic.set_client_commit_preedit(True)
            listen(self.ic, "update-preedit-text-with-mode", self.on_preedit_with_mode)
        else:
            listen(self.ic, "update-preedit-text", self.on_preedit)
        listen(self.ic, "hide-preedit-text", self.on_hide_preedit)
        self.ic.set_content_type(purpose, hints)
        self.ic.focus_in()
        # An input context of a plain client cannot pick its own engine.
        bus.set_global_engine("ngosen")
        pump(500)
        engine = self.ic.get_engine()
        if engine is None or engine.get_name() != "ngosen":
            sys.exit("the engine did not start")
        self.report()

    def report(self):
        self.reported = self.text
        n = len(self.reported) if self.cursor is None else self.cursor
        anchor = self.anchor if self.cursor is not None and self.reports_anchor else n
        self.ic.set_surrounding_text(IBus.Text.new_from_string(self.reported), n, anchor)

    def select(self, start, end):
        self.cursor, self.anchor = end, start
        self.report()
        pump(200)

    # Text typed or committed replaces the selection, as in a text field.
    def insert(self, text):
        if self.cursor is None:
            self.text += text
            return
        start, end = sorted((self.cursor, self.anchor))
        self.text = self.text[:start] + text + self.text[end:]
        self.cursor = self.anchor = start + len(text)

    def backspace(self):
        if self.cursor is None:
            self.text = self.text[:-1]
        elif self.cursor != self.anchor:
            self.insert("")
        elif self.cursor > 0:
            self.text = self.text[: self.cursor - 1] + self.text[self.cursor :]
            self.cursor = self.anchor = self.cursor - 1

    def on_commit(self, _ic, text):
        self.commits.append(text.get_text())
        self.events.append(("commit", text.get_text()))
        if self.terminal:
            for part in re.split("(\x7f)", text.get_text()):
                if part == "\x7f":
                    self.backspace()
                else:
                    self.insert(part)
        else:
            self.insert(text.get_text())
        self.report()

    def on_delete(self, _ic, offset, count):
        if self.cursor is not None:
            start = self.cursor + offset
            self.text = self.text[:start] + self.text[start + count :]
            self.cursor = self.anchor = start
            self.report()
            return
        if self.qt_through_shell:
            end = len(self.reported) + offset + count
            size = len(self.reported[end - count : end].encode())
            count = len(self.text.encode()[-size:].decode(errors="replace"))
            offset = -count
        start = len(self.text) + offset
        self.text = self.text[:start] + self.text[start + count :]
        if not self.qt_through_shell:
            self.report()

    def on_require(self, _ic):
        self.requests += 1

    def on_forward(self, _ic, keyval, keycode, state):
        if not state & IBus.ModifierType.RELEASE_MASK:
            self.events.append(("forward", IBus.keyval_name(keyval), keycode))
        if keyval == IBus.KEY_BackSpace and not state & IBus.ModifierType.RELEASE_MASK:
            self.backspace()
            self.report()

    def on_preedit(self, _ic, text, _cursor, visible):
        self.preedit = text.get_text() if visible else ""
        if self.preedit:
            self.preedits.append(self.preedit)

    def on_preedit_with_mode(self, _ic, text, _cursor, visible, mode):
        self.preedit = text.get_text() if visible else ""
        if self.preedit:
            self.preedits.append(self.preedit)
        self.preedit_mode = mode

    def on_hide_preedit(self, _ic):
        self.preedit = ""

    def commit_preedit(self):
        if self.app_commits and self.preedit and self.preedit_mode == IBus.PreeditFocusMode.COMMIT:
            self.commits.append(self.preedit)
            self.text += self.preedit
            self.preedit = ""

    def reset(self):
        self.commit_preedit()
        self.ic.reset()
        pump(200)

    # Asks like GTK does by default: the reply comes through the main loop in order with the commits
    # sent before it. A blocking call would see the reply before those commits.
    def key(self, keyval, state=0):
        replies = []

        def done(ic, result):
            handled = ic.process_key_event_async_finish(result)
            replies.append(handled)
            if not handled:
                self.passed.append(IBus.keyval_name(keyval))
                char = IBus.keyval_to_unicode(keyval)
                if keyval in (IBus.KEY_Return, IBus.KEY_KP_Enter):
                    self.text += "\n"
                elif keyval == IBus.KEY_BackSpace:
                    self.backspace()
                elif char and char != "\0":
                    self.insert(char)
                self.report()
                if self.resets_after_key:
                    ic.reset()

        self.ic.process_key_event_async(keyval, 0, state, -1, None, done)
        end = time.monotonic() + 5
        while not replies and time.monotonic() < end:
            GLib.MainContext.default().iteration(True)
        if self.focused:
            self.ic.process_key_event(keyval, 0, state | IBus.ModifierType.RELEASE_MASK)
        pump(40)

    # Presses keys without waiting for the engine between them, as a fast typist does.
    def burst(self, presses):
        replies = []
        for keyval, keycode in presses:
            self.ic.process_key_event_async(
                keyval,
                keycode,
                0,
                -1,
                None,
                lambda ic, result: replies.append(ic.process_key_event_async_finish(result)),
            )
        end = time.monotonic() + 5
        while len(replies) < len(presses) and time.monotonic() < end:
            GLib.MainContext.default().iteration(True)
        for keyval, keycode in presses:
            self.ic.process_key_event(keyval, keycode, IBus.ModifierType.RELEASE_MASK)
        pump(300)

    def type(self, keys):
        for c in keys:
            # A keyboard sends a capital with Shift held.
            self.key(IBus.unicode_to_keyval(c), IBus.ModifierType.SHIFT_MASK if c.isupper() else 0)
        pump(200)

    def tap_ctrl(self):
        self.ic.process_key_event(IBus.KEY_Control_L, 0, 0)
        self.ic.process_key_event(
            IBus.KEY_Control_L, 0, IBus.ModifierType.CONTROL_MASK | IBus.ModifierType.RELEASE_MASK
        )
        pump(200)

    def close(self):
        self.commit_preedit()
        self.ic.focus_out()
        pump(200)


# The parts of GNOME Shell the engine asks about forwarded keys, on the session bus of the test.
SHELL_INTERFACES = """<node>
  <interface name="org.gnome.Shell">
    <property name="ShellVersion" type="s" access="read"/>
    <property name="OverviewActive" type="b" access="read"/>
  </interface>
  <interface name="org.gnome.Shell.Introspect">
    <method name="GetRunningApplications">
      <arg type="a{sa{sv}}" direction="out"/>
    </method>
  </interface>
  <interface name="org.gnome.Shell.Extensions">
    <method name="GetExtensionInfo">
      <arg type="s" direction="in"/><arg type="a{sv}" direction="out"/>
    </method>
    <method name="EnableExtension">
      <arg type="s" direction="in"/><arg type="b" direction="out"/>
    </method>
    <signal name="ExtensionStateChanged"><arg type="s"/><arg type="a{sv}"/></signal>
  </interface>
</node>"""
EXTENSION_ACTIVE = 1.0
EXTENSION_INACTIVE = 2.0


class FakeShell:
    def __init__(self):
        self.version = None
        self.state = None
        self.enable_calls = 0
        self.version_reads = 0
        self.info_fails = False
        self.owner = 0
        self.overview = False
        # The app ids GetRunningApplications lists, the focused one first.
        self.apps = []
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        # Its replacement needs a newer GLib than the oldest system supported.
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            for interface in Gio.DBusNodeInfo.new_for_xml(SHELL_INTERFACES).interfaces:
                path = "/org/gnome/Shell"
                if interface.name == "org.gnome.Shell.Introspect":
                    path += "/Introspect"
                self.bus.register_object(path, interface, self.on_method, self.on_property, None)

    def on_property(self, _bus, _sender, _path, _interface, name):
        if name == "OverviewActive":
            return GLib.Variant("b", self.overview)
        self.version_reads += 1
        return GLib.Variant("s", self.version)

    def running_apps(self):
        focused = {"active-on-seats": GLib.Variant("as", ["seat0"])}
        return {app: focused if i == 0 else {} for i, app in enumerate(self.apps)}

    def set_overview(self, active):
        self.overview = active
        self.bus.emit_signal(
            None,
            "/org/gnome/Shell",
            "org.freedesktop.DBus.Properties",
            "PropertiesChanged",
            GLib.Variant(
                "(sa{sv}as)", ("org.gnome.Shell", {"OverviewActive": GLib.Variant("b", active)}, [])
            ),
        )
        pump(300)

    def info(self):
        return {} if self.state is None else {"state": GLib.Variant("d", self.state)}

    def on_method(self, _bus, _sender, _path, _interface, method, _args, invocation):
        if method == "GetRunningApplications":
            invocation.return_value(GLib.Variant("(a{sa{sv}})", (self.running_apps(),)))
        elif method == "GetExtensionInfo" and self.info_fails:
            invocation.return_dbus_error("org.freedesktop.DBus.Error.Failed", "busy")
        elif method == "GetExtensionInfo":
            invocation.return_value(GLib.Variant("(a{sv})", (self.info(),)))
        else:
            self.enable_calls += 1
            invocation.return_value(GLib.Variant("(b)", (True,)))
            self.set_extension(EXTENSION_ACTIVE)

    def start(self, version, state):
        self.stop()
        self.version = version
        self.state = state
        self.owner = Gio.bus_own_name_on_connection(
            self.bus, "org.gnome.Shell", Gio.BusNameOwnerFlags.NONE, None, None
        )
        pump(300)

    def stop(self):
        if self.owner:
            Gio.bus_unown_name(self.owner)
            self.owner = 0
            pump(300)

    def set_extension(self, state):
        self.state = state
        self.bus.emit_signal(
            None,
            "/org/gnome/Shell",
            "org.gnome.Shell.Extensions",
            "ExtensionStateChanged",
            GLib.Variant("(sa{sv})", ("forward-keys@ngosen.github.io", self.info())),
        )
        pump(300)


# GNOME's portal asks the Shell for the running apps whenever the focused one changes, from a
# connection of its own.
class FakePortal:
    def __init__(self):
        address = Gio.dbus_address_get_for_bus_sync(Gio.BusType.SESSION, None)
        flags = (
            Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT
            | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION
        )
        self.bus = Gio.DBusConnection.new_for_address_sync(address, flags, None, None)
        self.owner = 0

    def start(self):
        self.owner = Gio.bus_own_name_on_connection(
            self.bus,
            "org.freedesktop.impl.portal.desktop.gnome",
            Gio.BusNameOwnerFlags.NONE,
            None,
            None,
        )
        pump(300)

    def stop(self):
        if self.owner:
            Gio.bus_unown_name(self.owner)
            self.owner = 0
            pump(300)

    def focus(self, *apps):
        shell.apps = list(apps)
        self.bus.call(
            "org.gnome.Shell",
            "/org/gnome/Shell/Introspect",
            "org.gnome.Shell.Introspect",
            "GetRunningApplications",
            None,
            GLib.VariantType("(a{sa{sv}})"),
            Gio.DBusCallFlags.NONE,
            2000,
            None,
            # Without a callback GDBus tells the Shell no reply is wanted.
            lambda bus, result: bus.call_finish(result),
        )
        pump(300)


def check(ok, what, got):
    global failures
    if not ok:
        failures += 1
        print(f"FAIL {what}: {got!r}")


# The IBus panel of desktops other than GNOME (ibus-ui-gtk3): while no field has the focus, IBus
# focuses its context named "fake" and sends the engine's menu and notices here.
# The panel of desktops other than GNOME (ibus-ui-gtk3) as far as the tray menu goes. One per run:
# a second object at the panel path is not exported, and older IBus crashes on it.
class TrayPanel(IBus.PanelService):
    def __init__(self):
        super().__init__(connection=bus.get_connection(), object_path=IBus.PATH_PANEL)
        self.symbols = []
        self.app_item = None
        self.notices = []
        self.tables = 0

    def do_register_properties(self, props):
        i = 0
        while props.get(i) is not None:
            self.do_update_property(props.get(i))
            i += 1

    def do_update_property(self, prop):
        if prop.get_key() == "InputMode":
            self.symbols.append(prop.get_symbol().get_text())
        if prop.get_key() == "AppSettings":
            self.app_item = prop.get_visible()

    def do_update_auxiliary_text(self, text, visible):
        if visible and text.get_text():
            self.notices.append(text.get_text())

    def do_update_lookup_table(self, _table, visible):
        if visible:
            self.tables += 1


def logs_after(action, line):
    start = os.path.getsize(log_path)
    action()
    with open(log_path, "rb") as f:
        f.seek(start)
        return line.encode() in f.read()


def finish():
    check(
        glib_warnings == [], "GLib warnings", glib_warnings[:3] + [f"{len(glib_warnings)} in all"]
    )
    if failures == 0:
        print("all IBus daemon checks passed")
    sys.exit(1 if failures else 0)


config_dir = os.path.join(os.environ["XDG_CONFIG_HOME"], "ngosen")
user_dictionary = os.path.join(os.environ["XDG_DATA_HOME"], "ngosen", "vietnamese.cm.dict")
settings_path = os.path.join(config_dir, "ngosen.conf")


# As the settings window saves: a temporary file renamed over the old one.
english_mark_path = os.path.join(os.environ["XDG_STATE_HOME"], "ngosen", "english")


def app_switch_of(name):
    path = os.path.join(config_dir, "ngosen-app-switch.conf")
    if not os.path.exists(path):
        return None
    with open(path) as f:
        text = f.read()
    marker = "App=" + name + "\n"
    if marker not in text:
        return None
    return text.split(marker, 1)[1].split("\n", 1)[0]


def write_file(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w") as f:
        f.write(text)
    os.replace(path + ".tmp", path)
    pump(1000)


def set_setting(key, value):
    with open(settings_path) as f:
        lines = [line for line in f.read().splitlines() if not line.startswith(key + "=")]
    write_file(settings_path, "\n".join(lines + [f"{key}={value}"]) + "\n")


# The engine writes the settings file when it first starts.
App("first-run").close()
with open(settings_path) as f:
    check(
        "EnableDictionary=False" in f.read(),
        "settings: the first run writes every key",
        settings_path,
    )
with open(settings_path) as f:
    check("DirectTyping=True" in f.read(), "settings: Sen is the default", settings_path)
with open(settings_path) as f:
    check(
        "AutoCapitalizeAfterPunctuation=False" in f.read(),
        "settings: a new install leaves capitals off, as in fcitx5",
        settings_path,
    )
# Off for a new install, as in fcitx5; the checks below were written with them on.
NEW_DEFAULTS_OFF = ("FixTypos", "ChatShorthand", "ShowModeTeencode", "ShowModeVim", "ShowModeLatex")
with open(settings_path) as f:
    first_run = f.read()
check(
    all(f"{key}=False" in first_run for key in NEW_DEFAULTS_OFF),
    "settings: a new install has fixing, chat abbreviations and the menu switches off",
    settings_path,
)
for key in NEW_DEFAULTS_OFF:
    set_setting(key, "True")


def ask_engine(command, argument=""):
    """Asks as the settings window does; (status, text), or None when no answer came."""
    folder = os.path.join(os.environ["XDG_STATE_HOME"], "ngosen")
    suffix = f"{time.monotonic_ns()}"
    answer = os.path.join(folder, "answer-" + suffix)
    write_file(os.path.join(folder, "ask-" + suffix), f"{command}\n{argument}")
    pump_until(lambda: os.path.exists(answer), 5000)
    if not os.path.exists(answer):
        return None
    with open(answer) as f:
        status, _, text = f.read().partition("\n")
    os.remove(answer)
    return status, text


# Đoán dấu and the chat abbreviations need their tables, which only this run of the test loads.
if os.environ.get("NGOSEN_TEST_BIAN"):
    # The box for learners goes to the app, as GNOME Shell takes it.
    def bian_app(name, **options):
        app = App(name, **options)
        app.ic.set_capabilities(
            IBus.Capabilite.FOCUS
            | IBus.Capabilite.PREEDIT_TEXT
            | IBus.Capabilite.SURROUNDING_TEXT
            | IBus.Capabilite.LOOKUP_TABLE
            | IBus.Capabilite.AUXILIARY_TEXT
        )
        app.box = ""
        listen(
            app.ic,
            "update-auxiliary-text",
            lambda _ic, text, visible: setattr(app, "box", text.get_text() if visible else ""),
        )
        app.ic.connect("hide-auxiliary-text", lambda _ic: setattr(app, "box", ""))
        return app

    # Underlined, the space after a word waits in the preedit for the next one.
    def shown(app):
        return app.text + app.preedit

    set_setting("InputMethod", "BiAn")
    for direct in ("True", "False"):
        mode = "Sen" if direct == "True" else "preedit"
        set_setting("DirectTyping", direct)
        set_setting("BiAnHints", "Pause")
        app = bian_app("bian-words-" + mode)
        app.type("vvtj nam kkg ")
        check(shown(app) == "việt nam không ", f"BiAn, {mode}: words", shown(app))
        app.type("v")
        pump_until(lambda: app.box, 5000)
        box = app.box
        check("Sau v, nguyên âm" in box, f"BiAn, {mode}: a pause shows the box", box)
        check(
            "[" in box and not any(c < " " and c != "\n" for c in box),
            f"BiAn, {mode}: keys are marked with characters a panel can draw",
            box,
        )
        app.type("vtj ")
        check(
            (app.box, shown(app)) == ("", "việt nam không việt "),
            f"BiAn, {mode}: the box goes when the word ends",
            (app.box, shown(app)),
        )
        app.close()

        set_setting("BiAnHints", "Always")
        app = bian_app("bian-box-" + mode)
        app.type("kkg")
        check(app.box != "", f"BiAn, {mode}: the box is always there", app.box)
        app.key(IBus.KEY_Return)
        pump(200)
        check(
            (app.box, app.text, app.passed[-1:]) == ("", "không\n", ["Return"]),
            f"BiAn, {mode}: Enter ends the word once, reaches the app and hides the box",
            (app.box, app.text, app.passed),
        )
        app.type("v")
        check(app.box != "", f"BiAn, {mode}: the box comes back", app.box)
        app.key(IBus.KEY_grave)
        pump(200)
        check("nguyên âm" not in app.box, f"BiAn, {mode}: the mode menu has its place", app.box)
        app.key(IBus.KEY_Escape)
        pump(200)
        app.close()
    set_setting("DirectTyping", "True")
    app = bian_app("bian-password", purpose=IBus.InputPurpose.PASSWORD)
    app.type("vvtj ")
    check((app.text, app.box) == ("vvtj ", ""), "BiAn: a password stays as typed", app.text)
    app.close()
    set_setting("BiAnHints", "Off")
    set_setting("BiAnLevel", "2")
    app = bian_app("bian-level")
    app.type("k y  ")
    check((app.text, app.box) == ("không anh ", ""), "BiAn: level 2, no box", (app.text, app.box))
    app.close()
    finish()

if os.environ.get("NGOSEN_TEST_GUESS"):
    # Fixing slipped keys leaves words typed without marks as they are.
    app = App("gedit")
    app.type("toi di hoc xem phmi ")
    check(app.text == "toi di hoc xem phim ", "fixing: on, without Đoán dấu", app.text)
    app.key(IBus.KEY_BackSpace)
    pump(200)
    check(
        app.text == "toi di hoc xem phim",
        "fixing: Backspace after the space takes only the space",
        app.text,
    )
    app.close()

    set_setting("GuessDiacritics", "True")
    pump(500)
    app = App("gedit")
    app.type("toi di hoc ")
    check(app.text == "toi đi học ", "guess: marks after the first word", app.text)
    # The core counts IBus's text reports as late, so it takes nothing back that it cannot check.
    app.key(IBus.KEY_BackSpace)
    pump(200)
    check(
        app.text == "toi đi học", "guess: Backspace after the space takes only the space", app.text
    )
    app.close()

    app = App("gedit")
    app.type("ko ")
    check(app.text == "không ", "chat abbreviations: ko expands", app.text)
    app.close()

    status = ask_engine("DiacriticsStatus")
    check(
        status is not None and status[0] == "loaded",
        "guess: the settings window learns the table is loaded",
        status,
    )
    saved = ask_engine("SaveLearned")
    check(
        saved is not None and saved[0] in ("saved", "unchanged"),
        "guess: the settings window can save what was learned",
        saved,
    )

    def new_words():
        listed = ask_engine("LearnedNewWords")
        if listed is None or listed[0] != "true":
            return listed
        return [line.split("\t")[0] for line in listed[1].splitlines()]

    my_words = os.path.join(os.environ["XDG_DATA_HOME"], "ngosen", "my-words")
    write_file(my_words, "ngosen-my-words 1\nquazzle\n")
    reloaded = ask_engine("ReloadMyWords")
    check(reloaded == ("loaded", ""), "own words: the settings window reloads them", reloaded)
    check("quazzle" in (new_words() or []), "own words: a reload adds the new ones", new_words())
    imported = ask_engine("ImportLearned", "timsen-personal 1\n1\t5\tblorpt\n")
    check(imported == ("imported", ""), "new words: a saved file is taken in", imported)
    check("blorpt" in (new_words() or []), "new words: what was taken in is listed", new_words())
    forgot = ask_engine("ForgetLearnedWord", "blorpt")
    check(forgot == ("forgotten", ""), "new words: one word is forgotten", forgot)
    check(
        "blorpt" not in (new_words() or ["blorpt"]), "new words: a forgotten word goes", new_words()
    )
    refused = ask_engine("ImportLearned", "not a dictionary\n")
    check(
        refused is not None and refused[0] == "failed",
        "new words: a file of another kind is refused",
        refused,
    )
    os.remove(my_words)
    listed = ask_engine("ChatShorthandList")
    check(
        listed is not None and "ko\tkhông" in listed[1],
        "chat abbreviations: the settings window gets the list",
        listed,
    )
    check(
        ask_engine("Nope") == ("unknown", ""),
        "an unknown question gets an answer, not silence",
        None,
    )

    set_setting("GuessDiacritics", "False")
    set_setting("ChatShorthand", "False")
    pump(500)
    app = App("gedit")
    app.type("toi di hoc ko ")
    check(app.text == "toi di hoc ko ", "guess: off in the settings types as typed", app.text)
    app.close()

    for key in ("FixTypos", "LearnDiacritics"):
        set_setting(key, "False")
    write_file(
        os.path.join(os.environ["XDG_DATA_HOME"], "ngosen", "my-words"),
        "ngosen-my-words 1\nchổ\n",
    )
    pump(500)
    app = App("gedit")
    app.type("ddi choor cuxa ")
    check("chỗ" not in app.text, "misspellings: a word the user added stays", app.text)
    check(app.text.endswith(" của "), "misspellings: others are fixed beside it", app.text)
    app.close()
    finish()
check(
    os.path.exists(os.path.join(config_dir, ".sen-default")),
    "settings: a new user is not switched to Sen again",
    config_dir,
)
# The checks up to the Sen ones below are about the underline.
set_setting("DirectTyping", "False")

# With the underline the Shell's dropped keys matter too, so the engine follows it from the start.
shell = FakeShell()
shell.start("51.0", None)
App("gnome-shell").close()
check(shell.version_reads > 0, "underline: GNOME Shell is followed", shell.version_reads)
shell.stop()

app = App("space")
app.type("vieetj ")
check(app.commits == ["việt "], "space: commits", app.commits)
check(app.preedit == "", "space: preedit", app.preedit)
app.close()

# GNOME Shell sends its Super+Space shortcut with only MOD4 set, not SUPER_MASK.
app = App("super-space")
app.type("vieetj ")
app.key(IBus.KEY_space, IBus.ModifierType.MOD4_MASK)
pump(200)
check(app.commits == ["việt "], "super space: no extra commit", app.commits)
check(app.passed == ["space"], "super space: the shortcut reaches GNOME Shell", app.passed)
app.close()

app = App("ctrl-tap")
app.type("viee")
check(app.preedit == "viê", "ctrl tap: preedit while typing", app.preedit)
app.tap_ctrl()
check(app.commits == ["viê"], "ctrl tap: commits", app.commits)
check(app.preedit == "", "ctrl tap: preedit", app.preedit)
app.close()

for app_commits, who in ((False, "daemon commits"), (True, "app commits")):
    app = App("app-reset", app_commits=app_commits)
    app.type("viee")
    app.reset()
    app.type("a ")
    check(
        app.commits == ["viê", "a "],
        f"app reset ({who}): the word stays and the next one starts fresh",
        app.commits,
    )
    app.close()

    app = App("focus-out", app_commits=app_commits)
    app.type("viee")
    app.close()
    check(app.commits == ["viê"], f"focus out ({who}): one commit", app.commits)
    app.ic.focus_in()
    pump(200)
    app.type("a ")
    check(
        app.commits == ["viê", "a "], f"focus out ({who}): the next word starts fresh", app.commits
    )
    app.close()

app = App("enter")
app.type("viee")
app.key(IBus.KEY_Return)
pump(200)
check(app.commits == ["viê"], "enter: commits", app.commits)
check(app.passed == ["Return"], "enter: keys the app got", app.passed)
check(app.text == "viê\n", "enter: the word comes before the new line", app.text)
app.close()

# A password is sent as typed: "aa" and "dd" would otherwise become "â" and "đ".
for purpose in (IBus.InputPurpose.PASSWORD, IBus.InputPurpose.PIN):
    app = App("password", purpose)
    app.type("aa dd ")
    check(
        app.text == "aa dd ",
        f"{purpose.value_nick}: the keys reach the app unchanged",
        (app.text, app.passed),
    )
    check(
        app.commits == [] and app.preedit == "",
        f"{purpose.value_nick}: nothing typed by the engine",
        (app.commits, app.preedit),
    )
    app.close()

# ibus-daemon commits the preedit itself before it switches the engine away.
for app_commits, who in ((False, "daemon commits"), (True, "app commits")):
    app = App("switch", app_commits=app_commits)
    app.type("viee")
    bus.set_global_engine("xkb:us::eng")
    pump(500)
    check(app.commits == ["viê"], f"engine switch ({who}): the word stays", app.commits)
    app.close()

log_path = os.environ["NGOSEN_IBUS_LOG_FILE"]


def typed_log(hints):
    open(log_path, "w").close()
    app = App("log", hints=hints)
    app.type("vieetj ")
    app.close()
    check(app.commits == ["việt "], f"log: hints {hints} still type Vietnamese", app.commits)
    with open(log_path) as f:
        return f.read()


plain = typed_log(0)
check("việt" in plain, "log: a plain field logs what was typed", plain)
hidden = typed_log(IBus.InputHints.PRIVATE)
leaked = [w for w in ("việt", "viê") if w in hidden]
check(not leaked, "log: a private field keeps no typed text", leaked)


# Ctrl held, then Shift, then both let go: the way a tap of the toggle key reaches the engine.
def tap_ctrl_shift(app, extra=0, hold_ms=0):
    ctrl, shift = IBus.ModifierType.CONTROL_MASK, IBus.ModifierType.SHIFT_MASK
    release = IBus.ModifierType.RELEASE_MASK
    app.ic.process_key_event(IBus.KEY_Control_L, 0, extra)
    app.ic.process_key_event(IBus.KEY_Shift_L, 0, extra | ctrl)
    pump(hold_ms)
    app.ic.process_key_event(IBus.KEY_Shift_L, 0, extra | ctrl | shift | release)
    app.ic.process_key_event(IBus.KEY_Control_L, 0, extra | ctrl | release)
    pump(200)


# Without a click watcher a reset may be a click, so an X11 app that resets after each key loses the
# word typed straight in. As in the fcitx5 edition it is not underlined unasked: the mode menu does that.
# A word erased back to is known only from memory in a field that shows no text, which a click makes wrong.
def goes_back(app, click_elsewhere=None):
    app.type("banf b")
    if click_elsewhere:
        click_elsewhere()
    app.key(IBus.KEY_BackSpace)
    app.key(IBus.KEY_BackSpace)
    app.type("s ")
    pump(300)
    text = app.text
    app.close()
    return text


if no_x:
    set_setting("DirectTyping", "True")
    for kwargs in ({}, {"surrounding": False}):
        app = App("gtk3-im:code", **kwargs)
        app.type("xin vieetj ")
        check(app.text == "xin việt ", f"no click watcher, X11 app {kwargs}: the words", app.text)
        check(app.preedits == [], f"no click watcher, X11 app {kwargs}: no underline", app.preedits)
        app.close()
    text = goes_back(App("gtk3-im:code", surrounding=False))
    check(text == "bàns ", "no click watcher: a word erased back to is left alone", text)
    app = App("gtk3-im:firefox", resets_after_key=True)
    app.key(IBus.KEY_grave)
    pump(200)
    app.key(IBus.KEY_q)
    pump(500)
    app.type("xin vieetj ")
    check(
        app.text == "xin việt " and "việt" in app.preedits,
        "no click watcher, X11 app resetting after each key, underline picked: the words",
        (app.text, app.preedits),
    )
    app.close()
    rules = os.path.join(config_dir, "ngosen-app-rules.conf")
    check(
        os.path.exists(rules), "no click watcher: the menu saves the underline for the app", rules
    )
    if os.path.exists(rules):
        os.remove(rules)
    app = App("toggle-reset")
    ctrl, shift = IBus.ModifierType.CONTROL_MASK, IBus.ModifierType.SHIFT_MASK
    app.ic.process_key_event(IBus.KEY_Control_L, 0, 0)
    app.ic.process_key_event(IBus.KEY_Shift_L, 0, ctrl)
    app.ic.reset()
    pump(20)
    app.ic.process_key_event(IBus.KEY_Shift_L, 0, ctrl | shift | IBus.ModifierType.RELEASE_MASK)
    app.ic.process_key_event(IBus.KEY_Control_L, 0, ctrl | IBus.ModifierType.RELEASE_MASK)
    pump(200)
    mark = os.path.join(os.environ["XDG_STATE_HOME"], "ngosen", "english")
    check(os.path.exists(mark), "no click watcher: a reset between the keys still taps", mark)
    app.close()
    # Not every app resets on a click, so without the click watcher Cứu chữ holds back. With the
    # underline the core could still delete with forwarded keys, so only the engine holds the offer back.
    set_setting("DirectTyping", "False")
    app = App("xim", surrounding=False)
    app.type("vieetj")
    tap_ctrl_shift(app)
    pump(100)
    check(not os.path.exists(mark), "no click watcher: Vietnamese again", mark)
    app.close()
    for name, kwargs in (("xim", {"surrounding": False}), ("gtk3-im:gedit", {})):
        app = App(name, **kwargs)
        tap_ctrl_shift(app)
        app.type("vieetj")
        tap_ctrl_shift(app)
        pump(100)
        check(app.text == "vieetj", f"no click watcher, {name}: no retype", app.text)
        app.close()
    # On Wayland GNOME Shell relays every app under its own name, and the portal's traffic names
    # the focused one.
    shell.start("50.1", EXTENSION_ACTIVE)
    portal = FakePortal()
    portal.start()

    # Whether the action logs that whole line, so a line logged before it cannot pass a check.
    def names_after(action, line):
        start = os.path.getsize(log_path)
        action()
        with open(log_path, "rb") as f:
            f.seek(start)
            return f"GNOME focused app: {line}\n".encode() in f.read()

    def terminal_commits(*apps):
        if apps:
            portal.focus(*apps)
        app = App("gnome-shell", purpose=IBus.InputPurpose.TERMINAL)
        app.type("xin vieetj ")
        pump(500)
        app.close()
        return app

    set_setting("DirectTyping", "True")

    # Sublime Text claims to report its text but never does.
    def sublime_goes_back(click_elsewhere=None):
        portal.focus("sublime_text.desktop")
        app = App("gnome-shell")
        app.report = lambda: None
        return goes_back(app, click_elsewhere and (lambda: click_elsewhere(app)))

    # The next field gets the focus before the reset has been acted on.
    def click_other_field(app):
        app.ic.reset()
        app.ic.focus_out()
        app.ic.focus_in()
        pump(50)

    text = sublime_goes_back()
    check(text == "bán ", "portal, Sublime Text: a word erased back to goes on", text)
    text = sublime_goes_back(App.reset)
    check(text == "bàns ", "portal, Sublime Text: not after a click", text)
    text = sublime_goes_back(click_other_field)
    check(text == "bàns ", "portal, Sublime Text: not in another field of its window", text)

    app = terminal_commits("org.gnome.Ptyxis.desktop", "Alacritty.desktop")
    check(any("\x7f" in c for c in app.commits), "portal, Ptyxis: erases with DEL", app.commits)
    # Alacritty would paste the DEL once bracketed paste is on.
    app = terminal_commits("Alacritty.desktop", "org.gnome.Ptyxis.desktop")
    check(app.text == "xin việt ", "portal, Alacritty: the words", app.text)
    check(not any("\x7f" in c for c in app.commits), "portal, Alacritty: no DEL", app.commits)

    # GNOME Shell relays the next app through the same context: what was typed in the app left
    # behind is neither Cứu chữ's to retype nor the start of a macro.
    write_file(
        os.path.join(config_dir, "ngosen-macro-table.conf"), "[Macro/0]\nKey=ko\nValue=không\n"
    )

    def typed_before_app_change(keys, then, change):
        portal.focus("org.gnome.TextEditor.desktop")
        app = App("gnome-shell")
        tap_ctrl_shift(app)
        app.type(keys)
        if change:
            portal.focus("org.gnome.Calculator.desktop")
        then(app)
        pump(300)
        if os.path.exists(english_mark_path):
            tap_ctrl_shift(app)
        app.close()
        return app.text

    got = typed_before_app_change("vieetj", tap_ctrl_shift, False)
    check(got == "việt", "portal, same app: Cứu chữ retypes", got)
    got = typed_before_app_change("vieetj", tap_ctrl_shift, True)
    check(got == "vieetj", "portal, another app: Cứu chữ leaves the earlier app's text", got)
    got = typed_before_app_change("k", lambda app: app.type("o "), False)
    check(got == "không ", "portal, same app: a macro in English expands", got)
    got = typed_before_app_change("k", lambda app: app.type("o "), True)
    check(got == "ko ", "portal, another app: keys from the earlier app start no macro", got)

    # Each app may have an input method and a charset of its own.
    editor, calculator = "org.gnome.TextEditor", "org.gnome.Calculator"

    def write_own(name, *choices):
        rows = [f"[Apps/{i}]\nApp={app}\nValue={own}\n" for i, (app, own) in enumerate(choices)]
        write_file(
            os.path.join(config_dir, f"ngosen-{name}-apps.conf"), "\n".join(["[Apps]"] + rows)
        )

    write_own("input-method", (editor, "VNI"))
    write_own("charset", (calculator, '"TCVN3 (ABC)"'))
    portal.focus(editor + ".desktop")
    app = App("gnome-shell")
    app.ic.set_capabilities(
        IBus.Capabilite.FOCUS
        | IBus.Capabilite.PREEDIT_TEXT
        | IBus.Capabilite.SURROUNDING_TEXT
        | IBus.Capabilite.PROPERTY
    )
    shown = {}
    updated = []

    def on_item(_ic, prop):
        updated.append(prop.get_key())
        shown[prop.get_key()] = (prop.get_label().get_text(), prop.get_symbol().get_text())

    listen(app.ic, "update-property", on_item)
    app.type("vie65t ")
    portal.focus(calculator + ".desktop")
    app.type("vieetj ")
    check(app.text == "việt viÖt ", "own typing: each app types its own way", app.text)
    check(
        "TCVN3 (ABC) trong app này" in shown.get("OutputCharset", ("",))[0]
        and shown.get("InputMode", ("", ""))[1] == "V•",
        "own typing: the menu names the charset of the app",
        shown,
    )
    updated.clear()
    app.type("vieetj ")
    check(updated == [], "own typing: the menu is not sent again at each key", updated)
    app.text = ""
    app.type("vie")
    portal.focus(editor + ".desktop")
    app.type("etj vie65t ")
    check(app.text == "viÖt việt ", "own typing: a word ends the way it began", app.text)
    check(
        "VNI trong app này" in shown.get("InputMethod", ("",))[0]
        and shown.get("OutputCharset") == ("Bảng mã", "")
        and shown.get("InputMode", ("", ""))[1] == "V",
        "own typing: the menu follows the app",
        shown,
    )
    status, apps = ask_engine("OpenApps") or ("", "")
    check(
        status == "true" and apps.split("\n")[:2] == [editor, calculator],
        "own typing: the open apps, the latest first",
        (status, apps),
    )
    # A click where text goes is enough, with nothing typed.
    app.ic.focus_out()
    portal.focus("org.gnome.Maps.desktop")
    app.ic.focus_in()
    pump(200)
    _status, apps = ask_engine("OpenApps") or ("", "")
    check(apps.split("\n")[0] == "org.gnome.Maps", "own typing: an app only clicked in", apps)
    portal.focus(editor + ".desktop")
    # The name of this app ends in ".desktop" itself.
    write_own("input-method", ("org.telegram.desktop", "VNI"))
    portal.focus("org.telegram.desktop.desktop")
    app.text = ""
    app.type("vie65t ")
    check(app.text == "việt ", "own typing: a name that ends in .desktop", app.text)
    portal.focus(editor + ".desktop")
    # The default menu key is a tone in VIQR.
    write_own("input-method", (editor, "VIQR"))
    app.text = ""
    app.type("ma` ")
    check(app.text == "mà ", "own typing: the menu leaves the app its VIQR tone", app.text)
    app.close()
    for name in ("input-method", "charset"):
        write_own(name)
    app = App("gnome-shell")
    app.type("vieetj ")
    check(app.text == "việt ", "own typing: off the list, the app follows the settings", app.text)
    app.close()

    # The app is named with the underline too.
    set_setting("DirectTyping", "False")
    write_file(
        os.path.join(
            os.environ["XDG_DATA_HOME"],
            "flatpak/exports/share/applications/com.example.Viewer.desktop",
        ),
        "[Desktop Entry]\nName=Viewer\nStartupWMClass=imgview\n",
    )
    viewer = "imgview, from the portal"
    check(
        names_after(lambda: portal.focus("com.example.Viewer.desktop"), viewer),
        "portal, Flatpak: its own name",
        log_path,
    )
    check(
        names_after(lambda: shell.set_overview(True), "gnome-shell-overview, from OverviewActive"),
        "portal, overview: the search box",
        log_path,
    )
    check(
        names_after(lambda: shell.set_overview(False), viewer),
        "portal, overview closed: the app again",
        log_path,
    )
    check(
        names_after(lambda: portal.focus("window:12"), "unknown, from nothing"),
        "portal, no .desktop file: unknown",
        log_path,
    )
    set_setting("DirectTyping", "True")
    portal.focus("Alacritty.desktop")
    # A restarted Shell names the app only at the next app change.
    shell.start("50.1", EXTENSION_ACTIVE)
    app = terminal_commits()
    check(any("\x7f" in c for c in app.commits), "portal, Shell restarted: no name", app.commits)
    app = terminal_commits("Alacritty.desktop")
    check(not any("\x7f" in c for c in app.commits), "portal, Shell restarted: named", app.commits)
    # A click in the top bar menu reaches the engine through the fake context, about the app the
    # portal names then: an app closed since it had the focus keeps its own choice.
    tray = TrayPanel()
    bus.request_name(IBus.SERVICE_PANEL, 0)
    pump(300)
    # Cứu chữ's offer is still in the panel after the app changed; a click must not change the new app.
    portal.focus("org.gnome.TextEditor.desktop")
    app = App("gnome-shell")
    tap_ctrl_shift(app)
    app.type("xin chaof the")
    tray.tables = 0
    tap_ctrl_shift(app)
    offered = tray.tables
    portal.focus("org.gnome.Calculator.desktop")
    pump(300)
    tray.candidate_clicked(0, 1, 0)
    pump(300)
    check(
        offered > 0 and app.text == "xin chaof the",
        "portal, another app: a click on the earlier app's offer changes nothing",
        (offered, app.text),
    )
    app.close()
    set_setting("ToggleScope", "Each app")
    portal.focus("org.gnome.TextEditor.desktop")
    app = App("gnome-shell")
    tap_ctrl_shift(app)
    portal.focus("org.gnome.Calculator.desktop")
    tap_ctrl_shift(app)
    check(
        app_switch_of("org.gnome.TextEditor") == "Vietnamese=False"
        and not os.path.exists(english_mark_path),
        "tray, GNOME: the editor keeps English apart from the shared Vietnamese",
        (app_switch_of("org.gnome.TextEditor"), os.path.exists(english_mark_path)),
    )
    portal.focus("org.gnome.TextEditor.desktop")
    check(
        logs_after(lambda: app.ic.focus_out() or pump(300), "Focus in: fake"),
        "tray, GNOME: the menu is shown in the fake context",
        log_path,
    )
    check(
        tray.symbols[-1:] == ["E"], "tray, GNOME: the menu shows the editor's English", tray.symbols
    )
    check(
        tray.app_item
        and logs_after(
            lambda: tray.property_activate("AppSettings", IBus.PropState.UNCHECKED) or pump(300),
            "Open the settings of the app: org.gnome.TextEditor\n",
        ),
        "tray, GNOME: the menu opens the settings of the editor",
        tray.app_item,
    )
    portal.focus("ibus-setup-ngosen.desktop")
    check(
        logs_after(
            lambda: tray.property_activate("AppSettings", IBus.PropState.UNCHECKED) or pump(300),
            "Open the settings of the app: \n",
        ),
        "tray, GNOME: a menu left over the settings window adds no app",
        log_path,
    )
    portal.focus("org.gnome.TextEditor.desktop")
    tray.notices, tray.tables = [], 0
    tray.property_activate("InputMode", IBus.PropState.CHECKED)
    pump_until(lambda: app_switch_of("org.gnome.TextEditor") == "Vietnamese=True", 5000)
    check(
        app_switch_of("org.gnome.TextEditor") == "Vietnamese=True"
        and app_switch_of("fake") is None,
        "tray, GNOME: a click switches the editor",
        (app_switch_of("org.gnome.TextEditor"), app_switch_of("fake")),
    )
    app.ic.focus_in()
    pump(300)
    app.type("vieejt ")
    pump(500)
    check(app.text.endswith("việt "), "tray, GNOME: the editor then types Vietnamese", app.text)
    tap_ctrl_shift(app)
    app.ic.focus_out()
    pump(300)
    portal.focus()
    tray.notices, tray.tables = [], 0
    tray.property_activate("InputMode", IBus.PropState.CHECKED)
    pump_until(lambda: not os.path.exists(english_mark_path), 5000)
    check(
        app_switch_of("org.gnome.TextEditor") == "Vietnamese=False"
        and app_switch_of("fake") is None
        and not os.path.exists(english_mark_path),
        "tray, GNOME: with the editor closed a click changes only the shared language",
        (
            app_switch_of("org.gnome.TextEditor"),
            app_switch_of("fake"),
            os.path.exists(english_mark_path),
        ),
    )
    check(
        tray.notices == [] and tray.tables == 0,
        "tray, GNOME: no notice without a field",
        (tray.notices, tray.tables),
    )
    app.close()
    bus.release_name(IBus.SERVICE_PANEL)
    portal.stop()
    shell.stop()
    finish()

open(log_path, "w").close()
write_file(os.path.join(config_dir, "notes.txt"), "not a setting\n")
app = App("stray file")
app.type("a ")
app.close()
with open(log_path) as f:
    check(
        "Settings reloaded" not in f.read(), "settings: a stray file triggers no reload", log_path
    )

app = App("reload")
app.type("vie")
set_setting("InputMethod", "VNI")
app.type("etj ")
check(
    app.commits == ["việt "], "settings changed mid-word: the word keeps the old ones", app.commits
)
app.type("vie65t ")
check(
    app.commits == ["việt ", "việt "],
    "settings changed mid-word: the next word uses the new ones",
    app.commits,
)
app.close()
set_setting("InputMethod", "Telex")

# The X11 IBus modules report the text around the cursor, which tells where a line starts.
set_setting("CapitalizeStartOfText", "True")
app = App("gtk3-im:gedit")
app.text = "abc\n"
app.report()
pump(100)
app.type("vieetj ")
check(app.commits == ["Việt "], "preedit, X11 app: capitalizes at the start of a line", app.commits)
app.close()
app = App("gtk3-im:gedit", IBus.InputPurpose.EMAIL)
app.text = "abc\n"
app.report()
pump(100)
app.type("xin ")
check(app.commits == ["xin "], "preedit, X11 app: an email field gets no capital", app.commits)
app.close()
set_setting("CapitalizeStartOfText", "False")

# The second key deletes the space or hyphen the app already has.
app = App("punctuation-off")
app.type("ban  a--b ")
check(app.text == "ban  a--b ", "punctuation: off by default", app.text)
app.close()
set_setting("DoubleSpaceToPeriod", "True")
set_setting("DoubleHyphenToEmDash", "True")
app = App("punctuation")
app.type("ban  a--b ")
check(app.text == "ban. a—b ", "punctuation: two spaces and two hyphens", app.text)
app.close()
app = App("punctuation-no-text", surrounding=False)
app.type("ban  a--b ")
check(app.text == "ban. a—b ", "punctuation: a field without text deletes with keys", app.text)
app.close()
# GNOME Shell fields take no forwarded keys, so the edit goes through the text the app reported.
app = App("gnome-shell")
# A field that has reported no text yet takes no edit through it.
app.type("xin ")
app.type("ban  a--b ")
forwarded = [e for e in app.events if e[0] == "forward"]
check(
    (app.text, forwarded) == ("xin ban. a—b ", []),
    "punctuation: GNOME Shell deletes through the text",
    (app.text, forwarded),
)
app.close()
set_setting("DoubleSpaceToPeriod", "False")
set_setting("DoubleHyphenToEmDash", "False")

# Gõ ngắn: the core reads the two switches from the settings, off until turned on.
check(
    all(f"{key}=False" in first_run for key in ("ShortFinals", "ShortOnsets")),
    "settings: a new install has short typing off",
    first_run,
)
app = App("short-typing-off")
app.type("ah bag zi ")
check(app.text == "ah bag zi ", "short typing: off types the keys as they are", app.text)
app.close()
set_setting("ShortFinals", "True")
app = App("short-finals")
app.type("ah bag zi ")
check(app.text == "anh bang zi ", "short typing: one key for the final", app.text)
app.close()
set_setting("ShortOnsets", "True")
set_setting("ShortFinals", "False")
app = App("short-onsets")
app.type("zi fair ah ")
check(app.text == "đi phải ah ", "short typing: one key for the onset", app.text)
app.close()
set_setting("ShortOnsets", "False")

write_file(os.path.join(config_dir, "ngosen-macro-table.conf"), "[Macro/0]\nKey=ko\nValue=không\n")
app = App("macro")
app.type("ko ")
check(app.commits == ["không "], "macro: expands on space", app.commits)
app.close()

# The settings window writes the table; a template must not expand inside the one being written.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "settings"))
from ngosen_settings.store import macro_text  # noqa: E402

LINES = 'Chào anh,\n\tSTK: "0123" \\ VCB\nCảm ơn ạ'
write_file(
    os.path.join(config_dir, "ngosen-macro-table.conf"),
    macro_text([("ko", "không"), ("stk", LINES)], {}),
)
for name, want in (
    ("macro-lines", LINES + " không "),
    ("gtk4-im:io.github.ngosen.IBusNgoSen", "stk không "),
):
    app = App(name)
    app.type("stk ko ")
    check(app.text == want, f"macro of several lines ({name})", app.text)
    app.close()
write_file(os.path.join(config_dir, "ngosen-macro-table.conf"), "[Macro/0]\nKey=ko\nValue=không\n")

# The engine commits the word itself before Enter, which must leave it as Enter would.
for typed, want, enter in (
    ("mootxj", "một", IBus.KEY_Return),
    ("ko", "không", IBus.KEY_Return),
    ("mootxj", "một", IBus.KEY_KP_Enter),
):
    name = IBus.keyval_name(enter)
    app = App("enter-word")
    app.type(typed)
    app.key(enter)
    pump(200)
    check(app.text == want + "\n", f"enter: the word as {name} leaves it ({typed})", app.text)
    check(app.passed == [name], f"enter: the app gets the {name} ({typed})", app.passed)
    app.close()

# GNOME Shell fields take no forwarded keys in any mode, so the underlined words must not need them.
app = App("gnome-shell")
app.type("xin vieetj ")
check(app.text == "xin việt ", "preedit, GNOME Shell: the words", app.text)
app.key(IBus.KEY_BackSpace)
check(
    (app.text, app.preedit) == ("xin ", "việt"),
    "preedit, GNOME Shell: BackSpace reopens the word",
    (app.text, app.preedit),
)
forwarded = [e for e in app.events if e[0] == "forward"]
check(forwarded == [], "preedit, GNOME Shell: no forwarded keys", forwarded)
app.close()

# An address bar may select a completion, which a deletion through the text would take first.
app = App("gnome-shell", purpose=IBus.InputPurpose.URL)
app.type("xin vieetj ")
app.key(IBus.KEY_BackSpace)
check(
    (app.text, app.preedit) == ("xin việt", ""),
    "preedit, GNOME Shell, an address bar: BackSpace does not reopen the word",
    (app.text, app.preedit),
)
app.close()


# Claims its text but never sends it, as VS Code does through GNOME Shell.
class SilentApp(App):
    def report(self):
        pass


# The Shell turns a deletion into bytes of the text last reported, so with none it deletes nothing.
app = SilentApp("gnome-shell", qt_through_shell=True)
tap_ctrl_shift(app)
app.type("vieetj")
tap_ctrl_shift(app)
pump(300)
check(
    app.text == "vieetj",
    "preedit, GNOME Shell, a field that never reports its text: no retype",
    app.text,
)
app.close()

open(log_path, "w").close()
# A new user's first word list goes into a folder that did not exist when the engine started.
check(
    not os.path.isdir(os.path.dirname(user_dictionary))
    or not os.listdir(os.path.dirname(user_dictionary)),
    "dictionary: no word list before the first one",
    user_dictionary,
)
with open(os.environ["NGOSEN_IBUS_DICTIONARY"]) as f:
    write_file(user_dictionary, f.read())
app = App("dictionary")
app.type("a ")
app.close()
with open(log_path) as f:
    check("Settings reloaded" in f.read(), "dictionary: the first word list reloads", log_path)
set_setting("EnableDictionary", "False")
app = App("dictionary")
app.type("a ")
app.close()
with open(log_path) as f:
    check(
        f"Dictionary: {user_dictionary}" not in f.read(),
        "dictionary: the packaged one with the custom dictionary off",
        user_dictionary,
    )
set_setting("EnableDictionary", "True")
app = App("dictionary")
app.type("a ")
app.close()
with open(log_path) as f:
    check(
        f"Dictionary: {user_dictionary}" in f.read(),
        "dictionary: the user's one with the custom dictionary on",
        user_dictionary,
    )
open(log_path, "w").close()
with open(user_dictionary) as f:
    write_file(user_dictionary, f.read() + "ngosen\n")
app = App("dictionary")
app.type("a ")
app.close()
with open(log_path) as f:
    check("Settings reloaded" in f.read(), "dictionary: a new word list reloads", log_path)

# Straight into a field that can delete around the cursor, underlined in one that cannot.
shell.start("50.1", None)
set_setting("DirectTyping", "True")

# Shift only makes the capital, so the word after it keeps going.
for kwargs in ({}, {"surrounding": False}):
    app = App("capital", **kwargs)
    app.type("Vieejt Nguowif Chaof ")
    check(app.text == "Việt Người Chào ", f"direct, capital {kwargs}: the words", app.text)
    app.close()


def field_with_text(**kwargs):
    app = App("gnome-shell", **kwargs)
    app.type("xin ")
    app.preedits.clear()
    return app


def types_underlined(what):
    app = field_with_text()
    app.type("vieetj ")
    check(app.text == "xin việt ", f"{what}: the word", app.text)
    check("việt" in app.preedits, f"{what}: underlined", app.preedits)
    app.close()


# Firefox reports its text a beat late; a copy behind the word leaves only forwarded keys to delete.
def deletes_with_keys(what):
    app = field_with_text()
    backspaces = []
    listen(
        app.ic,
        "forward-key-event",
        lambda _ic, keyval, _keycode, _state: backspaces.append(keyval),
    )
    app.report = lambda: None
    app.type("vieetj ")
    # The copy never catches up, so the core waits out each report it asks for before deleting.
    pump(500)
    check(app.text == "xin việt ", f"{what}: the word", app.text)
    check(IBus.KEY_BackSpace in backspaces, f"{what}: deletes with keys", backspaces)
    check(app.preedits == [], f"{what}: no underline", app.preedits)
    app.close()


# The Shell drops a forwarded Enter here, so the engine commits the underlined word before the Enter.
def enters_underlined(what):
    for (typed, want), (keyval, name) in itertools.product(
        (("mootxj", "một"), ("ko", "không")),
        ((IBus.KEY_Return, "Return"), (IBus.KEY_KP_Enter, "KP_Enter")),
    ):
        app = field_with_text()
        app.type(typed)
        underlined = list(app.preedits)
        app.key(keyval)
        pump(200)
        check(underlined != [], f"{what}: {typed} underlined", underlined)
        check(app.text == f"xin {want}\n", f"{what}: {typed} and {name}", app.text)
        check(app.passed[-1:] == [name], f"{what}: the app gets {name} ({typed})", app.passed)
        app.close()


types_underlined("extension not installed yet")
enters_underlined("extension not installed yet")
check(shell.enable_calls == 0, "extension not installed yet: nothing to enable", shell.enable_calls)

for version in ("50.0", "50.3"):
    shell.start(version, None)
    types_underlined(f"GNOME {version} without the extension")
    enters_underlined(f"GNOME {version} without the extension")

shell.start("51.0", EXTENSION_INACTIVE)
check(shell.enable_calls == 0, "GNOME 51: the extension is left alone", shell.enable_calls)

set_setting("DirectTyping", "False")
App("gnome-shell").close()
shell.start("50.1", EXTENSION_INACTIVE)
check(shell.enable_calls == 0, "Gõ Sen off: the extension is left alone", shell.enable_calls)
set_setting("DirectTyping", "True")
App("gnome-shell").close()
pump(300)
check(shell.enable_calls == 1, "Gõ Sen on again: the extension is enabled", shell.enable_calls)
deletes_with_keys("GNOME 50.1 with the extension")

for version in ("46.2", "50.4", "51.0"):
    shell.start(version, None)
    deletes_with_keys(f"GNOME {version}")

shell.start("50.1", EXTENSION_ACTIVE)
app = App("gnome-shell")
app.type("xin vieetj ")
check(app.text == "xin việt ", "direct, empty field: the words", app.text)
check(app.preedits == [], "direct, empty field: no underline", app.preedits)
app.close()


text = goes_back(App("gnome-shell", surrounding=False))
check(text == "bán ", "erased back, GNOME Shell: the word goes on", text)
app = App("gnome-shell", surrounding=False)
text = goes_back(app, app.reset)
check(text == "bàns ", "erased back, GNOME Shell: not after a click", text)
text = goes_back(App("gtk3-im:code", surrounding=False))
check(text == "bán ", "erased back, X11: the word goes on", text)
text = goes_back(App("gtk3-im:code", surrounding=False), click)
check(text == "bàns ", "erased back, X11: not after a click", text)

# Terminals erase with DEL, so even with keys delivered none is forwarded to them.
app = field_with_text(purpose=IBus.InputPurpose.TERMINAL)
forwarded = []
listen(app.ic, "forward-key-event", lambda _ic, keyval, _keycode, _state: forwarded.append(keyval))
app.report = lambda: None
app.type("vieetj ")
pump(500)
check(IBus.KEY_BackSpace not in forwarded, "relayed terminal: no forwarded BackSpace", forwarded)
app.close()

# A terminal that reports its text, as Ptyxis does through GNOME Shell, gets the word fixed by a DEL.
app = field_with_text(purpose=IBus.InputPurpose.TERMINAL)
forwarded = []
listen(app.ic, "forward-key-event", lambda _ic, keyval, _keycode, _state: forwarded.append(keyval))
app.type("vieetj ")
pump(500)
check(app.text == "xin việt ", "reporting terminal: the word", app.text)
check(app.preedits == [], "reporting terminal: no underline", app.preedits)
check(
    any("\x7f" in c for c in app.commits),
    "reporting terminal: the commit erases with DEL",
    app.commits,
)
check(IBus.KEY_BackSpace not in forwarded, "reporting terminal: no forwarded BackSpace", forwarded)
app.close()

for app_commits, who in ((False, "daemon commits"), (True, "app commits")):
    app = field_with_text(app_commits=app_commits)
    app.type("vieetj ")
    check(app.text == "xin việt ", f"direct ({who}): the word", app.text)
    check(app.preedits == [], f"direct ({who}): no underline", app.preedits)
    app.type("a")
    app.key(IBus.KEY_BackSpace)
    pump(200)
    check(app.text == "xin việt ", f"direct ({who}): BackSpace removes the word", app.text)
    app.type("ko ")
    check(app.text == "xin việt không ", f"direct ({who}): a macro replaces the word", app.text)
    app.type("vie")
    app.reset()
    app.type("e ")
    check(
        app.text == "xin việt không viee ",
        f"direct ({who}): after a click the next key deletes nothing",
        app.text,
    )
    app.type("dd")
    app.key(IBus.KEY_Return)
    pump(200)
    check(app.text.endswith("viee đ\n"), f"direct ({who}): Enter after the word", app.text)
    app.close()

# The rules reject the pl of plông; the English list lets the dictionary name through.
app = field_with_text()
app.type("ploong draw ")
check(app.text == "xin plông draw ", "English list: a name and an English word", app.text)
app.close()

# The keep list lets a stray key keep the word before it; Space then trims, splits or reads g as ng.
app = field_with_text()
app.type("dduowjcd coongty nhuwg ")
check(
    app.text == "xin được công ty nhưng ",
    "keep list: Space fixes a word with a stray key",
    app.text,
)
app.key(IBus.KEY_BackSpace)
check(
    app.text == "xin được công ty nhưg", "keep list: Backspace brings back what was typed", app.text
)
app.close()

app = field_with_text()
app.type("ddi choor ")
check(app.text == "xin đi chỗ ", "misspellings: Space fixes hỏi typed for ngã", app.text)
app.key(IBus.KEY_BackSpace)
check(app.text == "xin đi chổ", "misspellings: Backspace gives back the word", app.text)
app.close()
set_setting("FixMisspellings", "False")
app = field_with_text()
app.type("ddi choor ")
# The spelling list decides whether the word stays or goes back to its keys.
check(app.text in ("xin đi chổ ", "xin đi choor "), "misspellings: not fixed when off", app.text)
app.close()
set_setting("FixMisspellings", "True")

app = field_with_text()
app.type("visd ")
check(app.text == "xin ví ", "extra keys: Space drops them", app.text)
app.close()
set_setting("DropExtraKeys", "False")
app = field_with_text()
app.type("visd ")
check(app.text == "xin víd ", "extra keys: kept when off", app.text)
app.close()
set_setting("DropExtraKeys", "True")


def shell_bounce(app):
    # GNOME Shell resets the context right before each focus out; the field sends its text on focus in.
    app.ic.reset()
    app.ic.focus_out()
    app.ic.focus_in()
    app.report()
    pump(200)


# A rich text editor in Chrome keeps the space as U+00A0, and GNOME Shell refocuses the field right after.
# Retoning would mend the word from the field's text, so it is off to check the reopened word alone.
set_setting("RetoneSelection", "False")
app = field_with_text()
app.type("ban ")
app.text = app.text[:-1] + "\u00a0"
app.report()
pump(100)
shell_bounce(app)
app.key(IBus.KEY_BackSpace)
app.type("f ")
check(app.text == "xin bàn ", "focus bounce after a space: Backspace reopens the word", app.text)
app.close()
set_setting("RetoneSelection", "True")

# The same editor refocuses after each edit, in the middle of a word too.
app = field_with_text()
app.type("truow")
pump(200)
shell_bounce(app)
app.type("ngf ")
check(app.text == "xin trường ", "focus bounce after an edit: the word goes on", app.text)
app.close()


class RefocusingEditor(App):
    # Chrome's rich text editors on GNOME leave focus twice for each deletion, so a commit that goes out
    # before focus comes back, or while it is back only briefly, lands in the daemon's fake context. They
    # report the text once focus is back, not before they leave.
    # The first departure is short, so its report comes well inside the core's wait; the second outlasts that
    # wait, so a commit that takes the fake context for the field is lost.
    AWAY_MS = (5, 35)
    refocused = 0
    leaves = 0

    def key(self, keyval, state=0):
        pump_until(lambda: self.focused, 5000)
        super().key(keyval, state)

    def on_forward(self, ic, keyval, keycode, state):
        if keyval != IBus.KEY_BackSpace or state & IBus.ModifierType.RELEASE_MASK:
            return
        self.events.append(("forward", IBus.keyval_name(keyval), keycode))
        self.backspace()
        self.leave()

    def on_delete(self, ic, offset, count):
        super().on_delete(ic, offset, count)
        self.leave()

    def leave(self):
        if self.leaves == 0:
            self.leaves = len(self.AWAY_MS)
            self.away()

    def away(self):
        self.focused = False
        self.ic.reset()
        self.ic.focus_out()
        GLib.timeout_add(self.AWAY_MS[-self.leaves], self.refocus)
        return GLib.SOURCE_REMOVE

    def refocus(self):
        self.refocused += 1
        self.focused = True
        self.ic.focus_in()
        self.report()
        self.leaves -= 1
        if self.leaves > 0:
            GLib.timeout_add(5, self.away)
        return GLib.SOURCE_REMOVE


# A commit lost in a short return between departures depends on timing, so the case runs a few times.
# Each edit deletes one letter: Chrome takes longer to leave than the engine takes to send the next
# backspace, but this app leaves at once, which on a slow machine would lose a second one.
lost = []
for _ in range(10):
    app = RefocusingEditor("gtk3-im:chromium")
    app.type("xin nhaf ")
    pump(500)
    if not (app.refocused > 0 and app.text == "xin nhà "):
        lost.append((app.refocused, app.text, app.events))
    app.close()
check(lost == [], "refocusing editor: no commit is lost", (len(lost), lost[:1]))

app = App("gnome-shell", qt_through_shell=True)
app.type("nam tieesng")
app.key(IBus.KEY_BackSpace)
app.key(IBus.KEY_BackSpace)
app.type("ng ")
check(app.text == "nam tiếng ", "direct, Qt through GNOME Shell: the words", app.text)
check(
    not any("t" in p for p in app.preedits),
    "direct, Qt through GNOME Shell: the second word not underlined",
    app.preedits,
)
app.close()

# Qt reports the text around the cursor only once the field has text.
app = App("gnome-shell", surrounding=False)
app.type("vieetj ")
app.ic.set_capabilities(
    IBus.Capabilite.FOCUS | IBus.Capabilite.PREEDIT_TEXT | IBus.Capabilite.SURROUNDING_TEXT
)
app.report()
pump(100)
app.preedits.clear()
app.type("nam tieesng ")
check(app.text == "việt nam tiếng ", "direct, flag after the first word: the words", app.text)
check(app.preedits == [], "direct, flag after the first word: no underline after it", app.preedits)
app.close()

# A click the app does not announce: the text stays and only the cursor moves.
app = field_with_text()
app.type("vie")
app.ic.set_surrounding_text(IBus.Text.new_from_string(app.text), 0, 0)
pump(100)
app.type("a")
check(app.text == "xin viea", "direct, unannounced click: the next key deletes nothing", app.text)
app.close()

app = field_with_text()
app.type("vie")
app.ic.set_surrounding_text(IBus.Text.new_from_string(app.text), 5, 5)
pump(100)
app.type("e")
check(
    app.text == "xin viee" and app.preedit == "",
    "direct, click inside the word: the next key deletes nothing",
    (app.text, app.preedit),
)
app.close()

# GNOME Shell keeps one input context for every field, so its engine moves between fields.
app = field_with_text()
app.ic.focus_out()
pump(100)
app.text = ""
requests = app.requests
app.ic.focus_in()
app.report()
pump(100)
# libibus clients such as GNOME Shell send the text only after a request.
check(
    app.requests > requests,
    "direct, next field on the same engine: the app is asked for its text",
    app.requests,
)
app.type("vieetj nam ")
# The empty report the field sends after focus is enough for its first word.
check(
    app.text == "việt nam " and app.preedits == [],
    "direct, next field on the same engine: its first word typed in the field",
    (app.text, app.preedits),
)
app.close()

# VS Code reports the cursor at the start and then back after the word.
app = field_with_text()
app.type("v")
for cursor in (0, 5):
    app.ic.set_surrounding_text(IBus.Text.new_from_string(app.text), cursor, cursor)
    pump(100)
app.type("ieetj ")
check(app.text == "xin việt ", "direct, cursor reported back and forth: the word", app.text)
check(app.preedits == [], "direct, cursor reported back and forth: no underline", app.preedits)
app.close()

# A field the Shell relays without its text still gets the engine's BackSpace, as in the fcitx5 edition.
app = App("gnome-shell", surrounding=False)
app.type("vieetj ")
check(app.text == "việt ", "direct, Shell field without text: the word", app.text)
check(app.preedits == [], "direct, Shell field without text: no underline", app.preedits)
app.close()

# On X11 the engine's BackSpace reaches the app, so the word goes straight in even where the IBus
# GTK module claims surrounding text it does not have, as in a terminal.
app = App("gtk3-im:gnome-terminal-server")
app.type("vieetj ")
check(app.text == "việt ", "direct, X11 app: the word", app.text)
check(app.preedits == [], "direct, X11 app: no underline", app.preedits)
app.close()

# Chromium and Electron report no text on X11, and take the engine's BackSpace.
app = App("gtk3-im:google-chrome", surrounding=False)
app.type("vieetj ")
check(app.text == "việt ", "direct, X11 app without text: the word", app.text)
check(app.preedits == [], "direct, X11 app without text: no underline", app.preedits)
app.close()

app = App("gtk3-im:firefox", resets_after_key=True)
app.type("xin vieetj ")
check(app.text == "xin việt ", "direct, X11 app resetting after each key: the words", app.text)
app.close()

if not no_x:
    app = App("gtk3-im:code", surrounding=False, resets_after_key=True)
    app.type("xin vieetj ")
    check(
        app.text == "xin việt " and app.preedits == [],
        "direct, X11 app without text resetting after each key: the words",
        (app.text, app.preedits),
    )
    app.close()

# A copy behind the word makes the replacement delete with BackSpace and wait for the app; a cursor
# key pressed meanwhile must land after the new letters.
app = App("gtk3-im:gedit")
app.type("xin ")
app.report = lambda: None
app.type("vieet")
app.events.clear()
app.burst([(IBus.KEY_j, 36), (IBus.KEY_Left, 105)])
commits = [i for i, e in enumerate(app.events) if e[0] == "commit"]
lefts = [i for i, e in enumerate(app.events) if e[0] == "forward" and e[1] == "Left"]
check(
    commits and lefts and lefts[0] > commits[-1],
    "direct, X11 app: a cursor key held during the wait follows the new letters",
    app.events,
)
check(
    [app.events[i][2] for i in lefts] == [105],
    "direct, X11 app: the held cursor key keeps its keycode",
    (app.events, app.passed),
)
check(app.text == "xin việt", "direct, X11 app: the word before the held cursor key", app.text)
app.close()

# A click on X11 resets the context and moves the cursor the app reports.
app = App("gtk3-im:gedit")
app.type("xin vie")
click()
app.ic.reset()
app.ic.set_surrounding_text(IBus.Text.new_from_string(app.text), 0, 0)
pump(100)
app.type("e")
check(app.text == "xin viee", "direct, X11 app: a click mid-word deletes nothing", app.text)
app.close()

app = App("gtk3-im:gedit")
app.type("xin vie")
click()
app.ic.reset()
app.text = "abc def"
app.report()
pump(100)
app.type("e")
check(
    app.text == "abc defe", "direct, X11 app: a click onto another line deletes nothing", app.text
)
app.close()

# VTE claims surrounding text and never reports any.
app = App("gtk3-im:gnome-terminal-server")
app.report = lambda: None
app.type("xin vie")
click()
app.ic.reset()
pump(100)
app.type("e")
check(app.text == "xin viee", "direct, terminal claiming text: a click deletes nothing", app.text)
app.close()

# Without the text, the reset is all that tells a click.
app = App("gtk3-im:xterm", surrounding=False)
app.type("xin vie")
click()
app.ic.reset()
pump(100)
app.type("e ")
check(
    app.text == "xin viee ",
    "direct, X11 app without text: a click mid-word deletes nothing",
    app.text,
)
app.close()

set_setting("CapitalizeStartOfText", "True")
app = App("gtk3-im:gedit")
app.text = "abc\n"
app.report()
pump(100)
app.type("vieetj ")
check(app.text == "abc\nViệt ", "direct, X11 app: capitalizes at the start of a line", app.text)
app.close()
set_setting("CapitalizeStartOfText", "False")

# As in the fcitx5 edition, an address bar types straight in; the core checks for a completion first.
app = App("gnome-shell", IBus.InputPurpose.URL)
app.type("vieetj ")
check(app.text == "việt ", "direct, address bar: the word", app.text)
check("việt" not in app.preedits, "direct, address bar: typed straight in", app.preedits)
app.close()


# A tone key typed over a selected word puts the tone on that word. Only X11 apps get the key itself:
# through GNOME Shell a word typed over a selection goes into the preedit.
def retone_selection():
    app = App("gtk3-im:gedit", reports_anchor=False)
    app.type("xin chao xyz")
    check(app.text == "xin chao xyz", "direct, before selecting: the words", app.text)
    # Selecting with the mouse clicks, and the app resets the context.
    click()
    app.ic.reset()
    app.select(4, 8)
    app.type("f")
    return app


app = retone_selection()
check(app.text == "xin chào xyz", "direct, tone key over a selected word: retoned", app.text)
app.key(IBus.KEY_Tab)
pump(200)
check(
    app.text == "xin f xyz",
    "direct, tone key over a selected word: Tab puts the key back",
    app.text,
)
app.close()
set_setting("RetoneSelection", "False")
app = retone_selection()
check(app.text == "xin f xyz", "direct, retone off: the key replaces the word", app.text)
app.close()
set_setting("RetoneSelection", "True")


# A tone key typed right after a word the user clicked behind retones it too, in every app.
def retone_after_click(name):
    app = App(name)
    app.type("xin chao")
    click()
    app.ic.reset()
    app.select(8, 8)
    app.type("f")
    pump(200)
    return app


for name in ("gnome-shell", "gtk3-im:gedit"):
    app = retone_after_click(name)
    check(
        app.text == "xin chào", f"direct, {name}, tone key after a clicked word: retoned", app.text
    )
    app.key(IBus.KEY_Tab)
    pump(200)
    check(
        app.text == "xin chaof",
        f"direct, {name}, after a clicked word: Tab puts the key back",
        app.text,
    )
    app.close()
set_setting("RetoneSelection", "False")
app = retone_after_click("gnome-shell")
check(app.text == "xin chaof", "direct, retone off: the key after a clicked word stays", app.text)
app.close()
set_setting("RetoneSelection", "True")

# A word that starts with / is a chat command or a path, so it stays as typed unless turned off.
app = App("slash")
app.type("/vieetj ")
check(app.text == "/vieetj ", "a word after / stays as typed", app.text)
app.close()
set_setting("RawWordAfterSlash", "False")
app = App("slash-off")
app.type("/vieetj ")
check(app.text == "/việt ", "with RawWordAfterSlash off a word after / gets its tone", app.text)
app.close()
set_setting("RawWordAfterSlash", "True")

# The lock screen turns extensions off too, so one enabled before is not enabled again.
shell.set_extension(EXTENSION_INACTIVE)
types_underlined("extension turned off")
check(shell.enable_calls == 1, "extension turned off: not enabled again", shell.enable_calls)
shell.set_extension(EXTENSION_ACTIVE)
deletes_with_keys("extension turned back on")
shell.info_fails = True
shell.set_extension(EXTENSION_INACTIVE)
types_underlined("extension state unreadable")
shell.info_fails = False
shell.set_extension(EXTENSION_ACTIVE)
shell.stop()
types_underlined("GNOME Shell gone")
set_setting("DirectTyping", "False")

# XIM clients such as Alacritty keep the preedit across a click and send no reset.
app = App("xim", surrounding=False)
app.type("xin vie")
click()
app.type("e ")
check(app.text == "xin viee ", "XIM app: a click mid-word keeps the word", app.text)
app.close()


def labels(props):
    found = {}
    i = 0
    while props is not None and (prop := props.get(i)) is not None:
        found[prop.get_key()] = prop.get_label().get_text()
        found.update(labels(prop.get_sub_props()))
        i += 1
    return found


def checked_items(props):
    found = set()
    i = 0
    while props is not None and (prop := props.get(i)) is not None:
        if prop.get_state() == IBus.PropState.CHECKED:
            found.add(prop.get_key())
        found |= checked_items(prop.get_sub_props())
        i += 1
    return found


def prop_states(props):
    found = {}
    i = 0
    while props is not None and (prop := props.get(i)) is not None:
        found[prop.get_key()] = prop.get_state()
        found.update(prop_states(prop.get_sub_props()))
        i += 1
    return found


def hidden_items(props):
    found = set()
    i = 0
    while props is not None and (prop := props.get(i)) is not None:
        if not prop.get_visible():
            found.add(prop.get_key())
        found |= hidden_items(prop.get_sub_props())
        i += 1
    return found


# GNOME Shell takes the whole menu once after the engine is chosen, then only single updates.
class GnomeMenu:
    def __init__(self):
        self.states = None
        self.labels = {}
        self.hidden = set()

    def register(self, props):
        if self.states is None and props.get(0) is not None:
            self.states = prop_states(props)
            self.labels = labels(props)
            self.hidden = hidden_items(props)

    def update(self, prop):
        if self.states is not None and prop.get_key() in self.states:
            self.states[prop.get_key()] = prop.get_state()
            self.labels[prop.get_key()] = prop.get_label().get_text()
            (self.hidden.discard if prop.get_visible() else self.hidden.add)(prop.get_key())

    def checked(self):
        return {
            key for key, state in (self.states or {}).items() if state == IBus.PropState.CHECKED
        }


english_mark = os.path.join(os.environ["XDG_STATE_HOME"], "ngosen", "english")


# A macro typed in English: the abbreviation is already in the app, so it must be deleted first.
def macro_in_english(name, before="", between=None, after="", **kwargs):
    app = App(name, **kwargs)
    app.type(before)
    tap_ctrl_shift(app)
    app.type("ko")
    if between:
        between()
    app.type(" ")
    tap_ctrl_shift(app)
    app.type(after)
    app.close()
    return app.text


got = macro_in_english("macro-english")
check(got == "không ", "macro in English: expands by default, as in fcitx5", got)
got = macro_in_english("macro-english-terminal", purpose=IBus.InputPurpose.TERMINAL)
check(got == "ko ", "macro in English: not in a terminal", got)
got = macro_in_english("gtk3-im:code")
check(got == "ko ", "macro in English: not in a code editor", got)
# An app set to Off from the mode menu, such as a game, gets its keys untouched.
app = App("macro-english-app-off")
app.key(IBus.KEY_grave)
pump(200)
app.key(IBus.KEY_e)
pump(500)
app.type("ko ")
with open(os.path.join(config_dir, "ngosen-app-rules.conf")) as f:
    rules = f.read().splitlines()
check(
    app.text == "ko " and "macro-english-app-off=0" in rules,
    "macro in English: not in an app set to Off",
    (app.text, rules),
)
app.close()
got = macro_in_english("macro-english-no-text", surrounding=False)
check(got == "không ", "macro in English: a field without text deletes with keys", got)
got = macro_in_english("gnome-shell", surrounding=False)
check(got == "ko ", "macro in English: a field that can delete nothing keeps the abbreviation", got)
# A reload makes a new engine, which would no longer hold the abbreviation the app shows.
got = macro_in_english(
    "macro-english-reload", between=lambda: set_setting("DoubleSpaceToPeriod", "True")
)
set_setting("DoubleSpaceToPeriod", "False")
check(got == "không ", "macro in English: a settings change before the space keeps the word", got)
# The change still applies once the word is over; two spaces become ". " only in Vietnamese.
got = macro_in_english(
    "reload-after-word", between=lambda: set_setting("DoubleSpaceToPeriod", "True"), after="ban  "
)
set_setting("DoubleSpaceToPeriod", "False")
check(got == "không ban. ", "macro in English: a change held for the word applies after it", got)
got = macro_in_english("gnome-shell", before="xin ")
check(got == "xin không ", "macro in English: GNOME Shell deletes through the text", got)


# A macro expands only in the typing it is set for.
def scoped_macros(name):
    app = App(name)
    app.type("eng hn ")
    tap_ctrl_shift(app)
    app.type("eng hn ko ")
    tap_ctrl_shift(app)
    app.close()
    return app.text


macro_table = os.path.join(config_dir, "ngosen-macro-table.conf")
write_file(
    macro_table,
    "[Macro/0]\nKey=ko\nValue=không\n[Macro/1]\nKey=eng\nValue=English\nScope=English\n"
    '[Macro/2]\nKey=hn\nValue="Hà Nội"\nScope=Vietnamese\n',
)
got = scoped_macros("macro-scope")
check(got == "eng Hà Nội English hn không ", "macro scope: each typing expands its own", got)
set_setting("EnableMacroInOffMode", "False")
got = scoped_macros("macro-scope-kept-off")
check(
    got == "eng Hà Nội English hn ko ",
    "macro scope: one set for English expands though the others are kept to Vietnamese",
    got,
)
# A shell would run the lines of a macro one by one.
write_file(
    macro_table,
    '[Macro/0]\nKey=ko\nValue=không\n[Macro/1]\nKey=sig\nValue="An\\nNgó Sen"\n',
)
app = App("macro-lines")
app.type("sig ko ")
check(app.text == "An\nNgó Sen không ", "macro of two lines: expands in a text field", app.text)
app.close()
app = App("macro-lines-terminal", purpose=IBus.InputPurpose.TERMINAL)
app.type("sig ko ")
check(app.text == "sig không ", "macro of two lines: stays as typed in a terminal", app.text)
app.close()
write_file(macro_table, "[Macro/0]\nKey=ko\nValue=không\n")

app = App("toggle")
app.type("vieetj")
tap_ctrl_shift(app)
check(app.commits == ["việt"], "toggle: the word being typed is committed once", app.commits)
check(os.path.exists(english_mark), "toggle: English is remembered", english_mark)
app.type(" vieetj")
check(
    app.commits == ["việt"] and app.text == "việt vieetj", "toggle: English goes through", app.text
)
tap_ctrl_shift(app, IBus.ModifierType.MOD2_MASK)
check(not os.path.exists(english_mark), "toggle: a tap with NumLock on switches back", english_mark)
app.type(" vieetj ")
check(
    app.text == "việt việt việt ",
    "toggle: Vietnamese again, with the English word retyped",
    app.text,
)
app.close()

# Ctrl stays down while Shift is tapped again and again.
app = App("toggle-shift-again")
ctrl, shift = IBus.ModifierType.CONTROL_MASK, IBus.ModifierType.SHIFT_MASK
release = IBus.ModifierType.RELEASE_MASK


def tap_shift_only(*held):
    app.ic.process_key_event(IBus.KEY_Shift_L, 0, ctrl)
    for key in held:
        app.key(key, ctrl | shift)
    app.ic.process_key_event(IBus.KEY_Shift_L, 0, ctrl | shift | release)
    pump(200)


app.ic.process_key_event(IBus.KEY_Control_L, 0, 0)
tap_shift_only()
check(os.path.exists(english_mark), "toggle: switches as Shift comes up", english_mark)
tap_shift_only()
check(not os.path.exists(english_mark), "toggle: Shift again, Ctrl held: back", english_mark)
tap_shift_only(IBus.KEY_T)
check(not os.path.exists(english_mark), "toggle: Ctrl+Shift+T after a tap", english_mark)
tap_shift_only()
app.ic.process_key_event(IBus.KEY_Control_L, 0, ctrl | release)
pump(200)
check(os.path.exists(english_mark), "toggle: Ctrl coming up does not switch again", english_mark)
app.close()

# Deleting to retype with Ctrl still down would erase whole words.
app = App("toggle-retype-later")
app.type("vieetj")
app.ic.process_key_event(IBus.KEY_Control_L, 0, 0)
tap_shift_only()
check(app.text == "vieetj", "toggle: no retype while Ctrl is held", app.text)
app.ic.process_key_event(IBus.KEY_Control_L, 0, ctrl | release)
pump(200)
check(app.text == "việt", "toggle: retyped once Ctrl is up", app.text)
if os.path.exists(english_mark):
    tap_ctrl_shift(app)
app.close()

app = App("toggle-not-a-tap")
ctrl_shift = IBus.ModifierType.CONTROL_MASK | IBus.ModifierType.SHIFT_MASK
app.ic.process_key_event(IBus.KEY_Control_L, 0, 0)
app.ic.process_key_event(IBus.KEY_Shift_L, 0, IBus.ModifierType.CONTROL_MASK)
app.key(IBus.KEY_T, ctrl_shift)
app.ic.process_key_event(IBus.KEY_Shift_L, 0, ctrl_shift | IBus.ModifierType.RELEASE_MASK)
app.ic.process_key_event(
    IBus.KEY_Control_L, 0, IBus.ModifierType.CONTROL_MASK | IBus.ModifierType.RELEASE_MASK
)
pump(200)
check(not os.path.exists(english_mark), "toggle: Ctrl+Shift+T is not a tap", english_mark)
tap_ctrl_shift(app, hold_ms=800)
check(os.path.exists(english_mark), "toggle: a slow tap still switches, as in fcitx5", english_mark)
if os.path.exists(english_mark):
    tap_ctrl_shift(app)
tap_ctrl_shift(app, hold_ms=1300)
check(not os.path.exists(english_mark), "toggle: a long hold is not a tap", english_mark)
app.close()

# Firefox on X11 resets after every key it is let through, the modifiers too. The engine tells those
# resets from clicks only where it watches clicks itself.
app = App("toggle-reset")
ctrl, shift = IBus.ModifierType.CONTROL_MASK, IBus.ModifierType.SHIFT_MASK
release = IBus.ModifierType.RELEASE_MASK


def reset_quickly():
    app.ic.reset()
    pump(20)


app.ic.process_key_event(IBus.KEY_Control_L, 0, 0)
reset_quickly()
app.ic.process_key_event(IBus.KEY_Shift_L, 0, ctrl)
reset_quickly()
app.ic.process_key_event(IBus.KEY_Shift_L, 0, ctrl | shift | release)
reset_quickly()
app.ic.process_key_event(IBus.KEY_Control_L, 0, ctrl | release)
pump(200)
check(os.path.exists(english_mark), "toggle: a reset between the keys still taps", english_mark)
# Leave Vietnamese on even when the check failed, so later checks fail only for their own reason.
if os.path.exists(english_mark):
    tap_ctrl_shift(app)
app.close()

app = App("toggle-click")
app.ic.process_key_event(IBus.KEY_Control_L, 0, 0)
app.ic.process_key_event(IBus.KEY_Shift_L, 0, ctrl)
click()
app.ic.process_key_event(IBus.KEY_Shift_L, 0, ctrl | shift | release)
app.ic.process_key_event(IBus.KEY_Control_L, 0, ctrl | release)
pump(200)
check(
    not os.path.exists(english_mark),
    "toggle: a click while Ctrl+Shift is held does not switch",
    english_mark,
)
if os.path.exists(english_mark):
    tap_ctrl_shift(app)
app.close()

# Shift switched as it came up; Ctrl may stay down for a Ctrl+click.
app = App("toggle-ctrl-held")
app.ic.process_key_event(IBus.KEY_Control_L, 0, 0)
app.ic.process_key_event(IBus.KEY_Shift_L, 0, ctrl)
app.ic.process_key_event(IBus.KEY_Shift_L, 0, ctrl | shift | release)
pump(1300)
app.ic.process_key_event(IBus.KEY_Control_L, 0, ctrl | release)
pump(200)
check(
    os.path.exists(english_mark),
    "toggle: Ctrl held long after a quick Shift does not switch back",
    english_mark,
)
if os.path.exists(english_mark):
    tap_ctrl_shift(app)
app.close()

# A compositor grab can eat the last release; the next tap must not depend on it.
app = App("toggle-lost-release")
app.ic.process_key_event(IBus.KEY_Control_L, 0, 0)
app.ic.process_key_event(IBus.KEY_Shift_L, 0, ctrl)
app.ic.process_key_event(IBus.KEY_Shift_L, 0, ctrl | shift | release)
pump(700)
check(os.path.exists(english_mark), "toggle: a tap whose last release is lost", english_mark)
tap_ctrl_shift(app)
check(
    not os.path.exists(english_mark),
    "toggle: a tap after a lost release still switches",
    english_mark,
)
if os.path.exists(english_mark):
    tap_ctrl_shift(app)
app.close()

# As in the fcitx5 edition, the shortcut comes after the switch and leaves it alone.
app = App("toggle-ctrl-v")
app.ic.process_key_event(IBus.KEY_Control_L, 0, 0)
app.ic.process_key_event(IBus.KEY_Shift_L, 0, ctrl)
app.ic.process_key_event(IBus.KEY_Shift_L, 0, ctrl | shift | release)
app.key(IBus.KEY_v, ctrl)
app.ic.process_key_event(IBus.KEY_Control_L, 0, ctrl | release)
pump(200)
check(os.path.exists(english_mark), "toggle: Ctrl+V after the switch keeps it", english_mark)
if os.path.exists(english_mark):
    tap_ctrl_shift(app)
app.close()

app = App("toggle-password", purpose=IBus.InputPurpose.PASSWORD)
tap_ctrl_shift(app)
check(not os.path.exists(english_mark), "toggle: nothing in a password field", english_mark)
app.close()

# Each settings change rebuilds the engine, which must keep typing English.
app = App("toggle-settings")
tap_ctrl_shift(app)
set_setting("CapitalizeMacro", "True")
app.type("vieetj ")
check(
    app.text == "vieetj " and app.commits == [],
    "toggle: English stays after a settings change",
    app.text,
)
app.close()
app = App("toggle-new-field")
app.type("vieetj ")
check(app.text == "vieetj ", "toggle: English in a field opened after the switch", app.text)
tap_ctrl_shift(app)
app.close()

set_setting("DirectTyping", "True")
app = App("toggle-direct")
app.type("vieetj")
tap_ctrl_shift(app)
app.type(" abc")
check(app.text == "việt abc", "toggle: a word typed straight in stays once", app.text)
tap_ctrl_shift(app)
app.type(" vieetj ")
check(app.text == "việt abc việt ", "toggle: typing straight in again after English", app.text)
app.close()
app = App("toggle-direct-twice", surrounding=True)
tap_ctrl_shift(app)
tap_ctrl_shift(app)
app.type("vieetj ")
check(app.text == "việt ", "toggle: there and back before the first word", app.text)
app.close()
# As in fcitx5 the key switches every app, so an app switched to English follows a later switch elsewhere.
first = App("toggle-all-first")
tap_ctrl_shift(first)
second = App("toggle-all-second")
tap_ctrl_shift(second)
second.close()
first.ic.focus_in()
pump(300)
first.type("vieetj ")
check(first.text == "việt ", "toggle: a switch in one app switches every app", first.text)
first.close()
# Under each app, as the check of this one runs, the toggle keys leave switches behind.
if os.path.exists(os.path.join(config_dir, "ngosen-app-switch.conf")):
    os.remove(os.path.join(config_dir, "ngosen-app-switch.conf"))


# The mode menu: its key ends the word, then a key picks Sen, underline or Off for the app.
# Đoán dấu on and a file that still asks for emoji: neither emoji nor word suggestions are items.
set_setting("GuessDiacritics", "True")
set_setting("EmojiSuggestions", "True")
set_setting("ShowModeEmoji", "True")
set_setting("ShowModeSuggest", "True")


def menu_app(name, hints=0):
    app = App(name, hints=hints)
    # Without this capability IBus draws the menu in its own panel instead of telling the app.
    app.ic.set_capabilities(
        IBus.Capabilite.FOCUS
        | IBus.Capabilite.PREEDIT_TEXT
        | IBus.Capabilite.SURROUNDING_TEXT
        | IBus.Capabilite.LOOKUP_TABLE
        | IBus.Capabilite.AUXILIARY_TEXT
    )
    app.menu = None
    app.title = None
    # IBus frees the table after the signal, so keep its labels rather than the table.
    listen(
        app.ic,
        "update-lookup-table",
        lambda _ic, table, visible: setattr(
            app,
            "menu",
            [table.get_candidate(i).get_text() for i in range(table.get_number_of_candidates())]
            if visible
            else None,
        ),
    )
    app.ic.connect("hide-lookup-table", lambda _ic: setattr(app, "menu", None))
    listen(
        app.ic,
        "update-lookup-table",
        lambda _ic, table, _visible: setattr(
            app, "row", (table.get_orientation(), table.is_cursor_visible())
        ),
    )
    # GNOME Shell numbers a candidate whose label is missing or empty.
    listen(
        app.ic,
        "update-lookup-table",
        lambda _ic, table, _visible: setattr(
            app,
            "labels",
            [
                label.get_text() if (label := table.get_label(i)) else ""
                for i in range(table.get_number_of_candidates())
            ],
        ),
    )
    listen(
        app.ic,
        "update-auxiliary-text",
        lambda _ic, text, visible: setattr(app, "title", text.get_text() if visible else None),
    )
    app.ic.connect("hide-auxiliary-text", lambda _ic: setattr(app, "title", None))
    return app


def setting(key):
    with open(settings_path) as f:
        return next((line for line in f.read().splitlines() if line.startswith(key + "=")), "")


app_modes_path = os.path.join(config_dir, "ngosen-app-rules.conf")


def app_mode(name):
    if not os.path.exists(app_modes_path):
        return ""
    with open(app_modes_path) as f:
        return next((line for line in f.read().splitlines() if line.startswith(name + "=")), "")


app = menu_app("menu")
app.type("vieetj")
app.key(IBus.KEY_grave)
pump(200)
check(app.text == "việt", "menu: its key ends the word", app.text)
items = app.menu or []
check(
    items
    == [
        "Gõ Sen  ✓",
        "Gạch chân",
        "Tắt",
        "Teencode: tắt",
        "Vim mode: tắt",
        "Ký hiệu LaTeX: tắt",
    ],
    "menu: ` shows the three modes and the switches, with a mark on the mode in use",
    items,
)
# No desktop file names the test app, so the title keeps its program name.
check(app.title == "Chế độ gõ cho menu", "menu: its title names the app", app.title)
app.key(IBus.KEY_q)
pump(500)
check(app.menu is None, "menu: a pick closes it", app.menu)
check(app.title == "Gạch chân", "menu: the note of the pick replaces the title", app.title)
check(
    app_mode("menu") == "menu=5" and setting("DirectTyping") == "DirectTyping=True",
    "menu: q keeps the underline for this app only",
    (app_mode("menu"), setting("DirectTyping")),
)
app.type(" vieetj ")
check(
    "việt" in app.preedits and app.text == "việt việt ",
    "menu: the next word is underlined",
    app.preedits,
)
other = menu_app("menu-other")
other.type("vieetj")
check(
    other.text == "việt" and "việt" not in other.preedits,
    "menu: another app still types with Sen",
    other.preedits,
)
other.close()
app.ic.focus_in()
pump(300)
app.type("nam")
check(
    "nam" in app.preedits,
    "menu: the app keeps its underline after another app had the focus",
    app.preedits,
)
app.key(IBus.KEY_grave)
pump(200)
check(
    app.menu
    == [
        "Gõ Sen",
        "Gạch chân  ✓",
        "Tắt",
        "Teencode: tắt",
        "Vim mode: tắt",
        "Ký hiệu LaTeX: tắt",
    ],
    "menu: the mark follows the mode kept for the app",
    app.menu,
)
app.key(IBus.KEY_1)
pump(500)
check(
    app_mode("menu") == "",
    "menu: 1 picks the shared mode, Sen, and forgets the pick for this app",
    app_mode("menu"),
)
app.key(IBus.KEY_grave)
app.key(IBus.KEY_grave)
pump(200)
check(app.text == "việt việt nam`", "menu: ` twice types `", app.text)
app.key(IBus.KEY_grave)
app.key(IBus.KEY_Escape)
pump(200)
check(
    app.menu is None and app.title is None and app.text == "việt việt nam`",
    "menu: Esc closes it with its title and types nothing",
    (app.title, app.text),
)
app.key(IBus.KEY_grave)
app.key(IBus.KEY_e)
pump(500)
check(
    app_mode("menu") == "menu=0" and not os.path.exists(english_mark),
    "menu: e turns Vietnamese off for this app only",
    (app_mode("menu"), os.path.exists(english_mark)),
)
app.type(" vieetj`")
check(app.text == "việt việt nam` vieetj`", "menu: while Off ` types itself", app.text)
other = menu_app("menu-other")
other.type("vieetj ")
check(other.text == "việt ", "menu: Off in one app leaves another in Vietnamese", other.text)
other.close()
app.ic.focus_in()
pump(300)
# Switching every app would leave this one in English, so the key offers the menu instead, as in fcitx5.
tap_ctrl_shift(app)
check(
    app.menu is not None and app.text.endswith("vieetj`") and app_mode("menu") == "menu=0",
    "menu: the toggle key opens the menu in an app set to Off",
    (app.menu, app.text, app_mode("menu")),
)
if app.menu is not None:
    app.key(IBus.KEY_Escape)
    pump(200)
# Under each app, as the check of this one runs, the toggle keys leave switches behind.
if os.path.exists(os.path.join(config_dir, "ngosen-app-switch.conf")):
    os.remove(os.path.join(config_dir, "ngosen-app-switch.conf"))
set_setting("ToggleScope", "Each app")
tap_ctrl_shift(app)
app.type("vieetj ")
check(
    app.text.endswith("`việt ") and app_mode("menu") == "menu=0",
    "menu: switching each app, the toggle key types Vietnamese again in an app set to Off",
    (app.text, app_mode("menu")),
)
set_setting("ToggleScope", "All apps")
app.close()

# A key no item takes closes the menu and is typed as usual, so a stray ` costs nothing.
app = menu_app("menu-other-key")
app.key(IBus.KEY_grave)
pump(200)
app.type("dda")
pump(200)
check(
    app.menu is None and app.text == "đa",
    "menu: a key no item takes closes it and types",
    (app.menu, app.text),
)
app.close()

# Qt and XIM clients of any app share one name, so a pick there changes the mode every app follows.
app = menu_app("QIBusInputContext")
app.key(IBus.KEY_grave)
app.key(IBus.KEY_q)
pump(500)
check(
    setting("DirectTyping") == "DirectTyping=False" and app_mode("QIBusInputContext") == "",
    "menu: in an app without a name of its own q turns Sen off for every app",
    (setting("DirectTyping"), app_mode("QIBusInputContext")),
)
app.key(IBus.KEY_grave)
app.key(IBus.KEY_1)
pump(500)
check(
    setting("DirectTyping") == "DirectTyping=True",
    "menu: there 1 turns Sen on again",
    setting("DirectTyping"),
)
app.close()

# On Plasma, ibus-ui-gtk3 relays every Wayland app under one name, as GNOME Shell does.
app = menu_app("wayland")
app.key(IBus.KEY_grave)
pump(200)
check(
    app.title == "Chế độ gõ",
    "menu: the title names no app for a client of every Wayland app",
    app.title,
)
app.key(IBus.KEY_q)
pump(500)
check(
    setting("DirectTyping") == "DirectTyping=False" and app_mode("wayland") == "",
    "menu: there q turns Sen off for every app instead of keeping it for one name",
    (setting("DirectTyping"), app_mode("wayland")),
)
app.key(IBus.KEY_grave)
app.key(IBus.KEY_1)
pump(500)
app.close()

set_setting("ModeMenuKey", "Shift+asciitilde")
app = menu_app("menu-tilde")
app.key(IBus.KEY_grave)
app.key(IBus.KEY_asciitilde, IBus.ModifierType.SHIFT_MASK)
pump(200)
check(app.text == "`" and app.menu is not None, "menu: Shift+~ opens it instead of `", app.text)
app.key(IBus.KEY_asciitilde, IBus.ModifierType.SHIFT_MASK)
pump(200)
check(app.text == "`~" and app.menu is None, "menu: Shift+~ twice types ~", app.text)
app.close()
set_setting("ModeMenuKey", "grave")

app = menu_app("menu-password")
app.ic.set_content_type(IBus.InputPurpose.PASSWORD, 0)
app.key(IBus.KEY_grave)
pump(200)
check(app.text == "`" and app.menu is None, "menu: a password field types `", app.text)
app.close()

set_setting("InputMethod", "VIQR")
app = menu_app("menu-viqr")
app.type("a` ")
check(app.text == "à " and app.menu is None, "menu: VIQR keeps ` for its tone", app.text)
app.close()
set_setting("InputMethod", "Telex")
set_setting("DirectTyping", "False")

# As in fcitx5 the menu closes once the user clicks away or leaves it alone.
app = menu_app("menu-idle")
app.key(IBus.KEY_grave)
pump(4000)
check(app.menu is not None, "menu: still open 4 seconds on", app.menu)
pump(1300)
check(app.menu is None, "menu: left alone it closes after 5 seconds", app.menu)
app.close()
app = menu_app("menu-report")
app.key(IBus.KEY_grave)
pump(400)
# IBus drops a report the same as the last one, so each adds text after the caret, which stays.
app.ic.set_surrounding_text(IBus.Text.new_from_string("x"), 0, 0)
pump(20)
app.key(IBus.KEY_Down)
pump(300)
check(app.menu is not None, "menu: a report followed by a key keeps it", app.menu)
pump(300)
app.ic.set_surrounding_text(IBus.Text.new_from_string("xy"), 0, 0)
pump(300)
check(app.menu is None, "menu: a late report with no key after it closes it", app.menu)
app.close()
app = menu_app("menu-caret")
app.type("viet ")
app.key(IBus.KEY_grave)
pump(400)
app.ic.set_surrounding_text(IBus.Text.new_from_string(app.text), 0, 0)
pump(50)
check(app.menu is None, "menu: a caret moved with no key closes it at once", app.menu)
app.close()
app = menu_app("menu-click-away")
app.key(IBus.KEY_grave)
pump(200)
click()
pump(300)
check(app.menu is None, "menu: a click closes it", app.menu)
app.close()

# The panel's clicks and arrows reach the menu, as GNOME Shell sends them.
panel = TrayPanel()
bus.request_name(IBus.SERVICE_PANEL, 0)
pump(300)
app = menu_app("menu-click")
app.key(IBus.KEY_grave)
pump(200)
panel.candidate_clicked(0, 1, 0)
pump(500)
check(
    app.menu is None and app_mode("menu-click") == "menu-click=2",
    "menu: a click on Sen picks it",
    app_mode("menu-click"),
)
app.close()
set_setting("DirectTyping", "True")
app = menu_app("menu-arrow")
app.key(IBus.KEY_grave)
pump(200)
panel.cursor_down()
pump(200)
app.key(IBus.KEY_Return)
pump(500)
# As in fcitx5 the cursor starts on the mode the app types in.
check(
    app_mode("menu-arrow") == "menu-arrow=5",
    "menu: the panel's arrow moves from the shared Sen to the underline",
    app_mode("menu-arrow"),
)
app.key(IBus.KEY_grave)
pump(200)
# Off follows the underline, as the typing modes come before the switches in fcitx5.
panel.cursor_down()
pump(200)
app.key(IBus.KEY_Return)
pump(500)
check(
    app_mode("menu-arrow") == "menu-arrow=0",
    "menu: with the underline picked the arrow moves from it to Off",
    app_mode("menu-arrow"),
)
app.close()
# Later checks reuse app names and expect the shared mode.
os.remove(app_modes_path)

# Settings of the menu an older release wrote no longer change it; only the switches can be hidden.
set_setting("ShowModePreedit", "False")
set_setting("ModeOrder", "Off,Sen,Emoji,Preedit")
set_setting("ShortcutOff", "x")
set_setting("ShowModeVim", "False")
app = menu_app("menu-order")
app.key(IBus.KEY_grave)
pump(200)
check(
    app.menu == ["Gõ Sen  ✓", "Gạch chân", "Tắt", "Teencode: tắt", "Ký hiệu LaTeX: tắt"],
    "menu: fixed order, the typing modes always there and a hidden switch left out",
    app.menu,
)
app.key(IBus.KEY_x)
pump(300)
check(
    app.menu is None and app.text == "x" and app_mode("menu-order") == "",
    "menu: a key an older release gave OFF closes it and types",
    (app.menu, app.text),
)
app.close()
set_setting("ShowModeVim", "True")

# Vim mode is switched for the app in use and kept in the file the fcitx5 edition uses.
vim_apps_path = os.path.join(config_dir, "ngosen-vim-apps.conf")


def vim_apps():
    if not os.path.exists(vim_apps_path):
        return []
    with open(vim_apps_path) as f:
        return [line for line in f.read().splitlines() if line and not line.startswith("#")]


app = menu_app("menu-vim")
app.key(IBus.KEY_grave)
pump(200)
app.key(IBus.KEY_v)
pump(300)
check(
    app.menu is None and vim_apps() == ["menu-vim"],
    "menu: v switches Vim mode on for this app",
    vim_apps(),
)
app.key(IBus.KEY_grave)
pump(200)
check("Vim mode: bật" in (app.menu or []), "menu: the Vim item says it is on", app.menu)
app.key(IBus.KEY_v)
pump(300)
check(
    vim_apps() == [] and app_mode("menu-vim") == "",
    "menu: v again switches it off, the app's mode untouched",
    vim_apps(),
)
app.close()
# GNOME Shell relays many apps under its own name; Vim mode then stays with the field in focus.
app = menu_app("gnome-shell")
app.key(IBus.KEY_grave)
pump(200)
app.key(IBus.KEY_v)
pump(300)
app.key(IBus.KEY_grave)
pump(200)
check(
    "Vim mode: bật" in (app.menu or []) and vim_apps() == [],
    "menu: an app without a name keeps Vim mode for its field, not in the file",
    (app.menu, vim_apps()),
)
app.key(IBus.KEY_Escape)
app.close()
app = menu_app("gnome-shell")
app.key(IBus.KEY_grave)
pump(200)
check(
    "Vim mode: tắt" in (app.menu or []),
    "menu: the next field without a name starts without Vim mode",
    app.menu,
)
app.key(IBus.KEY_Escape)
app.close()
# As in fcitx5, each field keeps its choice until it goes away, not only while it has focus.
first = menu_app("xim")
first.key(IBus.KEY_grave)
pump(200)
first.key(IBus.KEY_v)
pump(300)
first.key(IBus.KEY_grave)
pump(200)
first.key(IBus.KEY_t)
pump(300)
check(
    not os.path.exists(os.path.join(config_dir, "ngosen-teencode-apps.conf")),
    "menu: a field without a name keeps teencode out of the file",
    config_dir,
)
first.ic.focus_out()
pump(200)
second = menu_app("xim")
second.key(IBus.KEY_grave)
pump(200)
check(
    "Vim mode: tắt" in (second.menu or []) and "Teencode: tắt" in (second.menu or []),
    "menu: another field without a name starts without Vim mode or teencode",
    second.menu,
)
second.key(IBus.KEY_Escape)
second.ic.focus_out()
pump(200)
first.ic.focus_in()
pump(200)
first.key(IBus.KEY_grave)
pump(200)
check(
    "Vim mode: bật" in (first.menu or []) and "Teencode: bật" in (first.menu or []),
    "menu: a field without a name keeps Vim mode and teencode when it gets focus back",
    first.menu,
)
first.key(IBus.KEY_Escape)
first.close()
second.close()

# Teencode is switched for the app in use and kept in the file the fcitx5 edition uses.
teencode_apps_path = os.path.join(config_dir, "ngosen-teencode-apps.conf")


def teencode_apps():
    if not os.path.exists(teencode_apps_path):
        return []
    with open(teencode_apps_path) as f:
        return [line for line in f.read().splitlines() if line and not line.startswith("#")]


app = menu_app("teen")
app.type("zuwowngf ")
pump(300)
check(
    app.text == "zuwowngf ",
    "teencode: off by default, a teencode word goes back to its keys",
    app.text,
)
app.key(IBus.KEY_grave)
pump(200)
app.key(IBus.KEY_t)
pump(300)
check(
    app.menu is None and teencode_apps() == ["teen"],
    "menu: t switches teencode on for this app",
    (app.menu, teencode_apps()),
)
app.type(" zuwowngf ")
pump(300)
check(
    app.text == "zuwowngf  zường ", "teencode: the next word in the field keeps its marks", app.text
)
app.close()
# A new field of the same app reads the switch from the file.
app = menu_app("teen")
app.type("zuwowngf ")
pump(300)
check(app.text == "zường ", "teencode: on for the app, the word keeps its marks", app.text)
app.key(IBus.KEY_grave)
pump(200)
check(
    "Teencode: bật" in (app.menu or []),
    "menu: the teencode item says it is on",
    app.menu,
)
app.key(IBus.KEY_t)
pump(300)
check(teencode_apps() == [], "menu: t again switches teencode off", teencode_apps())
app.type(" zuwowngf ")
pump(300)
check(
    app.text == "zường  zuwowngf ", "teencode: off again, the word goes back to its keys", app.text
)
app.close()

# LaTeX symbols are switched for the app in use and kept in the file the fcitx5 edition uses.
latex_apps_path = os.path.join(config_dir, "ngosen-latex-apps.conf")


def latex_apps():
    if not os.path.exists(latex_apps_path):
        return []
    with open(latex_apps_path) as f:
        return [line for line in f.read().splitlines() if line and not line.startswith("#")]


app = menu_app("latex")
app.type("\\alpha ")
pump(300)
check(app.text == "\\alpha ", "latex: off by default, a command stays as typed", app.text)
app.key(IBus.KEY_grave)
pump(200)
app.key(IBus.KEY_l)
pump(300)
check(
    app.menu is None and latex_apps() == ["latex"],
    "menu: l switches LaTeX symbols on for this app",
    (app.menu, latex_apps()),
)
app.type("\\alpha ")
pump(300)
check(app.text == "\\alpha α ", "latex: on for the app, a command turns into its symbol", app.text)
app.key(IBus.KEY_grave)
pump(200)
check(
    "Ký hiệu LaTeX: bật" in (app.menu or []),
    "menu: the LaTeX item says it is on",
    app.menu,
)
app.key(IBus.KEY_l)
pump(300)
check(latex_apps() == [], "menu: l again switches LaTeX symbols off", latex_apps())
app.close()

# Emoji and word suggestions are gone: what an earlier release left turns nothing on.
old_lists = [
    os.path.join(config_dir, n) for n in ("ngosen-emoji-apps.conf", "ngosen-suggest-apps.conf")
]
for path in old_lists:
    write_file(path, "old-lists\n")
set_setting("EmojiBuiltinWords", "True")
set_setting("EmojiOfferAt", "After each word")
app = menu_app("old-lists")
app.type("cuwowif")
pump(300)
check(
    app.menu is None,
    "emoji: no offer, even in an app an earlier release turned them on in",
    app.menu,
)
app.type(" ")
app.key(IBus.KEY_grave)
pump(200)
check(
    app.menu is not None and not any("emoji" in item or "Gợi ý chữ" in item for item in app.menu),
    "menu: no emoji or word suggestions item",
    app.menu,
)
app.key(IBus.KEY_g)
pump(300)
check(
    app.menu is None and app.text == "cười g",
    "menu: g closes it and types, as a key no item takes",
    (app.menu, app.text),
)
app.close()
for path in old_lists:
    os.remove(path)

# The cycle key is gone, as in fcitx5; a key an older release saved for it reaches the app.
set_setting("CycleModeKey", "Control+m")
app = menu_app("cycle")
app.key(IBus.KEY_m, IBus.ModifierType.CONTROL_MASK)
pump(300)
check(
    app.passed == ["m"] and app_mode("cycle") == "",
    "cycle: an old cycle key goes to the app and changes no mode",
    (app.passed, app_mode("cycle")),
)
app.close()

# Switching each app, as in fcitx5 each app keeps the language the toggle key last chose in it; an app
# never switched follows the last switch.
set_setting("ToggleScope", "Each app")
app_switches_path = os.path.join(config_dir, "ngosen-app-switch.conf")


def app_switch(name):
    if not os.path.exists(app_switches_path):
        return None
    with open(app_switches_path) as f:
        text = f.read()
    marker = "App=" + name + "\n"
    if marker not in text:
        return None
    return text.split(marker, 1)[1].split("\n", 1)[0]


first = App("switch-first")
tap_ctrl_shift(first)
first.type("vieetj ")
check(
    first.text == "vieetj " and app_switch("switch-first") == "Vietnamese=False",
    "switch: the toggle key keeps English for the app",
    (first.text, app_switch("switch-first")),
)
second = App("switch-second")
second.type("vieetj ")
check(
    second.text == "vieetj ", "switch: an app never switched follows the last switch", second.text
)
tap_ctrl_shift(second)
second.type("vieetj ")
check(
    second.text.endswith(" việt ") and app_switch("switch-second") == "Vietnamese=True",
    "switch: the toggle key in another app keeps Vietnamese there",
    (second.text, app_switch("switch-second")),
)
second.close()
first.ic.focus_in()
pump(300)
first.type("vieetj ")
check(first.text == "vieetj vieetj ", "switch: the first app stays in English", first.text)
third = App("switch-third")
third.type("vieetj ")
check(third.text == "việt ", "switch: a new app follows the last switch again", third.text)
third.close()
first.ic.focus_in()
pump(300)
# In English ` types itself, so the menu opens only once the app is back in Vietnamese.
tap_ctrl_shift(first)
first.key(IBus.KEY_grave)
first.key(IBus.KEY_1)
pump(500)
check(
    app_switch("switch-first") is None and app_mode("switch-first") == "",
    "switch: picking the shared mode in the menu forgets the app's switch and pick",
    (app_switch("switch-first"), app_mode("switch-first")),
)
first.type("vieetj ")
check(first.text.endswith(" việt "), "switch: the picked mode types Vietnamese", first.text)
# A switch written elsewhere, such as by a restore, counts before the next key is typed.
write_file(app_switches_path, "[Switches]\n[Switches/0]\nApp=switch-first\nVietnamese=False\n\n")
os.utime(app_switches_path, (time.time() + 5, time.time() + 5))
tap_ctrl_shift(first)
check(
    app_switch("switch-first") == "Vietnamese=True",
    "switch: the toggle key reads the app's language before it switches",
    app_switch("switch-first"),
)
first.close()
# Later checks start in Vietnamese whatever this one did.
if os.path.exists(english_mark):
    os.remove(english_mark)
if os.path.exists(app_switches_path):
    os.remove(app_switches_path)
os.remove(app_modes_path)
set_setting("ToggleScope", "All apps")


# Cứu chữ: English typed by mistake is retyped once Vietnamese comes back.
def typed_in_english(app, keys):
    tap_ctrl_shift(app)
    app.type(keys)


set_setting("DirectTyping", "False")
app = menu_app("retype-at-once")
typed_in_english(app, "vieetj")
tap_ctrl_shift(app)
pump(300)
check(app.text == "việt", "retype: every word takes marks, so it is retyped at once", app.text)
app.key(IBus.KEY_Tab)
pump(300)
check(app.text == "vieetj", "retype: Tab puts back what was typed", app.text)
app.close()

# A private window marks its fields private: kept out of logs, but still a field the user types words in.
app = menu_app("retype-private", IBus.InputHints.PRIVATE)
typed_in_english(app, "vieetj")
tap_ctrl_shift(app)
pump(300)
check(app.text == "việt", "retype: a private field is retyped too", app.text)
app.close()

# A word Telex leaves alone may be English on purpose, so the change is only offered.
app = menu_app("retype-offer")
typed_in_english(app, "xin chaof the")
tap_ctrl_shift(app)
check(
    app.menu == ["xin chaof the → xin chào the"] and app.text == "xin chaof the",
    "retype: the offer is in the candidate list",
    (app.menu, app.text),
)
app.key(IBus.KEY_Return)
pump(300)
check(app.text == "xin chào the" and app.menu is None, "retype: Enter takes the offer", app.text)
app.close()

app = menu_app("retype-click")
typed_in_english(app, "xin chaof the")
tap_ctrl_shift(app)
panel.candidate_clicked(0, 1, 0)
pump(300)
check(app.text == "xin chào the", "retype: a click on the offer takes it", app.text)
app.close()

# The tray menu of ibus-ui-gtk3 is shown while the fake context has the focus. It shows and switches
# the language of the field typed in last, which may differ from the language a new app follows.
for path in (os.path.join(config_dir, "ngosen-app-switch.conf"), english_mark):
    if os.path.exists(path):
        os.remove(path)
set_setting("ToggleScope", "Each app")
tray = panel
first = App("tray-first")
tap_ctrl_shift(first)
first.ic.focus_out()
second = App("tray-second")
tap_ctrl_shift(second)
second.ic.focus_out()
first.ic.focus_in()
pump(300)
check(
    logs_after(lambda: first.ic.focus_out() or pump(300), "Focus in: fake"),
    "tray: the menu is shown in the fake context",
    log_path,
)
check(
    tray.symbols[-1:] == ["E"],
    "tray: the menu shows the English of the field typed in last",
    tray.symbols,
)
# Fields without a panel of their own send their notices here too.
tray.notices, tray.tables = [], 0
flips = []
for _ in range(3):
    tray.property_activate("InputMode", IBus.PropState.CHECKED)
    pump(500)
    flips.append(tray.symbols[-1])
check(flips == ["V", "E", "V"], "tray: each click flips the language at once", flips)
check(
    tray.notices == [] and tray.tables == 0,
    "tray: no notice or offer without a field",
    (tray.notices, tray.tables),
)
first.ic.focus_in()
pump(300)
first.type("vieejt ")
check(
    first.commits[-1:] == ["việt "], "tray: the field typed in last types Vietnamese", first.commits
)
check(
    app_switch_of("tray-first") == "Vietnamese=True" and app_switch_of("fake") is None,
    "tray: the click is saved for that app",
    (app_switch_of("tray-first"), app_switch_of("fake")),
)
first.close()
# Qt and XIM clients have no name of their own, so there the click changes only the shared language.
anonymous = App("QIBusInputContext")
anonymous.ic.focus_out()
pump(300)
tray.property_activate("InputMode", IBus.PropState.CHECKED)
pump_until(lambda: os.path.exists(english_mark), 5000)
check(
    app_switch_of("fake") is None and os.path.exists(english_mark),
    "tray: after a field with no name the click changes the shared language",
    (app_switch_of("fake"), os.path.exists(english_mark)),
)
# Back to Vietnamese: the checks below expect the shared language as they found it.
tray.property_activate("InputMode", IBus.PropState.CHECKED)
pump_until(lambda: not os.path.exists(english_mark), 5000)
check(not os.path.exists(english_mark), "tray: a second click restores Vietnamese", english_mark)
for path in (os.path.join(config_dir, "ngosen-app-switch.conf"), english_mark):
    if os.path.exists(path):
        os.remove(path)
set_setting("ToggleScope", "All apps")
# Switching every app, a click for an app set to Off has no field to open the menu in.
off = menu_app("tray-off")
off.key(IBus.KEY_grave)
pump(200)
off.key(IBus.KEY_e)
pump(500)
off.ic.focus_out()
pump(300)
tray.notices = []
tray.property_activate("InputMode", IBus.PropState.CHECKED)
pump(500)
check(
    tray.notices[-1:] == ["App này đang ở chế độ tiếng Anh"] and not os.path.exists(english_mark),
    "tray: switching every app, a click for an app set to Off says so and switches nothing",
    (tray.notices, os.path.exists(english_mark)),
)
off.close()
bus.release_name(IBus.SERVICE_PANEL)
pump(300)

app = menu_app("retype-focus")
typed_in_english(app, "vieetj")
app.ic.focus_out()
pump(200)
app.ic.focus_in()
pump(200)
tap_ctrl_shift(app)
pump(300)
check(app.text == "vieetj", "retype: keys typed before a focus change are forgotten", app.text)
app.close()

# Without its text a field shows a click only by a reset, or to the engine watching clicks.
app = App("retype-reset", surrounding=False)
typed_in_english(app, "vieetj")
app.ic.reset()
pump(100)
tap_ctrl_shift(app)
pump(300)
check(app.text == "vieetj", "retype: keys typed before a reset are forgotten", app.text)
app.close()

app = App("retype-no-text", surrounding=False)
typed_in_english(app, "vieetj")
tap_ctrl_shift(app)
pump(300)
check(app.text == "việt", "retype: offered where the engine watches clicks", app.text)
app.close()

# An address bar may select its completion after the typed text, and the deletion would take that first.
app = App("retype-url", purpose=IBus.InputPurpose.URL)
typed_in_english(app, "vieetj")
tap_ctrl_shift(app)
pump(300)
check(app.text == "vieetj", "retype: not in an address bar", app.text)
app.close()

set_setting("DirectTyping", "True")
app = App("gtk3-im:gedit")
typed_in_english(app, "vieetj")
tap_ctrl_shift(app)
pump(300)
check(app.text == "việt", "retype: Gõ Sen retypes too", app.text)
app.close()
set_setting("DirectTyping", "False")

set_setting("RetypeAfterSwitch", "False")
app = App("retype-off")
typed_in_english(app, "vieetj")
tap_ctrl_shift(app)
pump(300)
check(app.text == "vieetj", "retype: off in the settings", app.text)
app.close()
set_setting("RetypeAfterSwitch", "True")

set_setting("ToggleKey", "Alt+z")
app = App("toggle-note")
# Without this capability IBus shows the note in its own panel instead of telling the app.
app.ic.set_capabilities(
    IBus.Capabilite.FOCUS | IBus.Capabilite.PREEDIT_TEXT | IBus.Capabilite.AUXILIARY_TEXT
)
note = []
listen(
    app.ic,
    "update-auxiliary-text",
    lambda _ic, text, visible: note.append(text.get_text() if visible else ""),
)
app.ic.connect("hide-auxiliary-text", lambda _ic: note.append(""))
# Alt+Z switches on the press, so its releases come after the note.
alt = IBus.ModifierType.MOD1_MASK
app.ic.process_key_event(IBus.KEY_Alt_L, 0, 0)
app.key(IBus.KEY_z, alt)
app.ic.process_key_event(IBus.KEY_Alt_L, 0, alt | IBus.ModifierType.RELEASE_MASK)
pump(200)
check(note[-1:] == ["Tiếng Anh"], "toggle: the note stays after the keys are let go", note)
app.type("a")
check(note[-1:] == [""], "toggle: the note goes at the next key", note)
app.key(IBus.KEY_z, alt)
app.ic.process_key_event(IBus.KEY_Alt_L, 0, alt | IBus.ModifierType.RELEASE_MASK)
pump(200)
app.ic.focus_out()
pump(200)
app.ic.focus_in()
pump(200)
check(note[-1:] == [""], "toggle: the note stays gone at the next focus in", note)
app.close()

app = App("toggle-alt-z")
app.type("vieetj")
app.key(IBus.KEY_z, IBus.ModifierType.MOD1_MASK)
check(os.path.exists(english_mark), "toggle: Alt+Z switches on the press", english_mark)
check(app.commits == ["việt"], "toggle: Alt+Z commits the word being typed once", app.commits)
check("z" not in app.passed, "toggle: the app never sees Alt+Z", app.passed)
app.key(IBus.KEY_z, IBus.ModifierType.MOD1_MASK)
check(not os.path.exists(english_mark), "toggle: Alt+Z again switches back", english_mark)
# A held key repeats its press before any release.
alt = IBus.ModifierType.MOD1_MASK
app.ic.process_key_event(IBus.KEY_z, 0, alt)
app.ic.process_key_event(IBus.KEY_z, 0, alt)
app.ic.process_key_event(IBus.KEY_z, 0, alt | IBus.ModifierType.RELEASE_MASK)
app.ic.process_key_event(IBus.KEY_Alt_L, 0, alt | IBus.ModifierType.RELEASE_MASK)
pump(200)
check(os.path.exists(english_mark), "toggle: holding Alt+Z switches once", english_mark)
# A grab can eat the release of Z too; the next Alt+Z must still switch.
app.ic.process_key_event(IBus.KEY_z, 0, alt)
app.ic.process_key_event(IBus.KEY_Alt_L, 0, alt | IBus.ModifierType.RELEASE_MASK)
pump(200)
app.key(IBus.KEY_z, alt)
check(os.path.exists(english_mark), "toggle: Alt+Z after a lost Z release switches", english_mark)
if not os.path.exists(english_mark):
    app.key(IBus.KEY_z, alt)
app.key(IBus.KEY_z, IBus.ModifierType.MOD1_MASK)
tap_ctrl_shift(app)
check(
    not os.path.exists(english_mark),
    "toggle: Ctrl+Shift does nothing once Alt+Z is set",
    english_mark,
)
app.close()
set_setting("ToggleKey", "")
app = App("toggle-off")
tap_ctrl_shift(app)
check(not os.path.exists(english_mark), "toggle: no key when turned off", english_mark)
app.close()
# Only Ctrl+Shift switches early: letting go of Shift first with other keys may still become a shortcut.
set_setting("ToggleKey", "Alt+Shift_L")
app = App("toggle-alt-shift")
alt, shift = IBus.ModifierType.MOD1_MASK, IBus.ModifierType.SHIFT_MASK
release = IBus.ModifierType.RELEASE_MASK
app.ic.process_key_event(IBus.KEY_Alt_L, 0, 0)
app.ic.process_key_event(IBus.KEY_Shift_L, 0, alt)
app.ic.process_key_event(IBus.KEY_Shift_L, 0, alt | shift | release)
pump(200)
check(not os.path.exists(english_mark), "toggle: Alt+Shift waits for Alt", english_mark)
app.ic.process_key_event(IBus.KEY_Alt_L, 0, alt | release)
pump(200)
check(os.path.exists(english_mark), "toggle: Alt+Shift switches once Alt is up", english_mark)
app.ic.process_key_event(IBus.KEY_Alt_L, 0, 0)
app.ic.process_key_event(IBus.KEY_Shift_L, 0, alt)
app.ic.process_key_event(IBus.KEY_Shift_L, 0, alt | shift | release)
app.key(IBus.KEY_Left, alt)
app.ic.process_key_event(IBus.KEY_Alt_L, 0, alt | release)
pump(200)
check(os.path.exists(english_mark), "toggle: Alt+Shift then Alt+Left does not", english_mark)
app.close()
set_setting("ToggleKey", "Control+Shift_L Control+Shift_R Shift+Control_L Shift+Control_R")
if os.path.exists(english_mark):
    app = App("toggle-back")
    tap_ctrl_shift(app)
    app.close()

# A click in the GNOME input source menu, which the panel sends as a property activation.
menus = []
menu_labels = {}
gnome = GnomeMenu()
app = App("menu")
app.ic.set_capabilities(
    IBus.Capabilite.FOCUS
    | IBus.Capabilite.PREEDIT_TEXT
    | IBus.Capabilite.SURROUNDING_TEXT
    | IBus.Capabilite.PROPERTY
)
listen(app.ic, "register-properties", lambda _ic, props: menus.append(checked_items(props)))
listen(app.ic, "register-properties", lambda _ic, props: menu_labels.update(labels(props)))
listen(app.ic, "register-properties", lambda _ic, props: gnome.register(props))
listen(app.ic, "update-property", lambda _ic, prop: gnome.update(prop))
symbols = []
listen(
    app.ic,
    "update-property",
    lambda _ic, prop: (
        symbols.append(prop.get_symbol().get_text()) if prop.get_key() == "InputMode" else None
    ),
)
app.ic.focus_out()
app.ic.focus_in()
pump(300)
check(gnome.states is not None, "menu: GNOME gets the menu", gnome.states)
# GNOME Shell rebuilds its menu on each item update, which stalls it when every focus change sends them.
updates = []
listen(app.ic, "update-property", lambda _ic, prop: updates.append(prop.get_key()))
for _ in range(3):
    app.ic.focus_out()
    app.ic.focus_in()
    pump(100)
check(updates == [], "menu: a focus change resends no unchanged item", len(updates))
app.ic.property_activate("InputMethod/VNI", IBus.PropState.CHECKED)
pump_until(
    lambda: file_has(settings_path, "InputMethod=VNI") and "InputMethod/VNI" in gnome.checked(),
    5000,
)
with open(settings_path) as f:
    saved = f.read()
check("InputMethod=VNI" in saved, "menu: the choice is saved", saved)
check(
    menu_labels.get("EnableMacro") == "✔ Gõ tắt",
    "menu: in Vietnamese whatever the desktop language",
    menu_labels.get("EnableMacro"),
)
check(
    bool(menus) and "InputMethod/VNI" in menus[-1] and "InputMethod/Telex" not in menus[-1],
    "menu: shows the new choice",
    menus,
)
check(
    "InputMethod/VNI" in gnome.checked() and "InputMethod/Telex" not in gnome.checked(),
    "menu: GNOME shows the new choice",
    gnome.checked(),
)
app.type("vie65t ")
check(app.commits == ["việt "], "menu: the next word uses the new choice", app.commits)
# GNOME Shell sends the state a plain item shows, so a click on "✔ ..." comes as checked.
app.ic.property_activate("EnableMacro", IBus.PropState.CHECKED)
pump_until(
    lambda: (
        file_has(settings_path, "EnableMacro=False")
        and gnome.labels.get("EnableMacro") == "✖ Gõ tắt"
    ),
    5000,
)
with open(settings_path) as f:
    check("EnableMacro=False" in f.read(), "menu: a click turns an on item off", settings_path)
check(
    gnome.labels.get("EnableMacro") == "✖ Gõ tắt",
    "menu: GNOME shows the new setting",
    gnome.labels.get("EnableMacro"),
)
# The engine reloads settings only between words, while clicks and the menu go by the file.
app.type("vie")
check(app.preedit == "vie", "menu: a word is underlined before the click", app.preedit)
app.ic.property_activate("EnableMacro", IBus.PropState.UNCHECKED)
pump_until(lambda: gnome.labels.get("EnableMacro") == "✔ Gõ tắt", 5000)
check(
    gnome.labels.get("EnableMacro") == "✔ Gõ tắt",
    "menu: a click while a word is underlined shows the new setting",
    gnome.labels.get("EnableMacro"),
)
app.ic.property_activate("EnableMacro", IBus.PropState.CHECKED)
pump_until(lambda: file_has(settings_path, "EnableMacro=False"), 5000)
with open(settings_path) as f:
    check(
        "EnableMacro=False" in f.read(),
        "menu: two clicks while a word is underlined put the setting back",
        settings_path,
    )
app.type(" ")
# As when the settings window changes it while the field keeps focus and no key is typed.
set_setting("EnableMacro", "True")
pump(1000)
check(
    "EnableMacro" in gnome.checked(),
    "menu: a change in the settings file shows at once",
    gnome.checked(),
)
# The tray menu is the same for everyone; a line an older release wrote to hide an item does nothing.
set_setting("ShowMenuCharset", "False")
pump(1000)
check(gnome.hidden == set(), "menu: no item can be hidden", gnome.hidden)
set_setting("UiLanguage", "English")
pump(1000)
check(
    (gnome.labels.get("EnableMacro") or "").endswith(" Macro"),
    "menu: an English interface reaches GNOME at once",
    gnome.labels.get("EnableMacro"),
)
set_setting("UiLanguage", "Vietnamese")
pump(1000)
check(
    (gnome.labels.get("EnableMacro") or "").endswith(" Gõ tắt"),
    "menu: and Vietnamese again",
    gnome.labels.get("EnableMacro"),
)
updates.clear()
tap_ctrl_shift(app)
check(updates == ["InputMode"], "menu: the toggle key resends only its own item", updates)
check(symbols[-1:] == ["E"], "menu: the top bar shows E in English", symbols)
check("InputMode" not in gnome.checked(), "menu: the Vietnamese item is unchecked", gnome.checked())
# A plain item like the other on/off items: GNOME Shell sends the state it shows, so a click on
# "✖ ..." comes as unchecked, and a click must flip the language whatever state it carries.
check(
    gnome.labels.get("InputMode") == "✖ Tiếng Việt",
    "menu: the Vietnamese item is marked like the other on/off items",
    gnome.labels.get("InputMode"),
)
app.ic.property_activate("InputMode", IBus.PropState.UNCHECKED)
pump_until(
    lambda: (
        symbols[-1:] == ["V"]
        and not os.path.exists(english_mark)
        and gnome.labels.get("InputMode") == "✔ Tiếng Việt"
    ),
    5000,
)
check(symbols[-1:] == ["V"], "menu: clicking the item switches back", symbols)
check(
    gnome.labels.get("InputMode") == "✔ Tiếng Việt",
    "menu: the click shows the mark again",
    gnome.labels.get("InputMode"),
)
check(not os.path.exists(english_mark), "menu: the click is remembered", english_mark)
before = len(app.commits)
app.type("vie65t")
app.ic.property_activate("InputMode", IBus.PropState.CHECKED)
pump_until(lambda: len(app.commits) > before, 5000)
check(
    app.commits[before:] == ["việt"],
    "menu: the click commits the word being typed once",
    app.commits,
)
# A menu built before the language changed sends the other state; the click still flips.
app.ic.property_activate("InputMode", IBus.PropState.CHECKED)
pump(500)
check(symbols[-1:] == ["V"], "menu: a click with a stale state still flips", symbols)
# A restore in the settings window writes the switches of each app, then the marker, while a field
# has focus.
write_file(app_switches_path, "[Switches]\n")
write_file(english_mark, "")
check(symbols[-1:] == ["E"], "menu: a marker written elsewhere switches to English", symbols)
before = len(app.commits)
app.type("vie65t ")
check(app.commits[before:] == [], "menu: English after the marker is written", app.commits)
os.remove(english_mark)
pump(1000)
check(symbols[-1:] == ["V"], "menu: a marker removed elsewhere switches back", symbols)
app.type("vie65t ")
check(app.commits[-1:] == ["việt "], "menu: Vietnamese after the marker is removed", app.commits)
# Switching each app, this app is kept in Vietnamese while every other is English; a change of scope
# in the middle of a word waits for its end and must still show the language it brings.
set_setting("ToggleScope", "Each app")
write_file(app_switches_path, "[Switches]\n[Switches/0]\nApp=menu\nVietnamese=True\n\n")
write_file(english_mark, "")
pump(1000)
app.type("vie")
set_setting("ToggleScope", "All apps")
pump(500)
app.type("65t a")
pump(300)
check(symbols[-1:] == ["E"], "menu: a new scope applied after the word shows English", symbols)
os.remove(english_mark)
write_file(app_switches_path, "[Switches]\n")
pump(1000)
# ibus-ngosen-toggle, run by a desktop shortcut, leaves a request the engine takes as the toggle key.
toggle_request = os.path.join(os.path.dirname(english_mark), "toggle")
write_file(toggle_request, "")
pump(500)
check(
    symbols[-1:] == ["E"] and os.path.exists(english_mark) and not os.path.exists(toggle_request),
    "toggle command: switches the field in focus and takes the request",
    (symbols[-1:], os.path.exists(english_mark), os.path.exists(toggle_request)),
)
app.ic.focus_out()
pump(300)
# As ibus-ngosen-toggle writes it, in place rather than renamed into place.
open(toggle_request, "w").close()
pump(1000)
check(
    not os.path.exists(english_mark) and not os.path.exists(toggle_request),
    "toggle command: with no field it switches what apps start in",
    (os.path.exists(english_mark), os.path.exists(toggle_request)),
)
app.ic.focus_in()
pump(300)
app.type("vie65t ")
check(
    app.commits[-1:] == ["việt "],
    "toggle command: the next field types Vietnamese",
    app.commits[-1:],
)
# ibus-ngosen-save-log leaves a request; the engine saves the log and names the file in its answer.
save_request = os.path.join(os.path.dirname(english_mark), "save-log-1")
save_reply = os.path.join(os.path.dirname(english_mark), "saved-log-1")
open(save_request, "w").close()
pump(1000)
saved = open(save_reply).read() if os.path.exists(save_reply) else ""
check(
    not os.path.exists(save_request)
    and os.path.basename(saved).startswith("typing-")
    and "việt" in (open(saved).read() if os.path.exists(saved) else ""),
    "save-log command: saves the log and answers with its path",
    (os.path.exists(save_request), saved),
)
for leftover in (save_reply, saved):
    if leftover and os.path.exists(leftover):
        os.remove(leftover)
toggle_dir = os.path.dirname(english_mark)


def toggle_requests():
    return [n for n in os.listdir(toggle_dir) if n.startswith("toggle")]


# A check that failed must not leave English or requests behind for the next ones.
def clean_toggle():
    for name in toggle_requests():
        os.remove(os.path.join(toggle_dir, name))
    if os.path.exists(english_mark):
        os.remove(english_mark)
    pump(1000)


# Two presses before the engine reads either are two switches, back where they started.
for name in ("toggle-1", "toggle-2"):
    open(os.path.join(toggle_dir, name), "w").close()
pump(1000)
check(
    not os.path.exists(english_mark) and toggle_requests() == [],
    "toggle command: two quick requests switch twice",
    (os.path.exists(english_mark), toggle_requests()),
)
clean_toggle()
# With another input method in use a request is dropped, not kept until Ngó Sen is back.
bus.set_global_engine("xkb:us::eng")
pump(500)
open(os.path.join(toggle_dir, "toggle"), "w").close()
pump(1000)
check(
    not os.path.exists(english_mark) and toggle_requests() == [],
    "toggle command: dropped while another input method is in use",
    (os.path.exists(english_mark), toggle_requests()),
)
clean_toggle()
bus.set_global_engine("ngosen")
app.ic.focus_out()
app.ic.focus_in()
pump(500)
state_dir = os.path.join(os.environ["XDG_STATE_HOME"], "ngosen")
app.ic.property_activate("SaveTypingLog", IBus.PropState.UNCHECKED)
pump_until(lambda: bool(glob.glob(os.path.join(state_dir, "typing-*.log"))), 5000)
saved_logs = sorted(glob.glob(os.path.join(state_dir, "typing-*.log")))
check(len(saved_logs) == 1, "menu: saves a typing log", saved_logs)
if saved_logs:
    with open(saved_logs[0]) as f:
        check("việt" in f.read(), "menu: the typing log holds the last words", saved_logs[0])
    modes = (os.stat(state_dir).st_mode & 0o777, os.stat(saved_logs[0]).st_mode & 0o777)
    check(modes == (0o700, 0o600), "menu: only the user can read the typing log", modes)
app.close()


class PrimaryOwner:
    """Owns the X11 primary selection and hands out text, as Firefox does through Xwayland."""

    class Request(ctypes.Structure):
        _fields_ = [
            ("type", ctypes.c_int),
            ("serial", ctypes.c_ulong),
            ("send_event", ctypes.c_int),
            ("display", ctypes.c_void_p),
            ("owner", ctypes.c_ulong),
            ("requestor", ctypes.c_ulong),
            ("selection", ctypes.c_ulong),
            ("target", ctypes.c_ulong),
            ("property", ctypes.c_ulong),
            ("time", ctypes.c_ulong),
        ]

    class Notify(ctypes.Structure):
        _fields_ = [
            ("type", ctypes.c_int),
            ("serial", ctypes.c_ulong),
            ("send_event", ctypes.c_int),
            ("display", ctypes.c_void_p),
            ("requestor", ctypes.c_ulong),
            ("selection", ctypes.c_ulong),
            ("target", ctypes.c_ulong),
            ("property", ctypes.c_ulong),
            ("time", ctypes.c_ulong),
        ]

    class PropertyEvent(ctypes.Structure):
        _fields_ = [
            ("type", ctypes.c_int),
            ("serial", ctypes.c_ulong),
            ("send_event", ctypes.c_int),
            ("display", ctypes.c_void_p),
            ("window", ctypes.c_ulong),
            ("atom", ctypes.c_ulong),
            ("time", ctypes.c_ulong),
            ("state", ctypes.c_int),
        ]

    def __init__(self, text, parts=None, focused=False):
        """parts, if given, are sent one by one (ICCCM INCR), as an owner sends a large selection.
        focused gives the owning window the keyboard focus, as the app being typed in has."""
        self.focused = focused
        self.text = text.encode()
        self.parts = [part.encode() for part in parts] if parts else None
        self.asked = 0
        ready = threading.Event()
        threading.Thread(target=self.serve, args=(ready,), daemon=True).start()
        ready.wait(5)

    # Everything on its own display in this thread, since XNextEvent holds the display while it waits.
    def serve(self, ready):
        x = ctypes.CDLL("libX11.so.6")
        x.XOpenDisplay.restype = ctypes.c_void_p
        x.XOpenDisplay.argtypes = [ctypes.c_char_p]
        x.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
        x.XDefaultRootWindow.restype = ctypes.c_ulong
        x.XCreateSimpleWindow.argtypes = (
            [ctypes.c_void_p, ctypes.c_ulong]
            + [ctypes.c_int] * 2
            + [ctypes.c_uint] * 3
            + [ctypes.c_ulong] * 2
        )
        x.XCreateSimpleWindow.restype = ctypes.c_ulong
        x.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
        x.XInternAtom.restype = ctypes.c_ulong
        x.XSetSelectionOwner.argtypes = [
            ctypes.c_void_p,
            ctypes.c_ulong,
            ctypes.c_ulong,
            ctypes.c_ulong,
        ]
        x.XNextEvent.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        x.XChangeProperty.argtypes = [
            ctypes.c_void_p,
            ctypes.c_ulong,
            ctypes.c_ulong,
            ctypes.c_ulong,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_char_p,
            ctypes.c_int,
        ]
        x.XSendEvent.argtypes = [
            ctypes.c_void_p,
            ctypes.c_ulong,
            ctypes.c_int,
            ctypes.c_long,
            ctypes.c_void_p,
        ]
        x.XFlush.argtypes = [ctypes.c_void_p]
        x.XSelectInput.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_long]
        # A requestor that gave up has destroyed its window; Xlib's default handler would exit the test.
        self.on_error = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)(
            lambda *_: 0
        )
        x.XSetErrorHandler(self.on_error)
        d = x.XOpenDisplay(None)
        window = x.XCreateSimpleWindow(d, x.XDefaultRootWindow(d), 0, 0, 1, 1, 0, 0, 0)
        primary, utf8 = 1, x.XInternAtom(d, b"UTF8_STRING", 0)
        incr = x.XInternAtom(d, b"INCR", 0)
        sending = None  # (requestor, property, parts left) while a transfer in parts runs
        if self.focused:
            x.XMapWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
            x.XSetInputFocus.argtypes = [
                ctypes.c_void_p,
                ctypes.c_ulong,
                ctypes.c_int,
                ctypes.c_ulong,
            ]
            x.XMapWindow(d, window)
            x.XSetInputFocus(d, window, 2, 0)  # RevertToParent
        x.XSetSelectionOwner(d, primary, window, 0)
        x.XFlush(d)
        ready.set()
        event = ctypes.create_string_buffer(192)
        while True:
            x.XNextEvent(d, event)
            request = PrimaryOwner.Request.from_buffer(event)
            if request.type == 28 and sending:  # PropertyNotify
                change = PrimaryOwner.PropertyEvent.from_buffer(event)
                requestor, prop, left = sending
                if (change.window, change.atom, change.state) == (requestor, prop, 1):
                    part = left.pop(0)
                    x.XChangeProperty(d, requestor, prop, utf8, 8, 0, part, len(part))
                    x.XFlush(d)
                    if not left:
                        sending = None
                continue
            if request.type != 30:  # SelectionRequest
                continue
            self.asked += 1
            notify = PrimaryOwner.Notify(
                31, 0, 1, d, request.requestor, request.selection, request.target, 0, request.time
            )
            if request.target == utf8 and self.parts:
                # Reading the INCR property deletes it, which asks for the first part.
                x.XSelectInput(d, request.requestor, 1 << 22)  # PropertyChangeMask
                size = struct.pack("l", len(self.text))
                x.XChangeProperty(d, request.requestor, request.property, incr, 32, 0, size, 1)
                sending = (request.requestor, request.property, [*self.parts, b""])
                notify.property = request.property
            elif request.target == utf8:
                x.XChangeProperty(
                    d, request.requestor, request.property, utf8, 8, 0, self.text, len(self.text)
                )
                notify.property = request.property
            x.XSendEvent(d, request.requestor, 0, 0, ctypes.byref(notify))
            x.XFlush(d)


def press_convert(app):
    app.key(IBus.KEY_F6, IBus.ModifierType.CONTROL_MASK | IBus.ModifierType.SHIFT_MASK)
    pump(800)


if not no_x:
    set_setting("InputMethod", "Telex")
    set_setting("DirectTyping", "True")
    # Chrome on X11 reports no text; the selection its window owns tells which word the key went over.
    app = App("gtk3-im:google-chrome", surrounding=False)
    app.type("xin chao xyz")
    click()
    app.cursor, app.anchor = 8, 4
    owner = PrimaryOwner("chao", focused=True)
    pump(300)
    app.type("f")
    check(
        owner.asked and app.text == "xin chào xyz",
        "direct, X11 app without text, tone key over a selected word: retoned",
        (owner.asked, app.text),
    )
    app.key(IBus.KEY_Tab)
    pump(200)
    check(
        app.text == "xin f xyz",
        "direct, X11 app without text, over a selected word: Tab puts the key back",
        app.text,
    )
    app.close()
    # A click after selecting means the word is no longer selected.
    app = App("gtk3-im:google-chrome", surrounding=False)
    app.type("xin chao")
    owner = PrimaryOwner("chao", focused=True)
    pump(300)
    click()
    app.type("f")
    check(
        owner.asked and app.text == "xin chaof",
        "direct, X11 app without text, a click after selecting: the key stays",
        (owner.asked, app.text),
    )
    app.close()
    set_setting("DirectTyping", "False")
    set_setting("InputMethod", "VNI")

# As in fcitx5 the convert key changes the selected text in place with the convert options.
set_setting("ConvertKey", "Control+Shift+F6")
set_setting("ConvertFrom", "Unicode")
set_setting("ConvertTo", "Unicode")
set_setting("ConvertCase", "UPPER CASE")
app = menu_app("convert-gtk")
app.text = "về việt nam"
app.report()
app.select(3, 11)
press_convert(app)
check(
    app.text == "về VIỆT NAM",
    "convert: the selection the app reports is converted in place",
    app.text,
)
app.select(11, 11)
press_convert(app)
check(
    app.text == "về VIỆT NAM"
    and app.title
    == "Bôi đen chữ cần chuyển mã rồi bấm lại phím. App nào không cho thì dán chữ vào trang Chuyển mã.",
    "convert: with nothing selected the text stays and a notice says why",
    (app.text, app.title),
)
app.close()
if not no_x:
    # Firefox reports no selection and keeps the cursor at its start, but puts it in the primary selection.
    owner = PrimaryOwner("việt nam")
    app = menu_app("convert-firefox")
    app.reports_anchor = False
    app.text = "về việt nam"
    app.report()
    app.select(11, 3)
    press_convert(app)
    check(
        owner.asked > 0 and app.text == "về VIỆT NAM",
        "convert: the primary selection is converted where the app reports none",
        (owner.asked, app.text),
    )
    app.close()
    # A large selection comes in parts; the engine collects them all.
    owner = PrimaryOwner("việt nam", parts=["việt ", "nam"])
    app = menu_app("convert-parts")
    app.reports_anchor = False
    app.text = "về việt nam"
    app.report()
    app.select(11, 3)
    press_convert(app)
    check(
        owner.asked > 0 and app.text == "về VIỆT NAM",
        "convert: a primary selection sent in parts is converted whole",
        (owner.asked, app.text),
    )
    app.close()


# The desktop's notification service, which keeps the text of each notice.
class FakeNotifications:
    def __init__(self):
        self.bodies = []
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        node = Gio.DBusNodeInfo.new_for_xml(
            "<node><interface name='org.freedesktop.Notifications'><method name='Notify'>"
            + "".join(f"<arg type='{t}' direction='in'/>" for t in ("s", "u", "s", "s", "s", "as"))
            + "<arg type='a{sv}' direction='in'/><arg type='i' direction='in'/>"
            "<arg type='u' direction='out'/></method></interface></node>"
        )
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            self.object = self.bus.register_object(
                "/org/freedesktop/Notifications", node.interfaces[0], self.on_call, None, None
            )
        self.owner = Gio.bus_own_name_on_connection(
            self.bus, "org.freedesktop.Notifications", Gio.BusNameOwnerFlags.NONE, None, None
        )
        pump(300)

    def on_call(self, _bus, _sender, _path, _interface, _method, args, invocation):
        self.bodies.append(args.unpack()[4])
        invocation.return_value(GLib.Variant("(u)", (1,)))

    def stop(self):
        Gio.bus_unown_name(self.owner)
        self.bus.unregister_object(self.object)


# GNOME Shell takes a long text in parts, each sent once the field shows the one before.
class SlowApp(App):
    slow = False

    def __init__(self, name):
        super().__init__(name)
        self.title = None
        self.ic.set_capabilities(
            IBus.Capabilite.FOCUS
            | IBus.Capabilite.PREEDIT_TEXT
            | IBus.Capabilite.SURROUNDING_TEXT
            | IBus.Capabilite.AUXILIARY_TEXT
        )
        listen(self.ic, "update-auxiliary-text", self.on_title)

    def on_title(self, _context, text, visible):
        self.title = text.get_text() if visible else None

    def report(self):
        if not self.slow:
            super().report()


if not no_x:
    # Through GNOME Shell an app may report less than is selected, so the primary selection must agree.
    owner = PrimaryOwner("việt nam")
    app = SlowApp("gnome-shell")
    app.text = "về việt nam"
    app.report()
    app.select(3, 11)
    press_convert(app)
    check(app.text == "về VIỆT NAM", "convert: the whole selection converts at once", app.text)
    owner = PrimaryOwner("việt nam và nhiều hơn nữa")
    app.text = "về việt nam"
    app.report()
    app.select(3, 11)

    # The code of a key pressed on a real keyboard, which GNOME Shell repeats while it is held.
    def convert_event(state=0):
        both = IBus.ModifierType.CONTROL_MASK | IBus.ModifierType.SHIFT_MASK
        app.ic.process_key_event_async(IBus.KEY_F6, 64, both | state, -1, None, None)
        pump(700)

    for _ in range(3):
        convert_event()
    check(
        app.text == "về việt nam" and (app.title or "").startswith("Chưa chuyển: "),
        "convert: more selected than reported is asked about, and a held key is no answer",
        (app.text, app.title),
    )
    convert_event(IBus.ModifierType.RELEASE_MASK)
    convert_event()
    check(app.text == "về VIỆT NAM", "convert: the key pressed again goes ahead", app.text)
    convert_event(IBus.ModifierType.RELEASE_MASK)
    app.close()
notifications = FakeNotifications()
long_text = "việt nam " * 600
if not no_x:
    owner = PrimaryOwner(long_text, parts=[long_text[:3000], long_text[3000:]])
app = SlowApp("gnome-shell")
app.text = long_text
app.report()
app.select(0, len(long_text))
press_convert(app)
check(app.text == long_text.upper(), "convert: a long text is converted whole", len(app.text))
check(notifications.bodies == [], "convert: no notice for a text converted whole", len(app.text))


def interrupted_conversion():
    app.text = long_text
    app.report()
    app.select(0, len(long_text))
    app.slow = True
    app.key(IBus.KEY_F6, IBus.ModifierType.CONTROL_MASK | IBus.ModifierType.SHIFT_MASK)
    app.ic.focus_out()
    pump(1500)
    app.slow = False
    app.ic.focus_in()
    app.report()
    pump(300)


interrupted_conversion()
check(
    0 < len(app.text) < len(long_text) and long_text.upper().startswith(app.text),
    "convert: leaving the field stops a long text partway",
    len(app.text),
)
check(
    len(notifications.bodies) == 1 and notifications.bodies[0].startswith("Chưa chuyển hết"),
    "convert: a notice says that the rest is left",
    notifications.bodies,
)
press_convert(app)
check(app.text == long_text.upper(), "convert: the key pressed again adds the rest", len(app.text))
# GNOME Shell names no app here, so the rest is not put after other text: it may be another app's.
interrupted_conversion()
app.text = "khác "
app.cursor = app.anchor = None
app.report()
pump(200)
press_convert(app)
check(
    app.text == "khác " and (app.title or "").startswith("Bôi đen chữ cần chuyển mã"),
    "convert: the rest stays out of a field without the converted part",
    (app.text[:20], app.title),
)
app.close()
notifications.stop()
# A key that both the convert and the mode menu settings name converts, as in fcitx5.
set_setting("ConvertKey", "grave")
app = menu_app("convert-menu-key")
app.text = "về việt nam"
app.report()
app.select(3, 11)
app.key(IBus.KEY_grave)
pump(800)
check(
    app.text == "về VIỆT NAM",
    "convert: the convert key wins over the same mode menu key",
    (app.text, app.title),
)
app.key(IBus.KEY_grave, IBus.ModifierType.RELEASE_MASK)
app.close()
set_setting("ConvertKey", "Control+Shift+F6")
# The convert key still converts while the mode menu is open, which it closes.
app = menu_app("convert-menu-open")
app.text = "về việt nam"
app.report()
app.select(3, 11)
app.key(IBus.KEY_grave)
pump(200)
press_convert(app)
check(
    app.text == "về VIỆT NAM",
    "convert: the convert key converts while the mode menu is open",
    (app.text, app.title),
)
app.close()
set_setting("ConvertKey", "")
set_setting("ConvertCase", "Keep")

# Last, since an engine that dies here fails every check after it. A restore may hide the items of
# a menu that is open.
app = menu_app("menu-shrinks")
app.key(IBus.KEY_grave)
pump(200)
for name in ("ShowModeVim", "ShowModeTeencode", "ShowModeLatex"):
    set_setting(name, "False")
app.key(IBus.KEY_Down)
pump(300)
check(
    app.menu == ["Gõ Sen", "Gạch chân  ✓", "Tắt"],
    "menu: hiding the switches while it is open leaves the three modes",
    app.menu,
)
app.key(IBus.KEY_Escape)
pump(300)
app.type("vie65t ")  # the checks above left VNI on
check(
    app.menu is None and app.text.endswith("việt "),
    "menu: the engine keeps typing after the menu shrank",
    (app.menu, app.text),
)
app.close()
finish()
