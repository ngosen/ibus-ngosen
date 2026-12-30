# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import tempfile
import threading
import time
import unittest

from ngosen_settings import learned


class FakeAsk:
    """Answers as the engine would, and records what was asked."""

    def __init__(self, answers=None, ran=True, fcitx5=False):
        self.answers = answers or {}
        self.ran = ran
        self.fcitx5 = fcitx5
        self.asked = []

    def fcitx5_runs(self):
        return self.fcitx5

    def __call__(self, command, argument=""):
        self.asked.append((command, argument))
        answer = self.answers.get(command)
        return answer(argument) if callable(answer) else answer


LEARNED = "timsen 1\n1\t4\tviệt\n2\t2\ttôi\tđi\n1\t9\t<s>\n2\t3\t<s>\ttôi\n"


class AskerTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()

    def answer_once(self, text):
        """Plays the engine: takes the first request and answers beside it."""

        def engine():
            deadline = time.monotonic() + 2
            while time.monotonic() < deadline:
                for name in os.listdir(self.folder):
                    if name.startswith(learned.REQUEST_PREFIX):
                        path = os.path.join(self.folder, name)
                        with open(path, encoding="utf-8") as f:
                            self.request = f.read()
                        os.remove(path)
                        reply = learned.REPLY_PREFIX + name[len(learned.REQUEST_PREFIX) :]
                        with open(os.path.join(self.folder, reply), "w", encoding="utf-8") as f:
                            f.write(text)
                        return
                time.sleep(0.01)

        thread = threading.Thread(target=engine)
        thread.start()
        return thread

    def test_asks_and_reads_the_answer(self):
        thread = self.answer_once("dropped\n")
        ask = learned.Asker(self.folder, running=lambda: True)
        self.assertEqual(ask("DropCorrection", "cvais"), ("dropped", ""))
        thread.join()
        self.assertEqual(self.request, "DropCorrection\ncvais")
        # Neither the request nor the answer is left behind.
        self.assertEqual(os.listdir(self.folder), [])

    def test_no_engine_running_is_not_waited_for(self):
        ask = learned.Asker(self.folder, running=lambda: False, wait=5)
        started = time.monotonic()
        self.assertIsNone(ask("SaveLearned"))
        self.assertLess(time.monotonic() - started, 1)
        self.assertFalse(ask.ran)
        self.assertEqual(os.listdir(self.folder), [])

    def test_an_engine_that_does_not_answer_leaves_no_request(self):
        ask = learned.Asker(self.folder, running=lambda: True, wait=0.1)
        self.assertIsNone(ask("SaveLearned"))
        self.assertTrue(ask.ran)
        self.assertEqual(os.listdir(self.folder), [])

    def test_after_no_answer_the_next_asks_do_not_wait(self):
        # An engine from before the update runs until the user logs in again and never answers;
        # the page asks it several times in a row and must not freeze for each.
        ask = learned.Asker(self.folder, running=lambda: True, wait=0.5)
        self.assertIsNone(ask("DiacriticsStatus"))
        started = time.monotonic()
        self.assertIsNone(ask("SaveLearned"))
        self.assertIsNone(ask("LearnedCorrections"))
        self.assertLess(time.monotonic() - started, 0.2)
        self.assertTrue(ask.ran)
        self.assertEqual(os.listdir(self.folder), [])

    def test_an_answer_that_cannot_be_read_is_no_answer(self):
        def engine():
            deadline = time.monotonic() + 2
            while time.monotonic() < deadline:
                for name in os.listdir(self.folder):
                    if name.startswith(learned.REQUEST_PREFIX):
                        reply = learned.REPLY_PREFIX + name[len(learned.REQUEST_PREFIX) :]
                        os.mkdir(os.path.join(self.folder, reply))
                        return
                time.sleep(0.01)

        thread = threading.Thread(target=engine)
        thread.start()
        ask = learned.Asker(self.folder, running=lambda: True, wait=0.5)
        self.assertIsNone(ask("ChatShorthandList"))
        thread.join()

    def test_engine_running_finds_only_the_engine(self):
        proc = tempfile.mkdtemp()
        for pid, name in (("12", "bash"), ("34", "ibus-engine-ngo"), ("self", "x")):
            os.makedirs(os.path.join(proc, pid))
            with open(os.path.join(proc, pid, "comm"), "w", encoding="utf-8") as f:
                f.write(name + "\n")
        self.assertTrue(learned.engine_running(proc))
        self.assertFalse(learned.fcitx5_running(proc))
        os.makedirs(os.path.join(proc, "56"))
        with open(os.path.join(proc, "56", "comm"), "w", encoding="utf-8") as f:
            f.write("fcitx5\n")
        self.assertTrue(learned.fcitx5_running(proc))
        with open(os.path.join(proc, "56", "comm"), "w", encoding="utf-8") as f:
            f.write(".fcitx5-wrapped\n")
        self.assertTrue(learned.fcitx5_running(proc), "as NixOS wraps it")
        os.remove(os.path.join(proc, "34", "comm"))
        self.assertFalse(learned.engine_running(proc))


class LearnedTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.file = os.path.join(self.folder, "learned-diacritics")

    def write(self, name, text):
        with open(os.path.join(self.folder, name), "w", encoding="utf-8") as f:
            f.write(text)

    def test_phrases_skip_a_damaged_count(self):
        # "²" passes str.isdigit but int() refuses it.
        found = learned.phrases("timsen 1\n1\t²\tviệt\n1\t4\ttôi\n")
        self.assertEqual(found, [(4, ["tôi"])])

    def test_phrases_leave_out_the_run_marks_alone(self):
        found = learned.phrases(LEARNED)
        self.assertEqual(found, [(4, ["việt"]), (3, ["<s>", "tôi"]), (2, ["tôi", "đi"])])

    def test_status_counts_after_the_engine_saved(self):
        self.write("learned-diacritics", LEARNED)
        ask = FakeAsk({"DiacriticsStatus": ("loaded", ""), "SaveLearned": ("saved", "")})
        status = learned.Learned(ask, self.file).status()
        self.assertEqual(status.line, "Phrases learned: 3.")
        self.assertFalse(status.table_missing)
        self.assertIn(("SaveLearned", ""), ask.asked)

    def test_status_says_the_table_is_missing(self):
        ask = FakeAsk({"DiacriticsStatus": ("missing", ""), "SaveLearned": ("unchanged", "")})
        status = learned.Learned(ask, self.file).status()
        self.assertTrue(status.table_missing)
        self.assertEqual(status.line, "Nothing learned yet.")

    def test_status_with_no_engine_reads_the_file(self):
        self.write("learned-diacritics", LEARNED)
        status = learned.Learned(FakeAsk(ran=False), self.file).status()
        self.assertEqual(status.line, "Phrases learned: 3.")

    def test_an_engine_that_does_not_answer_is_said(self):
        status = learned.Learned(FakeAsk(), self.file).status()
        self.assertTrue(status.error)
        self.assertIn("did not answer", status.line)

    def test_an_older_engine_is_said(self):
        ask = FakeAsk({"DiacriticsStatus": ("unknown", ""), "SaveLearned": ("unknown", "")})
        self.assertIn("older than this window", learned.Learned(ask, self.file).status().line)

    def test_view_shows_counts_and_run_marks(self):
        self.write("learned-diacritics", LEARNED)
        text, failed = learned.Learned(FakeAsk({"SaveLearned": ("saved", "")}), self.file).view()
        self.assertIsNone(failed)
        self.assertEqual(text.splitlines()[0], "     4  việt")
        self.assertIn("(start) tôi", text)

    def test_forget_with_no_engine_removes_the_files(self):
        for name in (
            "learned-diacritics",
            "learned-diacritics.corrections",
            "learned-diacritics.recent",
            "learned-diacritics.kept",
            "learned-diacritics.put-back",
            "learned-diacritics.forgotten",
            "learned-diacritics.broken.2",
        ):
            self.write(name, "x")
        self.write("other", "x")
        # The abbreviations kept as typed are the user's pick, not learned.
        self.write("kept-chat-shorthand", "x")
        forgot, line = learned.Learned(FakeAsk(ran=False), self.file).forget()
        self.assertTrue(forgot, line)
        self.assertEqual(sorted(os.listdir(self.folder)), ["kept-chat-shorthand", "other"])

    def test_forget_with_the_engine_leaves_it_to_the_engine(self):
        self.write("learned-diacritics", LEARNED)
        ask = FakeAsk({"ForgetLearned": ("true", "")})
        self.assertEqual(
            learned.Learned(ask, self.file).forget(), (True, "Forgot everything Đoán dấu learned.")
        )
        # The engine removes the files; a running engine would save its copy over them anyway.
        self.assertTrue(os.path.exists(self.file))

    def test_forget_while_fcitx5_runs_keeps_the_files(self):
        # The fcitx5 edition holds the same learning and would save it back.
        self.write("learned-diacritics", LEARNED)
        for ran in (False, True):
            ask = FakeAsk({"ForgetLearned": ("true", "")}, ran=ran, fcitx5=True)
            forgot, line = learned.Learned(ask, self.file).forget()
            self.assertFalse(forgot)
            self.assertIn("fcitx5", line)
            self.assertEqual(ask.asked, [])
        self.assertTrue(os.path.exists(self.file))

    def test_forget_failing_says_why(self):
        ask = FakeAsk({"ForgetLearned": ("false", "disk full")})
        self.assertEqual(
            learned.Learned(ask, self.file).forget(), (False, "Could not forget: disk full")
        )


class CorrectionsTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.file = os.path.join(self.folder, "learned-diacritics.corrections")
        with open(self.file, "w", encoding="utf-8") as f:
            f.write(learned.CORRECTIONS_HEADER + "\ncvais\tcái\nkhogn\tkhông\n")

    def test_entries_from_the_engine(self):
        ask = FakeAsk({"LearnedCorrections": ("true", "toi\ttôi\n")})
        entries, why = learned.Corrections(ask, self.file).entries()
        self.assertEqual(entries, [learned.Correction("toi", "tôi")])
        self.assertIsNone(why)

    def test_entries_from_the_file_while_guessing_is_closed(self):
        ask = FakeAsk({"LearnedCorrections": ("false", "")})
        entries, _why = learned.Corrections(ask, self.file).entries()
        self.assertEqual([e.typed for e in entries], ["cvais", "khogn"])

    def test_drop_while_closed_writes_the_file(self):
        ask = FakeAsk({"DropCorrection": ("closed", "")})
        done, line = learned.Corrections(ask, self.file).drop("cvais")
        self.assertTrue(done, line)
        with open(self.file, encoding="utf-8") as f:
            self.assertEqual(f.read(), learned.CORRECTIONS_HEADER + "\nkhogn\tkhông\n")
        self.assertEqual(len(ask.asked), 2)

    def test_drop_while_fcitx5_runs_keeps_the_file(self):
        ask = FakeAsk({"DropCorrection": ("closed", "")}, fcitx5=True)
        done, line = learned.Corrections(ask, self.file).drop("cvais")
        self.assertFalse(done)
        self.assertIn("fcitx5", line)
        with open(self.file, encoding="utf-8") as f:
            self.assertIn("cvais", f.read())

    def test_drop_by_the_engine_leaves_the_file(self):
        ask = FakeAsk({"DropCorrection": ("dropped", "")})
        done, _line = learned.Corrections(ask, self.file).drop("cvais")
        self.assertTrue(done)
        with open(self.file, encoding="utf-8") as f:
            self.assertIn("cvais", f.read())

    def test_the_last_drop_removes_the_file(self):
        corrections = learned.Corrections(FakeAsk(ran=False), self.file)
        corrections.drop("cvais")
        corrections.drop("khogn")
        self.assertFalse(os.path.exists(self.file))

    def test_a_file_of_another_kind_is_left_alone(self):
        with open(self.file, "w", encoding="utf-8") as f:
            f.write("something else\ncvais\tcái\n")
        done, line = learned.Corrections(FakeAsk(ran=False), self.file).drop("cvais")
        self.assertFalse(done)
        self.assertIn("not one Ngó Sen wrote", line)


class ChatShorthandTest(unittest.TestCase):
    def test_kept_entries_come_first(self):
        listing = "ko\tkhông\ndc\tđược\tkept\nbt\tbình thường\n"
        ask = FakeAsk({"ChatShorthandList": ("true", listing)})
        entries, why = learned.ChatShorthand(ask).entries()
        self.assertIsNone(why)
        self.assertEqual([e.key for e in entries], ["dc", "bt", "ko"])
        self.assertEqual(learned.kept_line(entries), "Kept as typed: dc.")

    def test_no_engine_says_to_type_first(self):
        entries, why = learned.ChatShorthand(FakeAsk(ran=False)).entries()
        self.assertIsNone(entries)
        self.assertIn("not running", why)

    def test_expand_again(self):
        ask = FakeAsk({"ExpandShorthandAgain": ("true", "")})
        self.assertEqual(
            learned.ChatShorthand(ask).set_expands("dc", True), (True, "Saved “dc”: expands.")
        )
        self.assertEqual(ask.asked, [("ExpandShorthandAgain", "dc")])

    def test_keep_as_typed(self):
        ask = FakeAsk({"KeepShorthandAsTyped": ("true", "")})
        self.assertEqual(
            learned.ChatShorthand(ask).set_expands("ko", False),
            (True, "Saved “ko”: kept as typed."),
        )
        self.assertEqual(ask.asked, [("KeepShorthandAsTyped", "ko")])

    def test_a_refused_change_says_why(self):
        ask = FakeAsk({"KeepShorthandAsTyped": ("false", "cannot write the file")})
        done, line = learned.ChatShorthand(ask).set_expands("ko", False)
        self.assertFalse(done)
        self.assertEqual(line, "Could not change “ko”: cannot write the file")

    def test_an_older_engine_asks_for_a_restart(self):
        done, line = learned.ChatShorthand(
            FakeAsk({"KeepShorthandAsTyped": ("unknown", "")})
        ).set_expands("ko", False)
        self.assertFalse(done)
        self.assertEqual(line, learned.too_old_line())


if __name__ == "__main__":
    unittest.main()
