#!/usr/bin/python3
# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
# Types into the engine as ibus-x11 does for Steam's window, with Sen picked for every app.
# Run by run-with-daemon.sh.
import ctypes
import os
import sys
import time

import gi

gi.require_version("IBus", "1.0")
from gi.repository import GLib, IBus  # noqa: E402

# The versions whose ibus-x11 drops letters committed alone (ibus/ibus#2896).
DROPS_LETTERS = IBus.MINOR_VERSION == 5 and 32 <= IBus.MICRO_VERSION <= 34
CONFIG = os.path.join(os.environ["XDG_CONFIG_HOME"], "ngosen", "ngosen.conf")
failures = 0
# IBus checks these after the handlers return, so they have to outlive the call.
kept = []


def check(ok, what, got=""):
    global failures
    print(f"{'ok  ' if ok else 'FAIL'} {what}" + ("" if ok else f": {got!r}"))
    failures += not ok


def pump(ms):
    end = time.monotonic() + ms / 1000
    while time.monotonic() < end:
        GLib.MainContext.default().iteration(False)
        time.sleep(0.001)


class ClassHint(ctypes.Structure):
    _fields_ = [("name", ctypes.c_char_p), ("cls", ctypes.c_char_p)]


class Windows:
    def __init__(self):
        self.x = ctypes.CDLL("libX11.so.6")
        self.x.XOpenDisplay.restype = ctypes.c_void_p
        self.x.XDefaultRootWindow.restype = self.x.XCreateSimpleWindow.restype = ctypes.c_ulong
        self.display = ctypes.c_void_p(self.x.XOpenDisplay(None))
        self.root = ctypes.c_ulong(self.x.XDefaultRootWindow(self.display))

    def add(self, parent):
        window = self.x.XCreateSimpleWindow(self.display, parent, 0, 0, 100, 100, 0, 0, 0)
        window = ctypes.c_ulong(window)
        self.x.XMapWindow(self.display, window)
        return window

    # Steam focuses a window two levels inside the one that has the class.
    def focus_new(self, name, inner=0):
        window = self.add(self.root)
        hint = ClassHint(name.encode(), b"steam" if inner else name.encode())
        self.x.XSetClassHint(self.display, window, ctypes.byref(hint))
        for _ in range(inner):
            window = self.add(window)
        self.x.XSync(self.display, 0)
        self.x.XSetInputFocus(self.display, window, 1, ctypes.c_ulong(0))
        self.x.XSync(self.display, 0)


class App:
    def __init__(self):
        self.commits, self.preedits = [], []
        self.ic = bus.create_input_context("xim")
        self.ic.set_capabilities(IBus.Capabilite.FOCUS | IBus.Capabilite.PREEDIT_TEXT)
        self.ic.connect("commit-text", lambda _ic, text: self.note(self.commits, text))
        self.ic.connect("update-preedit-text", lambda _ic, text, *_: self.note(self.preedits, text))
        self.ic.focus_in()
        bus.set_global_engine("ngosen")
        pump(500)

    @staticmethod
    def note(texts, text):
        kept.append(text)
        texts.append(text.get_text())

    def key(self, keyval):
        self.ic.process_key_event(keyval, 0, 0)
        pump(30)
        self.ic.process_key_event(keyval, 0, IBus.ModifierType.RELEASE_MASK)
        pump(30)

    def type(self, text):
        for char in text:
            self.key(IBus.unicode_to_keyval(char))


os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
with open(CONFIG, "w") as f:
    f.write("DirectTyping=True\nModeMenuKey=grave\n")
IBus.init()
bus = IBus.Bus()
for _ in range(100):
    if bus.is_connected():
        break
    pump(50)
windows = Windows()

windows.focus_new("xterm")
xterm = App()
xterm.type("vieejt ")
pump(200)
check(
    xterm.commits and "việt" not in xterm.preedits,
    "another X11 app types straight in",
    xterm.commits,
)
xterm.ic.focus_out()

windows.focus_new("steamwebhelper", inner=2)
steam = App()
steam.type("vieejt")
if DROPS_LETTERS:
    check("việt" in steam.preedits and not steam.commits, "Steam keeps the word", steam.commits)
    steam.type(" ")
    pump(200)
    check("".join(steam.commits) == "việt ", "Steam gets the word once", steam.commits)
    # Steam keeps a half-typed word itself when its box is clicked or left, so one from IBus doubles it.
    steam.commits.clear()
    steam.type("vieejt")
    steam.ic.focus_out()
    pump(20)
    steam.ic.focus_in()
    pump(200)
    check(not steam.commits, "Steam alone keeps a half-typed word", steam.commits)
    steam.type("`")
    pump(200)
    steam.key(IBus.KEY_Return)
    pump(300)
    with open(CONFIG) as f:
        check("DirectTyping=False" not in f.read(), "Enter in the menu keeps Sen for other apps")
else:
    check(steam.commits and "việt" not in steam.preedits, "Steam types straight in", steam.commits)

sys.exit(1 if failures else 0)
