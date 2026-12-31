# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
import json
import os
import shutil
import stat
import tempfile
import unittest

from ngosen_settings import learned, my_words

from .test_learned import FakeAsk

SAVED = "timsen-personal 1\n1\t5\tzorvek\n2\t2\ttôi\tđi\n"


def mode(file):
    return stat.S_IMODE(os.stat(file).st_mode)


class Folder(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)
        self.file = os.path.join(self.folder, "my-words")


class MyWordsTest(Folder):
    def words(self, ask):
        return learned.MyWords(ask, self.file)

    def test_the_file_is_the_one_the_engine_and_fcitx5_read(self):
        env = {"XDG_DATA_HOME": "/data"}
        self.assertEqual(my_words.path(env), "/data/ngosen/my-words")
        self.assertEqual(os.path.dirname(learned.learned_path(env)), "/data/ngosen")

    def test_phrases_are_tidied_and_kept_once_case_aside(self):
        text = my_words.HEADER + "\n  công ty   Ngó Sen\n\nCông ty ngó sen\ngemini\n"
        self.assertEqual(my_words.parse(text), ["công ty Ngó Sen", "gemini"])
        self.assertEqual(my_words.parse("gemini\n"), [], "a file without its header")

    def test_adding_writes_a_private_file_and_tells_the_engine(self):
        ask = FakeAsk({"ReloadMyWords": ("loaded", "")})
        self.assertEqual(self.words(ask).add(" gemini "), (True, "Added gemini."))
        self.assertTrue(self.words(ask).add("Gemini")[0])
        self.assertEqual(my_words.read(self.file), ["gemini"])
        self.assertEqual(mode(self.file), 0o600)
        self.assertEqual(ask.asked, [("ReloadMyWords", ""), ("ReloadMyWords", "")])

    def test_a_file_that_cannot_be_understood_is_left_alone(self):
        saved = (b"gemini\n", b"ngosen-my-words 2\ngemini\n", b"ngosen-my-words 1\ncaf\xe9\n")
        for data in saved:
            with open(self.file, "wb") as f:
                f.write(data)
            words = self.words(FakeAsk({"ReloadMyWords": ("loaded", "")}))
            with self.subTest(data):
                self.assertIsNone(words.phrases()[0])
                self.assertFalse(words.add("zorvek")[0])
                self.assertFalse(words.remove("gemini")[0])
                with open(self.file, "rb") as f:
                    self.assertEqual(f.read(), data)

    def test_a_byte_order_mark_from_an_editor_keeps_the_words(self):
        with open(self.file, "wb") as f:
            f.write(b"\xef\xbb\xbfngosen-my-words 1\ngemini\n")
        self.assertTrue(self.words(FakeAsk({"ReloadMyWords": ("loaded", "")})).add("zorvek")[0])
        with open(self.file, "rb") as f:
            self.assertEqual(f.read(), b"ngosen-my-words 1\ngemini\nzorvek\n")

    def test_an_empty_file_holds_no_words(self):
        open(self.file, "w").close()
        self.assertEqual(my_words.read(self.file), [])

    def test_a_phrase_must_be_short_and_not_empty(self):
        ask = FakeAsk()
        self.assertFalse(self.words(ask).add("   ")[0])
        self.assertFalse(self.words(ask).add("một hai ba bốn năm sáu bảy")[0])
        self.assertFalse(os.path.exists(self.file))

    def test_with_no_engine_running_the_file_is_read_when_it_starts(self):
        ask = FakeAsk(ran=False)
        self.assertTrue(self.words(ask).add("gemini")[0])
        self.assertTrue(self.words(ask).remove("gemini")[0])
        self.assertEqual(self.words(ask).phrases(), ([], None))

    def test_an_engine_that_cannot_reload_is_told(self):
        added, line = self.words(FakeAsk({"ReloadMyWords": ("unknown", "")})).add("gemini")
        self.assertFalse(added)
        self.assertIn("older", line)
        added, line = self.words(FakeAsk()).add("zorvek")
        self.assertEqual((added, line), (False, learned.no_reply_line()))
        failed = self.words(FakeAsk({"ReloadMyWords": ("failed", "disk full")})).add("x")
        self.assertEqual(failed, (False, "Could not use your words: disk full"))
        # Read when Đoán dấu opens.
        self.assertTrue(self.words(FakeAsk({"ReloadMyWords": ("closed", "")})).add("y")[0])


class NewWordsTest(Folder):
    def test_the_running_engine_lists_them(self):
        ask = FakeAsk({"LearnedNewWords": ("true", "gemini\t4\nbroken\nzorvek\t1\nzz\t²")})
        self.assertEqual(
            learned.NewWords(ask, self.file).entries(), ([("gemini", 4), ("zorvek", 1)], None)
        )
        self.assertEqual(ask.asked, [("LearnedNewWords", "")])

    def test_the_users_own_words_are_not_offered_to_forget(self):
        my_words.write(self.file, ["công ty Gemini"])
        ask = FakeAsk({"LearnedNewWords": ("true", "gemini\t4\nzorvek\t1")})
        self.assertEqual(learned.NewWords(ask, self.file).entries(), ([("zorvek", 1)], None))

    def test_why_they_cannot_be_listed(self):
        def why(ask):
            found, line = learned.NewWords(ask, self.file).entries()
            self.assertIsNone(found)
            return line

        self.assertIn("Turn on", why(FakeAsk({"LearnedNewWords": ("false", "")})))
        self.assertEqual(why(FakeAsk(ran=False)), learned.not_running_line())
        self.assertEqual(why(FakeAsk()), learned.no_reply_line())
        self.assertEqual(why(FakeAsk({"LearnedNewWords": ("unknown", "")})), learned.too_old_line())

    def test_forgetting_asks_the_running_engine(self):
        ask = FakeAsk({"ForgetLearnedWord": ("forgotten", "")})
        forgot, line = learned.NewWords(ask, self.file).forget("côg")
        self.assertTrue(forgot)
        self.assertIn("learned again", line)
        self.assertEqual(ask.asked, [("ForgetLearnedWord", "côg")])
        ask.answers["ForgetLearnedWord"] = ("failed", "disk full")
        self.assertEqual(
            learned.NewWords(ask, self.file).forget("côg"),
            (False, "Could not forget it: disk full"),
        )
        ask.answers["ForgetLearnedWord"] = ("closed", "")
        self.assertIn("Turn on", learned.NewWords(ask, self.file).forget("côg")[1])
        self.assertEqual(
            learned.NewWords(FakeAsk(ran=False), self.file).forget("côg"),
            (False, learned.not_running_line()),
        )


class FileTest(Folder):
    def setUp(self):
        super().setUp()
        self.learned_file = os.path.join(self.folder, "learned-diacritics")
        with open(self.learned_file, "w", encoding="utf-8") as f:
            f.write(SAVED)
        my_words.write(self.file, ["gemini"])
        self.out = os.path.join(self.folder, "out.json")

    def learned(self, ask):
        return learned.Learned(ask, self.learned_file, self.file)

    def test_a_file_of_learned_words_is_private_and_loads_back(self):
        # A file already there keeps its mode unless it is replaced.
        with open(self.out, "w") as f:
            f.write("{}")
        os.chmod(self.out, 0o644)
        ask = FakeAsk({"SaveLearned": ("unchanged", "")})
        written, line = self.learned(ask).export(self.out)
        self.assertTrue(written, line)
        self.assertEqual(ask.asked, [("SaveLearned", "")], "saved first, so the file is whole")
        self.assertEqual(mode(self.out), 0o600)
        data = learned.load(self.out)
        self.assertEqual(data["dictionary"], SAVED)
        self.assertEqual(my_words.parse(data["my_words"]), ["gemini"])

    def test_an_engine_that_cannot_save_writes_no_file(self):
        written, line = self.learned(FakeAsk()).export(self.out)
        self.assertFalse(written)
        self.assertIn("did not answer", line)
        self.assertFalse(os.path.exists(self.out))

    def test_taking_in_asks_the_engine_and_adds_own_words(self):
        self.learned(FakeAsk(ran=False)).export(self.out)
        data = learned.load(self.out)
        my_words.write(self.file, ["zorvek"])
        ask = FakeAsk({"ImportLearned": ("imported", ""), "ReloadMyWords": ("loaded", "")})
        self.assertEqual(self.learned(ask).take_in(data), (True, "Added what the file holds."))
        self.assertIn(("ImportLearned", SAVED), ask.asked)
        self.assertEqual(my_words.read(self.file), ["zorvek", "gemini"])

    def test_taking_in_says_why_it_did_not(self):
        data = {"dictionary": SAVED, "my_words": ""}
        cases = (
            (FakeAsk(ran=False), learned.not_running_line()),
            (FakeAsk({"ImportLearned": ("unknown", "")}), learned.too_old_line()),
            (
                FakeAsk({"ImportLearned": ("closed", "")}),
                "Turn on learning, then add them again.",
            ),
            (
                FakeAsk({"ImportLearned": ("failed", "bad")}),
                "Could not add the learned words: bad",
            ),
        )
        for ask, line in cases:
            self.assertEqual(self.learned(ask).take_in(data), (False, line))
        empty = self.learned(FakeAsk()).take_in({"dictionary": "", "my_words": ""})
        self.assertFalse(empty[0])

    def test_a_settings_backup_is_not_a_file_of_learned_words(self):
        with open(self.out, "w", encoding="utf-8") as f:
            json.dump({"config": {}, "meta": {"version": 1}}, f)
        with self.assertRaises(ValueError):
            learned.load(self.out)
        with self.assertRaises(ValueError):
            learned.checked({"dictionary": "not one\n"})
        with self.assertRaises(ValueError):
            learned.checked({"dictionary": SAVED, "my_words": 3})

    def test_a_dictionary_the_engine_would_refuse_is_refused(self):
        head = learned.DICTIONARY_HEADER + "\n"
        for line in (
            "2\t3\tgemini",
            "4\t1\ta\tb\tc\td",
            "1\tx\tgemini",
            "1",
            "",
            f"1\t{2**41}\ta",
            "1\t3\ta\0b",
            "1\t3",
        ):
            with self.subTest(line), self.assertRaises(ValueError):
                learned.checked({"dictionary": f"{head}1\t3\tgemini\n{line}\n"})
        for text in ("", head, SAVED, SAVED.rstrip("\n"), f"{head}2\t1\t<s>\tgemini\n"):
            with self.subTest(text):
                self.assertEqual(learned.checked({"dictionary": text})["dictionary"], text)

    def test_damaged_own_words_are_refused(self):
        for mine in ("gemini\n", my_words.text(["a\0b"]), my_words.text(["a\ud800"])):
            with self.subTest(ascii(mine)), self.assertRaises(ValueError):
                learned.checked({"dictionary": SAVED, "my_words": mine})

    def test_a_file_someone_holds_open_does_not_get_the_new_words(self):
        with open(self.out, "w") as f:
            f.write("{}")
        with open(self.out) as held:
            self.assertTrue(self.learned(FakeAsk(ran=False)).export(self.out)[0])
            self.assertEqual(held.read(), "{}")

    def test_how_it_learns_says_where_the_own_words_are(self):
        lines = learned.how_it_learns(self.learned_file)
        self.assertTrue(any(os.path.join(self.folder, "my-words") in line for line in lines))


if __name__ == "__main__":
    unittest.main()
