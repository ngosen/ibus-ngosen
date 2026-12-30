# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""What Đoán dấu learned, the words it changes, and the chat abbreviations, as the engine holds them.

The fcitx5 edition asks its engine over D-Bus; this one leaves a request in the state folder, as
the save-log command does, and reads the answer the engine writes beside it. Both editions keep
what was learned in the same files, so either reads what the other learned.
"""

import os
import tempfile
import time
from collections import namedtuple

from .i18n import _
from .system_check import is_program
from .toggle import state_dir

REQUEST_PREFIX = "ask-"
REPLY_PREFIX = "answer-"
SILENT_SECONDS = 5
WAIT_SECONDS = 2
# The kernel cuts a process name to 15 bytes.
ENGINE_NAME = "ibus-engine-ngosen"[:15]

# Where a run of typing started and ended, as timsen writes them.
START, END = "<s>", "</s>"
# Which chat abbreviations the user took back, as the engine names the file.
KEPT_SHORTHAND = "kept-chat-shorthand"
# The first line of the corrections file, as the engine writes it.
CORRECTIONS_HEADER = "ngosen-corrections 1"

Status = namedtuple("Status", "line error table_missing")
Correction = namedtuple("Correction", "typed meant")
Shorthand = namedtuple("Shorthand", "key text kept")


def not_running_line():
    return _("Ngó Sen is not running. Type something with it, then try again.")


def too_old_line():
    return _("The running Ngó Sen is older than this window. Log out and back in, then try again.")


def fcitx5_line():
    return _(
        "Ngó Sen for fcitx5 is running and keeps what it learned. Quit fcitx5, then try again."
    )


def no_reply_line():
    return _("Ngó Sen did not answer. Try again.")


def _runs(name, proc):
    """Whether this user runs a program called `name`; True when that cannot be told."""
    try:
        names = os.listdir(proc)
    except OSError:
        return True
    uid = os.getuid()
    for each in names:
        if not each.isdigit():
            continue
        folder = os.path.join(proc, each)
        try:
            with open(os.path.join(folder, "comm"), encoding="utf-8", errors="replace") as f:
                if is_program(f.read().strip(), name) and os.stat(folder).st_uid == uid:
                    return True
        except OSError:
            continue
    return False


def engine_running(proc="/proc"):
    """Whether this user runs the engine; True when that cannot be told, so it is asked."""
    return _runs(ENGINE_NAME, proc)


def fcitx5_running(proc="/proc"):
    """Whether fcitx5 runs, which may hold the same learning and save it back over the files."""
    return _runs("fcitx5", proc)


class Asker:
    """Asks the running engine. Calling it gives (status, text), or None when no engine answered;
    ran is then False when no engine runs, so the files are all there is."""

    def __init__(
        self, folder=None, running=engine_running, wait=WAIT_SECONDS, fcitx5=fcitx5_running
    ):
        self.folder = folder
        self.running = running
        self.fcitx5_runs = fcitx5
        self.wait = wait
        self.ran = True
        # An engine that missed one request misses the next ones too, so a page asking a few
        # in a row does not wait for each.
        self.silent_until = 0.0

    def __call__(self, command, argument=""):
        self.ran = self.running()
        if not self.ran or time.monotonic() < self.silent_until:
            return None
        folder = self.folder or state_dir()
        suffix = f"{time.monotonic_ns()}-{os.getpid()}"
        request = os.path.join(folder, REQUEST_PREFIX + suffix)
        reply = os.path.join(folder, REPLY_PREFIX + suffix)
        try:
            os.makedirs(folder, mode=0o700, exist_ok=True)
            # Written under another name first, so the engine never reads half a request.
            descriptor, unfinished = tempfile.mkstemp(dir=folder, prefix=".ask.")
            with os.fdopen(descriptor, "w", encoding="utf-8") as f:
                f.write(f"{command}\n{argument}")
            os.replace(unfinished, request)
        except OSError:
            return None
        deadline = time.monotonic() + self.wait
        while time.monotonic() < deadline:
            try:
                with open(reply, encoding="utf-8", errors="replace") as f:
                    text = f.read()
            except FileNotFoundError:
                time.sleep(0.02)
                continue
            except OSError:
                # An answer that cannot be read tells nothing; callers already handle no answer.
                break
            try:
                os.remove(reply)
            except OSError:
                pass
            status, _sep, rest = text.partition("\n")
            return status, rest
        # The engine runs but has not started in this session, or it hangs.
        self.silent_until = time.monotonic() + SILENT_SECONDS
        try:
            os.remove(request)
        except OSError:
            pass
        return None


def data_dir(env=os.environ):
    data_home = env.get("XDG_DATA_HOME") or os.path.join(env.get("HOME", ""), ".local", "share")
    return os.path.join(data_home, "ngosen")


def learned_path(env=os.environ):
    return os.path.join(data_dir(env), "learned-diacritics")


def shown_path(file, home=None):
    home = home if home is not None else os.path.expanduser("~")
    return "~" + file[len(home) :] if home and file.startswith(home + os.sep) else file


def how_it_learns(file=None):
    """The lines that say what is learned, what is not, and where it is kept."""
    file = file or learned_path()
    return [
        _(
            "It learns words with marks that Ngó Sen put into a field: words you typed with"
            " marks. Not words it guessed itself, and not text from macros."
        ),
        _(
            "Words the guessing table lacks, such as the name gemini, fade, with marks or without."
            " Once their counts add up to more than 260, they are halved, more than once if"
            " needed, as are the runs of two or three words holding one; a word whose count"
            " reaches zero is forgotten, so Đoán dấu may fix it again. A word you keep typing is"
            " learned again, so it lasts longer than a slip left alone. Words in the table, and"
            " runs of only such words, never fade."
        ),
        _(
            "It keeps runs of one, two and three words with how often each came, and where a"
            " run of typing started and ended. Put together, they can show short sentences you"
            " typed."
        ),
        _(
            "It learns when a run of typing ends: you leave the field, click, press Enter, or"
            " type 200 syllables. Text typed and then deleted with Backspace may still have"
            " been learned."
        ),
        _(
            "Words are kept in lower case with marks placed the new way, so View can look"
            " different from what you typed."
        ),
        _(
            "Never in password or private fields, nor in a terminal when Ngó Sen can tell it"
            " hides what you type, which it judges from signs and can miss. Nothing in Off"
            " mode or with learning off; turning learning off stops it at once."
        ),
        _(
            "Kept in {} as plain text only you can read, saved every 5 minutes when there is"
            " something new and when you log out. Nothing is sent anywhere. The fcitx5 edition"
            " of Ngó Sen uses the same file."
        ).format(shown_path(file)),
        _(
            "Backspace right after a chat abbreviation gives back what you typed that once; it"
            " still expands the next time. To keep one as typed, turn its switch off on the Quick"
            " typing page. Those kept as typed are in {}, and Forget all leaves them."
        ).format(shown_path(os.path.join(os.path.dirname(file), KEPT_SHORTHAND))),
        _("The typing log is separate: it is written only when you choose Save typing log."),
    ]


def phrases(text):
    """(count, words) for each phrase in a saved file, most seen first."""
    found = []
    # The first line names the format.
    for line in text.splitlines()[1:]:
        fields = line.split("\t")
        if (
            len(fields) < 3
            or fields[0] not in ("1", "2", "3")
            or not fields[1].isascii()
            or not fields[1].isdigit()
        ):
            continue
        words = fields[2:]
        # A start or end alone counts runs, not anything typed.
        if all(word in (START, END) for word in words):
            continue
        found.append((int(fields[1]), words))
    found.sort(key=lambda phrase: (-phrase[0], phrase[1]))
    return found


def shown(found):
    names = {START: _("(start)"), END: _("(end)")}
    return "\n".join(
        f"{count:>6}  {' '.join(names.get(word, word) for word in words)}" for count, words in found
    )


def remove_files(file):
    """Removes what was learned and the files kept beside it, as the engine does with Đoán dấu
    closed. The chat abbreviations the user keeps as typed stay."""
    folder, name = os.path.split(file)
    folder = folder or "."
    recent = file + ".recent"
    corrections = file + ".corrections"
    put_back = file + ".kept"
    counts = file + ".put-back"
    forgotten = file + ".forgotten"
    for each in (
        file,
        os.path.join(folder, f".{name}.tmp"),
        recent,
        recent + ".tmp",
        corrections,
        corrections + ".tmp",
        put_back,
        put_back + ".tmp",
        counts,
        counts + ".tmp",
        forgotten,
        forgotten + ".tmp",
    ):
        try:
            os.remove(each)
        except FileNotFoundError:
            pass
    broken = f"{name}.broken"
    try:
        names = os.listdir(folder)
    except FileNotFoundError:
        return
    for each in names:
        rest = each[len(broken) :] if each.startswith(broken) else None
        if rest == "" or (rest and rest[0] == "." and rest[1:].isdigit()):
            try:
                os.remove(os.path.join(folder, each))
            except FileNotFoundError:
                pass
    # The removal lasts through a crash only once the folder is on disk.
    descriptor = os.open(folder, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _unknown(answer):
    return answer is not None and answer[0] == "unknown"


class Learned:
    """What Đoán dấu learned: the running engine holds what it learned since its last save."""

    def __init__(self, ask, file=None):
        self.ask = ask
        self.file = file or learned_path()

    def _save(self):
        """A line saying why the file may not hold all that was learned, or None."""
        answer = self.ask("SaveLearned")
        if answer is None:
            # Only with no engine running is the file all there is.
            if not self.ask.ran:
                return None
            return _("Ngó Sen did not answer, so this may not show all it learned. Try again.")
        if _unknown(answer):
            return too_old_line()
        if answer[0] == "failed":
            return _("Could not save what was learned: {}").format(answer[1])
        return None

    def _read(self):
        try:
            with open(self.file, encoding="utf-8", errors="replace") as f:
                return f.read()
        except FileNotFoundError:
            return ""

    def status(self):
        """A Status for the page: the line beside the buttons, and whether the table is missing."""
        answer = self.ask("DiacriticsStatus")
        missing = answer is not None and answer[0] == "missing"
        if answer is not None and answer[0] == "loaded" and answer[1]:
            line = _("Could not read what was learned: {}. Forget all starts it over.")
            return Status(line.format(answer[1]), True, missing)
        failed = self._save()
        if failed:
            return Status(failed, True, missing)
        try:
            count = len(phrases(self._read()))
        except OSError as e:
            return Status(
                _("Could not read what was learned: {}").format(e.strerror), True, missing
            )
        if not count:
            return Status(_("Nothing learned yet."), False, missing)
        return Status(_("Phrases learned: {}.").format(count), False, missing)

    def view(self):
        """(text to show, None), or (None, a line saying why it cannot be shown)."""
        failed = self._save()
        if failed:
            return None, failed
        try:
            found = phrases(self._read())
        except OSError as e:
            return None, _("Could not read what was learned: {}").format(e.strerror)
        return (shown(found) if found else _("Nothing learned yet.")), None

    def forget(self):
        """(whether it was forgotten, a line saying so or why not)."""
        if self.ask.fcitx5_runs():
            return False, fcitx5_line()
        answer = self.ask("ForgetLearned")
        if answer is None and not self.ask.ran:
            # Nothing runs that holds what was learned, so the files are all of it.
            try:
                remove_files(self.file)
            except OSError as e:
                return False, _("Could not forget: {}").format(e.strerror)
            return True, _("Forgot everything Đoán dấu learned.")
        if answer is None:
            return False, _("Ngó Sen did not answer, so it may not have forgotten. Try again.")
        if _unknown(answer):
            return False, too_old_line()
        if answer[0] == "true":
            return True, _("Forgot everything Đoán dấu learned.")
        return False, _("Could not forget: {}").format(answer[1])


def parse_corrections(listing):
    """The corrections in lines of the word typed, a tab and the word it becomes, by word typed."""
    found = []
    for line in str(listing).splitlines():
        fields = line.split("\t")
        if len(fields) == 2 and all(fields):
            found.append(Correction(*fields))
    found.sort()
    return found


def _read_corrections(file):
    """The corrections kept in `file`, or None when it is of another kind."""
    try:
        with open(file, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except FileNotFoundError:
        return []
    first, _sep, rest = text.partition("\n")
    return parse_corrections(rest) if first == CORRECTIONS_HEADER else None


def drop_from_file(file, typed):
    """Writes `file` again without the correction of `typed`, as the engine would."""
    kept = _read_corrections(file)
    if kept is None:
        raise OSError(0, _("the file is not one Ngó Sen wrote"))
    left = [entry for entry in kept if entry.typed != typed]
    if not left:
        try:
            os.remove(file)
        except FileNotFoundError:
            pass
        return
    # mkstemp makes the file private and its name unique to this writer.
    descriptor, unfinished = tempfile.mkstemp(dir=os.path.dirname(file), suffix=".tmp")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as f:
            f.write(CORRECTIONS_HEADER + "\n" + "".join(f"{e.typed}\t{e.meant}\n" for e in left))
        os.replace(unfinished, file)
    except BaseException:
        os.unlink(unfinished)
        raise


def corrections_line(entries):
    """What goes beside the list: how many words it changes, or that there are none."""
    if not entries:
        return _("It changes no word you typed over yet.")
    return _("Words it changes: {}.").format(len(entries))


class Corrections:
    """The words Đoán dấu changes because the user typed them over. The running engine holds
    those learned since its last save; the file holds them all when Đoán dấu is not open."""

    def __init__(self, ask, file=None):
        self.ask = ask
        self.file = file or learned_path() + ".corrections"

    def _from_file(self):
        try:
            return (_read_corrections(self.file) or []), None
        except OSError as e:
            return None, _("Could not read the words it changes: {}").format(e.strerror)

    def entries(self):
        """(the corrections, None), or (None, a line saying why they cannot be shown)."""
        answer = self.ask("LearnedCorrections")
        if answer is None:
            if not self.ask.ran:
                return self._from_file()
            return None, no_reply_line()
        if _unknown(answer):
            return None, too_old_line()
        if answer[0] != "true":
            return self._from_file()
        return parse_corrections(answer[1]), None

    def drop(self, typed):
        """(whether it no longer changes `typed`, a line saying so or why not)."""
        done = _("{} stays as typed from now on.").format(typed)
        answer = self.ask("DropCorrection", typed)
        if answer is None and self.ask.ran:
            return False, no_reply_line()
        if _unknown(answer):
            return False, too_old_line()
        status = answer[0] if answer is not None else "closed"
        if status == "dropped":
            return True, done
        if status == "failed":
            return False, _("Could not stop changing it: {}").format(answer[1])
        if self.ask.fcitx5_runs():
            return False, fcitx5_line()
        try:
            drop_from_file(self.file, typed)
        except OSError as e:
            return False, _("Could not stop changing it: {}").format(e.strerror)
        # Đoán dấu may have opened since the first answer and read the file before it changed.
        answer = self.ask("DropCorrection", typed)
        if answer is not None and answer[0] == "failed":
            return False, _("Could not stop changing it: {}").format(answer[1])
        return True, done


def parse_shorthand(listing):
    """The entries of a listing as the engine gives it, those kept as typed first."""
    found = []
    for line in str(listing).splitlines():
        fields = line.split("\t")
        if len(fields) >= 2 and fields[0]:
            found.append(Shorthand(fields[0], fields[1], len(fields) > 2 and fields[2] == "kept"))
    found.sort(key=lambda entry: (not entry.kept, entry.key))
    return found


def kept_line(entries):
    """What goes beside the list: the abbreviations kept as typed, or that there are none."""
    kept = [entry.key for entry in entries if entry.kept]
    if not kept:
        return _("None is kept as typed.")
    return _("Kept as typed: {}.").format(", ".join(kept))


class ChatShorthand:
    """The chat abbreviations, which only the running engine holds."""

    def __init__(self, ask):
        self.ask = ask

    def _why(self, answer):
        if answer is None:
            return no_reply_line() if self.ask.ran else not_running_line()
        return too_old_line()

    def entries(self):
        """(the entries, None), or (None, a line saying why they cannot be shown)."""
        answer = self.ask("ChatShorthandList")
        if answer is None or _unknown(answer):
            return None, self._why(answer)
        return parse_shorthand(answer[1]), None

    def kept(self):
        """The keys kept as typed, or None when no running engine has a list to give; raises
        TimeoutError when the engine did not answer."""
        answer = self.ask("ChatShorthandList")
        if answer is None and self.ask.ran:
            raise TimeoutError(no_reply_line())
        if answer is None or _unknown(answer):
            return None
        entries = parse_shorthand(answer[1])
        # An empty listing means the table could not be read, not that none is turned off.
        return [entry.key for entry in entries if entry.kept] if entries else None

    def keep_only(self, keys):
        """Keeps exactly these keys as typed; False when one could not be changed. A key the
        engine has no abbreviation for is passed over."""
        entries, _why_not = self.entries()
        if not entries:
            return False
        wanted = {key.lower() for key in keys}
        # Keeping first: an engine that cannot keep one must not lose the keys kept so far. One
        # listed as kept is kept again, since a save that failed leaves it in memory only.
        keep = [(entry.key, False) for entry in entries if entry.key in wanted]
        expand = [(entry.key, True) for entry in entries if entry.kept and entry.key not in wanted]
        # With none to keep, keeping one it already keeps shows that Undo can put them back.
        keep = keep or [(key, False) for key, _expands in expand[:1]]
        return all(self.set_expands(key, expands)[0] for key, expands in keep + expand)

    def set_expands(self, key, expands):
        """(whether it was saved, a line saying so or why not)."""
        answer = self.ask("ExpandShorthandAgain" if expands else "KeepShorthandAsTyped", key)
        if answer is None or _unknown(answer):
            return False, self._why(answer)
        if answer[0] != "true":
            return False, _("Could not change “{}”: {}").format(key, answer[1])
        if expands:
            return True, _("Saved “{}”: expands.").format(key)
        return True, _("Saved “{}”: kept as typed.").format(key)
