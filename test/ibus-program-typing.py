#!/usr/bin/python3
# SPDX-FileCopyrightText: 2027 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
# The mode menu keeps a terminal program in English, and the toggle key's menu gives it Vietnamese again.
# Run by run-with-daemon.sh.
import os
import pty
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import tty

import gi

gi.require_version("IBus", "1.0")
from gi.repository import GLib, IBus  # noqa: E402

CONFIG_DIR = os.path.join(os.environ["XDG_CONFIG_HOME"], "ngosen")
ENGLISH_MARK = os.path.join(os.environ["XDG_STATE_HOME"], "ngosen", "english")
# Reads each key and shows it, as a full-screen editor does.
SHOW_KEYS = "import os\nwhile key := os.read(0, 1): os.write(1, key)"
CTRL, SHIFT = IBus.ModifierType.CONTROL_MASK, IBus.ModifierType.SHIFT_MASK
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


class Program:
    """A program in a terminal of its own, named after its file."""

    def __init__(self, folder, name):
        path = os.path.join(folder, name)
        shutil.copy(os.path.realpath(sys.executable), path)
        self.master, terminal = pty.openpty()
        tty.setraw(terminal)
        self.process = subprocess.Popen(
            [path, "-I", "-S", "-c", SHOW_KEYS],
            stdin=terminal,
            stdout=terminal,
            env={"PYTHONHOME": sys.base_prefix},
            start_new_session=True,
            preexec_fn=lambda: os.close(os.open(os.ttyname(0), os.O_RDWR)),
        )
        os.close(terminal)

    def take(self, char):
        os.write(self.master, char.encode())
        return os.read(self.master, 1) == char.encode()

    def stop(self):
        self.process.send_signal(signal.SIGKILL)
        self.process.wait()
        os.close(self.master)


class Terminal:
    def __init__(self, name):
        self.menu = None
        self.ic = bus.create_input_context(name)
        self.ic.set_capabilities(
            IBus.Capabilite.FOCUS
            | IBus.Capabilite.PREEDIT_TEXT
            | IBus.Capabilite.LOOKUP_TABLE
            | IBus.Capabilite.AUXILIARY_TEXT
        )
        self.ic.connect("update-lookup-table", self.on_table)
        self.ic.connect("hide-lookup-table", lambda _ic: setattr(self, "menu", None))
        self.ic.set_content_type(IBus.InputPurpose.TERMINAL, 0)
        self.ic.focus_in()
        bus.set_global_engine("ngosen")
        pump(500)

    def on_table(self, _ic, table, visible):
        kept.append(table)
        count = table.get_number_of_candidates()
        rows = [table.get_candidate(i).get_text() for i in range(count)]
        self.menu = rows if visible else None

    def key(self, keyval, state=0, program=None):
        taken = self.ic.process_key_event(keyval, 0, state)
        # At once, as a terminal reads it; the key stands for what replaces one the engine took too.
        if program:
            char = IBus.keyval_to_unicode(keyval)
            check(program.take(char), "the program reads the key", char)
        pump(20)
        self.ic.process_key_event(keyval, 0, state | IBus.ModifierType.RELEASE_MASK)
        pump(120)
        return taken

    def type(self, program, text):
        """Types into the program in this terminal; the keys that reached it as typed."""
        keys = [(char, self.key(IBus.unicode_to_keyval(char), program=program)) for char in text]
        return "".join(char for char, taken in keys if not taken)

    def tap_ctrl_shift(self):
        release = IBus.ModifierType.RELEASE_MASK
        for keyval, state in (
            (IBus.KEY_Control_L, 0),
            (IBus.KEY_Shift_L, CTRL),
            (IBus.KEY_Shift_L, CTRL | SHIFT | release),
            (IBus.KEY_Control_L, CTRL | release),
        ):
            self.ic.process_key_event(keyval, 0, state)
            pump(20)
        pump(300)

    def program_row(self):
        rows = [row for row in self.menu or [] if "tiếng Việt trong" in row]
        return rows[0] if rows else None


def saved_programs():
    path = os.path.join(CONFIG_DIR, "ngosen-english-programs.conf")
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [line for line in f.read().splitlines() if line and not line.startswith("#")]


os.makedirs(CONFIG_DIR, exist_ok=True)
with open(os.path.join(CONFIG_DIR, "ngosen.conf"), "w") as f:
    f.write("DirectTyping=True\nModeMenuKey=grave\n")
IBus.init()
bus = IBus.Bus()
for _ in range(100):
    if bus.is_connected():
        break
    pump(50)

programs = tempfile.mkdtemp(dir=os.environ["HOME"])
editor, chat = Program(programs, "editor"), Program(programs, "chat")
pump(500)
terminal = Terminal("kitty")

terminal.key(IBus.KEY_grave)
check(
    terminal.menu and terminal.program_row() is None,
    "no program is named before a key shows which terminal it is",
    terminal.menu,
)
terminal.key(IBus.KEY_Escape)

terminal.type(editor, "abc ")
terminal.key(IBus.KEY_grave)
check(
    terminal.program_row() == "Tắt tiếng Việt trong editor",
    "the menu names the program",
    terminal.menu,
)
terminal.key(IBus.KEY_p)
check(terminal.menu is None, "p closes the menu", terminal.menu)
check(saved_programs() == ["editor"], "and saves the program", saved_programs())
passed = terminal.type(editor, "dd aa`")
check(passed == "dd aa`", "the program gets every key as typed, ` too", passed)

terminal.tap_ctrl_shift()
check(
    terminal.program_row() == "Gõ lại tiếng Việt trong editor",
    "the toggle key opens the menu there",
    terminal.menu,
)
check(not os.path.exists(ENGLISH_MARK), "and switches nothing")
terminal.tap_ctrl_shift()
check(terminal.menu is None, "the toggle key closes it again", terminal.menu)
check(not os.path.exists(ENGLISH_MARK), "and still switches nothing")

# Another tab, by a shortcut the terminal app keeps to itself.
terminal.key(IBus.KEY_t, CTRL)
passed = terminal.type(chat, "a dd")
check(passed == "a d", "another program takes Vietnamese", passed)

terminal.key(IBus.KEY_t, CTRL)
terminal.type(editor, "j")
terminal.tap_ctrl_shift()
terminal.key(IBus.KEY_p)
check(saved_programs() == [], "p in that menu forgets the program", saved_programs())
passed = terminal.type(editor, " dd")
check(passed == " d", "and the program gets Vietnamese again", passed)

terminal.tap_ctrl_shift()
check(terminal.menu is None, "the toggle key opens no menu any more", terminal.menu)
check(os.path.exists(ENGLISH_MARK), "and switches the language as before")

editor.stop()
chat.stop()
print("all program checks passed" if failures == 0 else f"{failures} failed")
sys.exit(1 if failures else 0)
