"""OSD input bursts, output targeting and theme data without touching hardware."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from helpers import ROOT

with patch.object(sys, "path", [str(ROOT / "rice/.config/rice"), *sys.path]):
    import osd_controls as osd


class OSDTests(unittest.TestCase):
    def test_audio_bursts_respect_mute_and_direction(self):
        queue = []
        for action in ("volume-up", "volume-up", "volume-down", "mic-mute", "volume-mute"):
            osd.enqueue(queue, action)
        self.assertEqual(queue, [("volume", "++"), ("volume", "-"),
                                 ("mic", "mute"), ("volume", "mute")])

    def test_brightness_direction_changes_at_limits(self):
        queue = []
        for action in ("brightness-up", "brightness-up", "brightness-down"):
            osd.enqueue(queue, action)
        self.assertEqual(queue, [("brightness", "++-")])
        self.assertEqual(osd.predict(100, "++-"), 95)
        self.assertEqual(osd.predict(1, "--+"), 6)
        self.assertIsNone(osd.predict(None, "++"))

    @patch.object(osd, "audio_state")
    @patch.object(osd, "run")
    def test_volume_is_limited_and_read_back(self, run, read):
        self.assertEqual(osd.change("volume", "+++"), read.return_value)
        run.assert_called_once_with("wpctl", "set-volume", "-l", "1.0", "@DEFAULT_AUDIO_SINK@", "15%+")
        read.assert_called_once_with("volume")
        osd.change("mic", "mute")
        run.assert_called_with("wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", "toggle")
        read.assert_called_with("mic")

    @patch.object(osd, "audio_state")
    @patch.object(osd, "run", return_value="80")
    def test_preview_commands_do_not_write(self, run, read):
        osd.change("volume", "")
        osd.change("mic", "")
        run.assert_not_called()
        self.assertEqual(read.call_count, 2)
        self.assertEqual(osd.change("brightness", "").value, 80)
        run.assert_called_once_with(osd.BIN / "rice-brightness", "get", timeout=10)

    def test_theme_geometry_and_palette_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp)
            default = osd.theme(cache)
            (cache / "look.env").write_text("rounding=0\nanim_scale=0.72\n")
            (cache / "colors.env").write_text("accent=#ff0000\nsurface=invalid\n")
            theme = osd.theme(cache)
            self.assertEqual(theme.radius, 0)
            self.assertEqual(theme.speed, .72)
            self.assertEqual(theme.colors["accent"], (1, 0, 0))
            self.assertEqual(theme.colors["surface"], default.colors["surface"])
