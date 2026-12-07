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
