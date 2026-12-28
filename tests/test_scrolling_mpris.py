from __future__ import annotations

import importlib.util
import unittest

from helpers import ROOT

MODULE = ROOT / "waybar" / ".config" / "waybar" / "scrolling-mpris.py"


def load_module():
    spec = importlib.util.spec_from_file_location("scrolling_mpris", MODULE)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {MODULE}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ScrollingMprisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mpris = load_module()

    def test_empty_state_keeps_a_dimmed_play_glyph(self):
        output = self.mpris.empty_output()
        self.assertEqual(output["class"], "empty")
        self.assertIn(self.mpris.EMPTY_GLYPH, output["text"])
        self.assertEqual(output["tooltip"], "Nothing playing")

    def test_markup_is_escaped_after_slicing_and_when_paused(self):
        for status in ("playing", "paused"):
            label = self.mpris.frame(status, "A & B <demo>")
            for key in ("text", "tooltip"):
                self.assertIn("A &amp; B &lt;demo&gt;", label[key])

    def test_new_title_starts_at_first_character(self):
        old = self.mpris.frame("playing", "123" + "a" * 25, 3)
        new = self.mpris.frame("playing", "456" + "b" * 25)
        self.assertNotIn("123", old["text"])
        self.assertIn("456", new["text"])
        self.assertNotIn("aaa", new["text"])
        self.assertEqual(self.mpris.frame("stopped", ""), self.mpris.empty_output())
