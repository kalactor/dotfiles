from __future__ import annotations

import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from helpers import load_script

PNG = b"\x89PNG\r\n\x1a\n" + b"pixels"


class OpenClipboardPathTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clip = load_script("rice-open-clipboard")

    def test_clean_path_strips_quotes_and_decodes_file_uris(self):
        self.assertEqual(self.clip.clean_path('"/tmp/a b.pdf"'), "/tmp/a b.pdf")
        self.assertEqual(
            self.clip.clean_path("file:///tmp/with%20space.pdf"),
            "/tmp/with space.pdf",
        )
        self.assertEqual(
            self.clip.clean_path("file:/tmp/plain.pdf"),
            "/tmp/plain.pdf",
        )

    def test_clean_path_expands_tilde_and_variables(self):
        self.assertEqual(
            self.clip.clean_path("~/notes.md"),
            str(Path.home() / "notes.md"),
        )
        self.assertEqual(
            self.clip.clean_path("$HOME/notes.md"),
            str(Path.home() / "notes.md"),
        )

    def test_clean_path_uses_the_first_real_line(self):
        text = "# comment\nfile:///tmp/one.pdf\nfile:///tmp/two.pdf\n"
        self.assertEqual(self.clip.clean_path(text), "/tmp/one.pdf")

    def test_clean_path_rejects_empty_input(self):
        self.assertIsNone(self.clip.clean_path(""))
        self.assertIsNone(self.clip.clean_path("   \n# only a comment\n"))

    def test_resolve_path_requires_an_existing_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            existing = Path(tmp) / "file.pdf"
            existing.write_text("x", encoding="utf-8")
            self.assertEqual(self.clip.resolve_path(str(existing)), existing)
            self.assertIsNone(self.clip.resolve_path(str(Path(tmp) / "missing")))

    def test_looks_like_path_prefills_only_pathish_text(self):
        self.assertTrue(self.clip.looks_like_path("/tmp/a.pdf"))
        self.assertTrue(self.clip.looks_like_path("~/a.pdf"))
        self.assertTrue(self.clip.looks_like_path("report.pdf"))
        self.assertFalse(self.clip.looks_like_path("hello there"))


class OpenClipboardSniffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clip = load_script("rice-open-clipboard")

    def test_png_jpeg_and_pdf_are_recognised(self):
        self.assertEqual(self.clip.sniff(PNG)[0], ".png")
        self.assertEqual(self.clip.sniff(b"\xff\xd8\xff\xe0jpeg")[0], ".jpg")
        self.assertEqual(self.clip.sniff(b"%PDF-1.7\n")[0], ".pdf")

    def test_webp_is_recognised(self):
        data = b"RIFF" + b"\x00" * 4 + b"WEBP" + b"payload"
        self.assertEqual(self.clip.sniff(data)[0], ".webp")

    def test_plain_text_is_not_media(self):
        self.assertIsNone(self.clip.sniff(b"/tmp/photo.png\n"))

    def test_text_of_rejects_binary_and_invalid_utf8(self):
        self.assertEqual(self.clip.text_of(b"/tmp/a.pdf\n"), "/tmp/a.pdf\n")
        self.assertIsNone(self.clip.text_of(b"\x00\x01binary"))
        self.assertIsNone(self.clip.text_of(b"\xff\xfe\xfd"))


class OpenClipboardMainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clip = load_script("rice-open-clipboard")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.opened: list[Path] = []
        self.prompts: list[str] = []
        self.notes: list[str] = []

        patcher = mock.patch.object(self.clip.shutil, "which", return_value="/usr/bin/x")
        patcher.start()
        self.addCleanup(patcher.stop)

        self.patch("CACHE", self.root / "cache")
        self.patch("notify", lambda body, urgency="normal": self.notes.append(body))
        self.patch("open_path", lambda path: self.opened.append(Path(path)) or True)

    def patch(self, name, value):
        old = getattr(self.clip, name)
        setattr(self.clip, name, value)
        self.addCleanup(setattr, self.clip, name, old)

    def entry(self, data: bytes):
        self.patch("read_entry", lambda: "1")
        self.patch("decode_entry", lambda ident: data)

    def test_image_entry_opens_a_staged_png(self):
        self.entry(PNG)
        self.patch("prompt_path", lambda initial="": self.fail("should not prompt"))
        self.assertEqual(self.clip.main(), 0)
        self.assertEqual(len(self.opened), 1)
        staged = self.opened[0]
        self.assertEqual(staged.suffix, ".png")
        self.assertEqual(staged.read_bytes(), PNG)
        self.assertEqual(self.notes, [])

    def test_existing_text_path_opens_directly(self):
        target = self.root / "book.pdf"
        target.write_text("x", encoding="utf-8")
        self.entry(str(target).encode())
        self.patch("prompt_path", lambda initial="": self.fail("should not prompt"))
        self.assertEqual(self.clip.main(), 0)
        self.assertEqual(self.opened, [target])

    def test_non_path_text_prompts_and_opens_the_answer(self):
        target = self.root / "answer.png"
        target.write_text("x", encoding="utf-8")

        def prompt(initial=""):
            self.prompts.append(initial)
            return str(target)

        self.entry(b"this is not a path")
        self.patch("prompt_path", prompt)
        self.assertEqual(self.clip.main(), 0)
        self.assertEqual(self.prompts, [""])
        self.assertEqual(self.opened, [target])

    def test_missing_prompt_answer_notifies(self):
        self.entry(b"not a path")
        self.patch("prompt_path", lambda initial="": str(self.root / "nope.pdf"))
        self.assertEqual(self.clip.main(), 1)
        self.assertEqual(self.opened, [])
        self.assertTrue(any("File not found" in note for note in self.notes))

    def test_empty_history_just_notifies(self):
        self.patch("read_entry", lambda: None)
        self.assertEqual(self.clip.main(), 0)
        self.assertEqual(self.opened, [])
        self.assertTrue(any("empty" in note.lower() for note in self.notes))

    def test_cancelled_prompt_does_nothing(self):
        self.entry(b"not a path")
        self.patch("prompt_path", lambda initial="": None)
        self.assertEqual(self.clip.main(), 0)
        self.assertEqual(self.opened, [])

    def test_old_cache_files_are_pruned(self):
        cache = self.root / "cache"
        cache.mkdir()
        old = cache / "old.png"
        old.write_bytes(b"x")
        stamp = time.time() - self.clip.MAX_AGE - 60
        os.utime(old, (stamp, stamp))
        self.clip.prune(cache)
        self.assertFalse(old.exists())


if __name__ == "__main__":
    unittest.main()
