# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for reading the typing log for the app test of the check page."""

import os
import tempfile
import unittest

from ngosen_settings import typing_log
from ngosen_settings.typing_log import RIGHT, UNKNOWN, WRONG

HEADER = "# Ngó Sen for IBus 1.4.2 typing log.\n# desktop=KDE session=wayland\n"
KATE = "0.0\tfield\tfrontend=wayland program=kate surrounding=1 preedit=1 mode=Sen\n"
EDGE = "9.0\tfield\tfrontend=xim program=edge surrounding=0 preedit=0 mode=Sen\n"


def log(*lines):
    return HEADER + "".join(lines)


class ParseTest(unittest.TestCase):
    def test_sample_in_the_app_text_is_right(self):
        test = typing_log.parse(
            "x",
            log(
                KATE,
                "1.0\tkey\tdown 0x0074 t\n",
                "2.0\tdelete\toffset=-1 size=1\n",
                '3.0\tcommit\t"ế"\n',
                '4.0\tapp\t"Tiếng Việt có dấu|" cursor=17 anchor=17 length=17\n',
            ),
        )
        self.assertEqual(
            (test.program, test.frontend, test.surrounding, test.preedit),
            ("kate", "wayland", True, True),
        )
        self.assertEqual(test.deletions, {"delete": 1})
        self.assertEqual(test.verdict, RIGHT)
        self.assertIn("result: right", test.summary())

    def test_other_text_in_the_app_is_wrong(self):
        test = typing_log.parse(
            "x",
            log(
                KATE,
                "1.0\tforward\tBackSpace down\n",
                "1.1\tforward\tBackSpace up\n",
                "2.0\tpress\tcount=2 failed\n",
                '4.0\tapp\t"Tieếng Viêt có dâu|" cursor=18 anchor=18 length=18\n',
            ),
        )
        self.assertEqual(test.verdict, WRONG)
        self.assertEqual(test.deletions, {"forward": 1, "press": 1})
        self.assertEqual(test.failed_presses, 1)

    def test_field_cleared_after_sending_is_still_right(self):
        test = typing_log.parse(
            "x",
            log(
                KATE,
                '4.0\tapp\t"Tiếng Việt có dấu|" cursor=17 anchor=17 length=17\n',
                '5.0\tapp\t"|" cursor=0 anchor=0 length=0\n',
            ),
        )
        self.assertEqual(test.verdict, RIGHT)

    def test_only_an_empty_field_asks_the_user(self):
        test = typing_log.parse("x", log(KATE, '5.0\tapp\t"|" cursor=0 anchor=0 length=0\n'))
        self.assertEqual(test.verdict, UNKNOWN)

    def test_only_the_last_app_typed_into_counts(self):
        test = typing_log.parse(
            "x",
            log(
                KATE,
                '1.0\tapp\t"Tiếng Việt có dấu|" cursor=17 anchor=17 length=17\n',
                EDGE,
                '10.0\tcommit\t"có"\n',
            ),
        )
        self.assertEqual((test.program, test.surrounding), ("edge", False))
        self.assertEqual(test.app_text, "")
        self.assertEqual(test.verdict, UNKNOWN)

    def test_log_without_typing(self):
        test = typing_log.parse("x", HEADER)
        self.assertEqual((test.program, test.verdict), ("", UNKNOWN))

    def test_last_word_still_underlined_is_right(self):
        test = typing_log.parse(
            "x",
            log(
                KATE,
                '3.0\tpreedit\t"dấu"\n',
                '4.0\tapp\t"Tiếng Việt có |" cursor=14 anchor=14 length=14\n',
            ),
        )
        self.assertEqual(test.verdict, RIGHT)

    def test_what_the_app_made_of_the_underlined_word_counts(self):
        typed = (
            KATE,
            '2.0\tapp\t"Tiếng Việt có |" cursor=14 anchor=14 length=14\n',
            '3.0\tpreedit\t"dấu"\n',
            '4.0\tcommit\t"dấu"\n',
        )
        for reports, verdict in (
            (['5.0\tapp\t"Tiếng Việt códấu|" cursor=16 anchor=16 length=16\n'], WRONG),
            (['5.0\tapp\t"Tiếng Việt có |" cursor=14 anchor=14 length=14\n'], WRONG),
            (['5.0\tapp\t"Tiếng Việt có dấu|" cursor=17 anchor=17 length=17\n'], RIGHT),
            ([], UNKNOWN),
        ):
            with self.subTest(reports):
                self.assertEqual(typing_log.parse("x", log(*typed, *reports)).verdict, verdict)

    def test_text_of_another_field_stays_out_of_a_right_result(self):
        test = typing_log.parse(
            "x",
            log(
                KATE,
                '4.0\tapp\t"Tiếng Việt có dấu|" cursor=17 anchor=17 length=17\n',
                '5.0\tapp\t"private note|" cursor=12 anchor=12 length=12\n',
            ),
        )
        self.assertEqual(test.verdict, RIGHT)
        self.assertNotIn("private", test.summary())


class LatestLogTest(unittest.TestCase):
    def test_skips_logs_of_the_fcitx5_edition(self):
        with tempfile.TemporaryDirectory() as state:
            env = {"XDG_STATE_HOME": state}
            directory = typing_log.log_dir(env)
            os.makedirs(directory)
            other = os.path.join(directory, "typing-20261012-100000.log")
            with open(other, "w") as f:
                f.write("# Ngó Sen 1.23.0 typing log.\n" + KATE)
            self.assertIsNone(typing_log.read_latest(env))
            ours = os.path.join(directory, "typing-20261011-100000.log")
            with open(ours, "w") as f:
                f.write(log(KATE))
            os.utime(ours, (1000, 1000))
            self.assertEqual(typing_log.read_latest(env).path, ours)

    def test_picks_the_newest_typing_log(self):
        with tempfile.TemporaryDirectory() as state:
            directory = typing_log.log_dir({"XDG_STATE_HOME": state})
            os.makedirs(directory)
            for i, name in enumerate(
                ["typing-20261010-100000.log", "typing-20261011-100000.log", "notes.log"]
            ):
                path = os.path.join(directory, name)
                with open(path, "w") as f:
                    f.write(log(KATE))
                os.utime(path, (1000 + i, 1000 + i))
            self.assertEqual(
                os.path.basename(typing_log.latest_log(directory)), "typing-20261011-100000.log"
            )
            self.assertEqual(typing_log.latest_log(os.path.join(state, "missing")), "")
