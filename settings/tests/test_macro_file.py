# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import tempfile
import unittest

from ngosen_settings import macro_file

UNIKEY = ";DO NOT DELETE THIS LINE*** version=1 ***\nbt:biết\nhn:Hà Nội\nsđt:số điện thoại\n"
EVKEY = "\x04<<Đây là dòng làm dấu Unicode, không được sửa hoặc xoá dòng này>>\x04\r\n"


class ReadTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def file(self, data, name="ukmacro.txt"):
        path = os.path.join(self.folder.name, name)
        with open(path, "wb") as f:
            f.write(data)
        return path

    def test_reads_a_unikey_file(self):
        found = macro_file.read(self.file(UNIKEY.encode()))
        self.assertEqual(
            found.macros,
            [
                ("bt", "biết"),
                ("hn", "Hà Nội"),
                ("sđt", "số điện thoại"),
            ],
        )
        self.assertEqual(found.skipped, [])

    def test_reads_the_windows_encodings(self):
        # Unikey on Windows writes a byte order mark and CRLF line ends.
        windows = UNIKEY.replace("\n", "\r\n")
        for data in (
            b"\xef\xbb\xbf" + windows.encode(),
            windows.encode("utf-16"),
            b"\xfe\xff" + windows.encode("utf-16-be"),
        ):
            found = macro_file.read(self.file(data))
            self.assertEqual([key for key, _text in found.macros], ["bt", "hn", "sđt"])
            self.assertEqual(found.macros[1][1], "Hà Nội")

    def test_reads_an_evkey_file(self):
        text = EVKEY + ">=||≥\r\nweb||https://a.b/c||d\r\nusa||United States"
        found = macro_file.read(self.file(b"\xef\xbb\xbf" + text.encode(), "evkmacro.txt"))
        self.assertEqual(
            found.macros,
            [(">=", "≥"), ("web", "https://a.b/c||d"), ("usa", "United States")],
        )
        self.assertEqual(found.skipped, [])

    def test_an_evkey_text_keeps_its_line_breaks(self):
        found = macro_file.parse(EVKEY + "sig||one\ufffetwo\r\nko||\ufffe\r\n")
        self.assertEqual(found.macros, [("sig", "one\ntwo")])
        self.assertEqual(found.skipped, [3])

    def test_two_bars_split_nothing_in_a_unikey_file(self):
        self.assertEqual(macro_file.parse("or:a||b\n").macros, [("or", "a||b")])

    def test_the_unikey_linux_header_has_no_semicolon(self):
        found = macro_file.read(
            self.file(b"DO NOT DELETE THIS LINE*** version=1 ***\nko:kh\xc3\xb4ng")
        )
        self.assertEqual(found.macros, [("ko", "không")])
        self.assertEqual(found.skipped, [])

    def test_text_after_the_first_colon_is_kept(self):
        found = macro_file.read(self.file("gio:giờ: $TIME\n".encode()))
        self.assertEqual(found.macros, [("gio", "giờ: $TIME")])

    def test_reads_keys_with_symbols(self):
        found = macro_file.read(self.file(">=:≥\n+-:±\nv n:x\n".encode()))
        self.assertEqual(found.macros, [(">=", "≥"), ("+-", "±")])
        self.assertEqual(found.skipped, [3])

    def test_reports_the_lines_it_cannot_use(self):
        text = "# ibus-bamboo comment\nbt:biết\nno colon here\nđ.t:điện thoại\nx:\n\nkq:kết quả\n"
        found = macro_file.read(self.file(text.encode()))
        self.assertEqual([key for key, _text in found.macros], ["bt", "kq"])
        self.assertEqual(found.skipped, [3, 4, 5])

    def test_only_the_first_line_is_a_header(self):
        found = macro_file.parse("bt:biết\nnote:DO NOT DELETE THIS LINE\n")
        self.assertEqual(found.macros[-1], ("note", "DO NOT DELETE THIS LINE"))

    def test_a_line_ends_only_at_a_line_break(self):
        found = macro_file.parse("sig:one\u2028two\nko:không\n")
        self.assertEqual(found.macros[0], ("sig", "one\u2028two"))

    def test_a_line_with_control_characters_is_skipped(self):
        # One line of the settings file holds each macro.
        found = macro_file.parse("bad:hello\x00world\nok:valid\n")
        self.assertEqual(found.macros, [("ok", "valid")])
        self.assertEqual(found.skipped, [1])

    def test_the_last_line_of_a_key_wins(self):
        found = macro_file.read(self.file(b"vn:Vi\xe1\xbb\x87t\nVN:Vi\xe1\xbb\x87t Nam\n"))
        self.assertEqual(found.macros, [("vn", "Việt Nam")])

    def test_an_old_charset_is_refused(self):
        # TCVN3 bytes are not UTF-8; guessing between TCVN3 and VNI would add wrong text.
        with self.assertRaisesRegex(ValueError, "not Unicode"):
            macro_file.read(self.file(b"bt:bi\xd5t\n"))

    def test_a_file_with_no_macros_is_refused(self):
        with self.assertRaisesRegex(ValueError, "No macros found in “notes.txt”"):
            macro_file.read(self.file(b"shopping list\nmilk\n", "notes.txt"))


class MergeTest(unittest.TestCase):
    def test_adds_new_keys_and_keeps_the_users_text(self):
        own = [("bt", "bít"), ("hn", "Hà Nội")]
        found = [
            ("BT", "biết"),
            ("hn", "Hà Nội"),
            ("kq", "kết quả"),
        ]
        merged = macro_file.merge(own, found)
        self.assertEqual(merged.macros, own + [("kq", "kết quả")])
        self.assertEqual(merged.added, 1)
        self.assertEqual(merged.differing, [("BT", "biết")])
        self.assertEqual(
            macro_file.take_from_file(merged.macros, merged.differing)[0],
            ("bt", "biết"),
        )

    def test_the_message_names_a_few_and_counts_the_rest(self):
        merged = macro_file.Merged([], 120, [(k, "") for k in "abcdefg"])
        self.assertEqual(
            macro_file.added_text("ukmacro.txt", merged), "Added 120 macros from “ukmacro.txt”."
        )
        text = macro_file.details_text(merged, [14, 37])
        self.assertIn("a, b, c, d, e and 2 more", text)
        self.assertIn("14, 37", text)


class WriteTest(unittest.TestCase):
    def test_unikey_reads_back_what_is_written(self):
        macros = [("hn", "Hà Nội"), ("gio", "giờ: $TIME")]
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "go-tat.txt")
            macro_file.write(path, macros)
            with open(path, encoding="utf-8") as f:
                self.assertEqual(f.readline(), macro_file.HEADER + "\n")
            self.assertEqual(macro_file.read(path), macro_file.Read(macros, [], {}))

    def test_a_text_of_several_lines_comes_back_whole(self):
        macros = [("stk", "Chào anh,\n\n\tSTK: 0123\nCảm ơn ạ"), ("ko", "không")]
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "go-tat.txt")
            macro_file.write(path, [("stk", macros[0][1].replace("\n", "\r\n")), macros[1]])
            self.assertEqual(macro_file.read(path), macro_file.Read(macros, [], {}))


class ScopeTest(unittest.TestCase):
    MACROS = [("who", "World Health Organization"), ("hn", "Hà Nội"), (">=", "≥"), ("ko", "không")]
    SCOPES = {"who": "English", "hn": "Vietnamese", ">=": "English"}

    def written(self, macros, scopes):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "go-tat.txt")
            macro_file.write(path, macros, scopes)
            with open(path, encoding="utf-8") as f:
                return f.read(), macro_file.read(path)

    def test_scopes_come_back_from_a_file_ngosen_wrote(self):
        text, found = self.written(self.MACROS, self.SCOPES)
        self.assertEqual(found, macro_file.Read(self.MACROS, [], self.SCOPES))
        # Unikey takes a line as a macro only when it holds a colon.
        scope_lines = [line for line in text.split("\n") if line.startswith(";ngosen")]
        self.assertEqual(scope_lines, [";ngosen vietnamese hn", ";ngosen english who >="])

    def test_a_file_without_scopes_has_no_scope_line(self):
        text, _found = self.written(self.MACROS, {})
        self.assertNotIn(";ngosen", text)

    def test_an_unknown_scope_word_or_key_limits_nothing(self):
        found = macro_file.parse(";ngosen sometimes who\n;ngosen english gone\nwho:x\n")
        self.assertEqual(found, macro_file.Read([("who", "x")], [], {}))

    def test_a_file_scopes_only_the_macros_it_adds(self):
        found = macro_file.parse(";ngosen english who hn\nwho:WHO\nhn:Hanoi\n")
        self.assertEqual(macro_file.added_scopes([("HN", "Hà Nội")], found), {"who": "English"})

    def test_a_scope_line_finds_its_key_in_any_case(self):
        found = macro_file.parse(";ngosen english who\nWHO:x\n")
        self.assertEqual(found.scopes, {"WHO": "English"})


if __name__ == "__main__":
    unittest.main()
