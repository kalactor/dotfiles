#!/usr/bin/env python3
"""Tests for rice-theme-audit: wallpaper-aware contrast checks for static themes."""
from __future__ import annotations

import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path

from helpers import ROOT, load_script

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None

THEMES = ROOT / "rice" / ".config" / "rice" / "themes"
OPACITY = "0.663"


def run(audit, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        status = audit.main(list(args))
    return status, out.getvalue()


@unittest.skipIf(Image is None, "Pillow is required")
class ThemeAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = load_script("rice-theme-audit")
        cls.rc = cls.audit.rc

    def make_tree(self, root: Path, light_color: str, size=(3840, 2160)):
        themes, walls = root / "themes", root / "walls"
        shutil.copytree(THEMES / "sumi", themes / "sumi")
        for mode, color in (("light", light_color), ("dark", "#101010")):
            folder = walls / "sumi" / mode
            folder.mkdir(parents=True)
            Image.new("RGB", size, color).save(folder / "01-test.jpg")
        return themes, walls

    def test_dark_wallpaper_in_light_mode_fails_then_fix_passes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            themes, walls = self.make_tree(root, "#202020")
            args = ["--themes-root", str(themes), "--walls-root", str(walls), "--opacity", OPACITY]
            status, text = run(self.audit, *args)
            self.assertEqual(status, 1, text)
            self.assertIn("FAIL", text)

            original = self.rc.read_palette(themes / "sumi" / "light.env")
            status, text = run(self.audit, *args, "--fix")
            self.assertEqual(status, 0, text)
            fixed = self.rc.read_palette(themes / "sumi" / "light.env")
            # Hand-picked roles survive; only failing colours move.
            self.assertEqual(fixed["selection_bg"], original["selection_bg"])
            self.assertEqual(fixed["accent_fg"], original["accent_fg"])
            self.assertEqual(fixed["background"], original["background"])
            self.assertNotEqual(fixed["effective_background"], original["effective_background"])

            status, text = run(self.audit, *args)
            self.assertEqual(status, 0, text)

    def test_light_wallpaper_in_light_mode_passes_untouched(self):
        with tempfile.TemporaryDirectory() as directory:
            themes, walls = self.make_tree(Path(directory), "#f4efe5")
            before = (themes / "sumi" / "light.env").read_text(encoding="utf-8")
            status, text = run(
                self.audit, "--themes-root", str(themes), "--walls-root", str(walls),
                "--opacity", OPACITY, "--theme", "sumi",
            )
            self.assertEqual(status, 0, text)
            self.assertEqual((themes / "sumi" / "light.env").read_text(encoding="utf-8"), before)

    def test_small_or_off_ratio_images_warn_and_strict_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            themes, walls = self.make_tree(Path(directory), "#f4efe5", size=(1600, 1200))
            args = ["--themes-root", str(themes), "--walls-root", str(walls), "--opacity", OPACITY]
            status, text = run(self.audit, *args)
            self.assertEqual(status, 0, text)
            self.assertIn("below 2560x1440", text)
            self.assertIn("not 16:9", text)
            status, _ = run(self.audit, *args, "--strict")
            self.assertEqual(status, 1)

    def test_worst_case_is_darkest_for_light_and_lightest_for_dark(self):
        light = {"background": "#f4efe5"}
        dark = {"background": "#0f1420"}
        blended = [(Path("a"), "#d0d0d0"), (Path("b"), "#808080"), (Path("c"), "#404040")]
        self.assertEqual(self.audit.worst_case(light, blended), "#404040")
        self.assertEqual(self.audit.worst_case(dark, blended), "#d0d0d0")

    def test_unknown_theme_is_an_error(self):
        status, text = run(self.audit, "--theme", "no-such-theme")
        self.assertEqual(status, 2, text)

    def test_audit_uses_lower_window_opacity_for_each_theme(self):
        for directory in THEMES.glob("*/theme.conf"):
            values = dict(line.split("=", 1) for line in directory.read_text().splitlines() if "=" in line)
            active = float(values["look_active_opacity"])
            inactive = float(values["look_inactive_opacity"])
            self.assertTrue(0 < inactive <= active <= 1)
            self.assertAlmostEqual(self.audit.theme_opacity(directory), self.rc.kitty_opacity() * inactive)

    def test_shipped_wallpapers_pass_when_present(self):
        walls = Path.home() / "Pictures" / "walls"
        if not walls.is_dir():
            self.skipTest("wallpapers are not part of the repository")
        status, text = run(self.audit, "--quiet", "--opacity", OPACITY, "--themes-root", str(THEMES))
        self.assertEqual(status, 0, text)


if __name__ == "__main__":
    unittest.main()
