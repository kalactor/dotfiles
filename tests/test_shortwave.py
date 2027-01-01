"""Exercise the receiver without connecting to personal players or audio devices."""
from datetime import datetime
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

import cairo
from helpers import ROOT, load_script

RICE = ROOT / "rice/.config/rice"
BAR = ROOT / "waybar/.config/waybar"
with patch.object(sys, "path", [str(RICE), *sys.path]):
    import widget_view as widgets
    import shortwave
    import receiver
    import osd


class ShortwaveTests(unittest.TestCase):
    def test_profile_wires_spectrum_only_for_receiver(self):
        bar = load_script("rice-bar")
        with tempfile.TemporaryDirectory() as tmp, patch.multiple(
            bar, BASE=BAR, CACHE=Path(tmp), THEME_NAME=Path(tmp)/"theme-name"
        ):
            layouts = bar.load_layouts()
            bar.THEME_NAME.write_text("shortwave")
            config = bar.build_config("default", layouts)
            self.assertIn("--spectrum", config["custom/mpris"]["exec"])
            self.assertEqual(config["hyprland/workspaces"]["format-icons"]["10"], "10")
            self.assertEqual(config["hyprland/workspaces"]["format-icons"]["3"], "03")
            bar.THEME_NAME.write_text("sumi")
            self.assertNotIn("--spectrum", bar.build_config("default", layouts)["custom/mpris"]["exec"])

    def test_stereo_bins_and_paused_waybar(self):
        frame = runpy.run_path(str(BAR/"scrolling-mpris.py"))["frame"]
        left = bytes([255]) + bytes(23)
        eq = shortwave.equalizer(left)
        self.assertEqual(eq, "▁▁▁▁▁█")
        self.assertEqual(shortwave.equalizer(left[::-1]), eq)
        self.assertIn(eq, frame("playing", "Rock & roll", bars=eq)["text"])
        self.assertNotIn(eq, frame("paused", "Rock & roll", bars=eq)["text"])

    def test_partial_frames_and_stop(self):
        frames = []
        stream = shortwave.Spectrum(frames.append)
        stream.pending = b""
        read, write = os.pipe()
        self.addCleanup(os.close, read)
        self.addCleanup(os.close, write)
        os.write(write, bytes(7))
        stream.read(read, 0)
        self.assertFalse(frames)
        sample = bytes(range(24))
        os.write(write, bytes(17)+sample)
        stream.read(read, 0)
        self.assertEqual(frames, [sample])
        stream.stop()
        self.assertEqual(frames[-1], shortwave.SILENCE)

    def test_turntable_and_needles_settle_after_pause(self):
        art = Mock(track=widgets.Track(playing=True), items={"music": ()})
        deck = receiver.Receiver(art)
        deck.bind(Mock(), Mock())
        deck.timer = 42
        deck.last = 100
        deck.levels(bytes([255])*12 + bytes(12))
        with patch.object(receiver, "monotonic", return_value=100.05):
            self.assertTrue(deck.step())
        self.assertGreater(deck.angle, 0)
        self.assertGreater(deck.needles[0], deck.needles[1])
        art.track = widgets.Track()
        deck.levels(shortwave.SILENCE)
        with patch.object(receiver, "monotonic", side_effect=[101+i/10 for i in range(25)]):
            for _ in range(25):
                if not deck.step():
                    break
        self.assertIsNone(deck.timer)

    def test_optional_sections_and_control_overlays(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp)
            (cache/"theme-name").write_text("shortwave")
            for mode in ("light", "dark"):
                source = RICE/"themes/shortwave"/f"{mode}.env"
                (cache/"colors.env").write_bytes(source.read_bytes())
                palette = dict(line.split("=",1) for line in source.read_text().splitlines()
                               if "=" in line)
                theme = osd.controls.theme(cache)
                self.assertTrue(theme.receiver)
                for items in (["clock"], ["music"], list(widgets.data.ITEMS)):
                    art = widgets.Artwork("shortwave", mode, items, palette, 7)
                    canvas = cairo.ImageSurface(cairo.FORMAT_ARGB32, art.width, art.height)
                    art.draw(cairo.Context(canvas), datetime(2027, 1, 1, 0, 0))
                    for x, y in art.buttons.values():
                        self.assertTrue(0 < x < art.width and 0 < y < art.height)
                for kind in osd.TITLES:
                    canvas = cairo.ImageSurface(cairo.FORMAT_ARGB32, osd.WIDTH, osd.HEIGHT)
                    osd.paint(cairo.Context(canvas), theme, kind, 63, .63)
