# SPDX-FileCopyrightText: 2026 Ngó Sen contributors
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""Dotfile managers link ~/.config/ngosen files into their own folder; a save must reach that folder."""

import os
import stat
import tempfile
import unittest

from ngosen_settings import backup
from ngosen_settings.store import read_text, write_text

SHARED_MODE = 0o644


def text_writer(path, data):
    write_text(path, data.decode())


class WritesThroughLinks:
    write = None

    def setUp(self):
        root = tempfile.mkdtemp()
        self.config = os.path.join(root, "config")
        self.dotfiles = os.path.join(root, "dotfiles")
        os.makedirs(self.config)
        os.makedirs(self.dotfiles)
        self.shared = os.path.join(self.dotfiles, "ngosen.conf")
        with open(self.shared, "w") as f:
            f.write("old\n")
        os.chmod(self.shared, SHARED_MODE)
        self.link = os.path.join(self.config, "ngosen.conf")
        os.symlink("../dotfiles/ngosen.conf", self.link)

    def test_a_file_of_ours_is_private(self):
        path = os.path.join(self.config, "plain.conf")
        type(self).write(path, b"a\n")
        self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)

    def test_a_linked_file_stays_a_link_and_keeps_its_mode(self):
        type(self).write(self.link, b"new\n")
        self.assertTrue(os.path.islink(self.link))
        self.assertEqual(read_text(self.shared), "new\n")
        self.assertEqual(stat.S_IMODE(os.stat(self.shared).st_mode), SHARED_MODE)

    def test_a_link_to_a_link_reaches_the_file(self):
        again = os.path.join(self.config, "again.conf")
        os.symlink("ngosen.conf", again)
        type(self).write(again, b"twice\n")
        self.assertTrue(os.path.islink(again) and os.path.islink(self.link))
        self.assertEqual(read_text(self.shared), "twice\n")

    def test_a_link_to_a_missing_file_creates_it(self):
        macros = os.path.join(self.config, "macros.conf")
        target = os.path.join(self.dotfiles, "macros.conf")
        os.symlink(target, macros)
        type(self).write(macros, b"m\n")
        self.assertTrue(os.path.islink(macros))
        self.assertEqual(read_text(target), "m\n")


class StoreWriteTest(WritesThroughLinks, unittest.TestCase):
    write = staticmethod(text_writer)


class BackupPutTest(WritesThroughLinks, unittest.TestCase):
    write = staticmethod(backup.put)

    def test_removing_a_linked_file_keeps_the_one_it_points_to(self):
        # The dotfiles folder is the user's own; only the link in our folder goes.
        backup.put(self.link, None)
        self.assertFalse(os.path.lexists(self.link))
        self.assertEqual(read_text(self.shared), "old\n")
