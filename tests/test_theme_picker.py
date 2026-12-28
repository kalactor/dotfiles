"""Previewing themes must never change the desktop or the light/dark mode."""

import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from helpers import ROOT, load_script


class LauncherTests(unittest.TestCase):
    def setUp(self):
        self.launcher = load_script("rice-theme")
        self.launcher.THEMES = ROOT / "rice/.config/rice/themes"
        self.launcher.current_theme = lambda: "lamplight"
        self.preview = Mock()
        self.run = Mock()
        self.run.return_value.returncode = 0
        self.launcher.subprocess = Mock(run=self.run)
        self.enterContext(patch.dict(sys.modules, theme_picker=self.preview))
        self.enterContext(patch.object(sys, "path", sys.path.copy()))
        self.enterContext(patch.object(sys, "argv", ["rice-theme"]))

    def test_cancel_never_applies_or_opens_rofi(self):
        self.preview.pick.return_value = None
        self.assertEqual(self.launcher.main(), 0)
        self.run.assert_not_called()

    def test_apply_passes_only_the_selected_slug(self):
        index = next(i for i, row in enumerate(self.launcher.themes()) if row[1] == "night-riviera")
        self.preview.pick.return_value = index
        self.run.return_value.returncode = 1
        self.assertEqual(self.launcher.main(), 1)
        self.run.assert_called_once_with([str(self.launcher.THEME_SET), "night-riviera"], check=False)

    def test_missing_gtk_falls_back_to_rofi(self):
        self.preview.pick.side_effect = ImportError("no GTK")
        self.run.return_value.returncode = 1
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(self.launcher.main(), 0)
        self.assertEqual(self.run.call_count, 1)
        self.assertEqual(self.run.call_args.args[0][0], "rofi")

    def test_list_remains_noninteractive(self):
        sys.argv.append("--list")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(self.launcher.main(), 0)
        self.assertIn("● Lamplight", out.getvalue())
        self.preview.pick.assert_not_called()
        self.run.assert_not_called()

    def test_groups_cover_the_installed_themes_in_picker_order(self):
        groups = json.loads((self.launcher.THEMES.parent / "theme-groups.json").read_text())
        expected = [(slug, group) for group, slugs in groups.items() for slug in slugs]
        self.assertEqual(len(expected), 19)
        self.assertEqual(len(groups), 6)
        self.assertEqual([(slug, group) for _, slug, _, group in self.launcher.themes()], expected)

    def test_unlisted_themes_remain_discoverable(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.launcher.THEMES = Path(tmp) / "themes"
            folder = self.launcher.THEMES / "local"
            folder.mkdir(parents=True)
            (folder / "theme.conf").write_text("name=Personal\n")
            self.assertEqual(self.launcher.themes(), [("Personal", "local", "", "Other")])

    def test_shipped_profiles_have_distinct_geometry_and_motion(self):
        geometry = set()
        motion = set()
        rows = self.launcher.themes()
        for _, slug, _, _ in rows:
            conf = self.launcher.read_conf(self.launcher.THEMES / slug / "theme.conf")
            layout = tuple(int(conf["look_" + key]) for key in (
                "gaps_in", "gaps_out", "single_window_gaps_out", "border_size",
                "rounding", "shadow_range", "blur_size",
            ))
            self.assertGreaterEqual(min(layout), 0, slug)
            geometry.add(layout)
            duration = float(conf["look_anim_scale"])
            popin, slide = int(conf["look_popin"]), int(conf["look_slide"])
            self.assertTrue(duration > 0 and 0 < popin <= 100 and 0 <= slide <= 100, slug)
            motion.add((duration, popin, slide))
        self.assertEqual(len(geometry), len(rows))
        self.assertEqual(len(motion), len(rows))


class PreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = ROOT / "rice/.config/rice/theme_picker.py"
        spec = importlib.util.spec_from_file_location("theme_picker", path)
        cls.picker = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(cls.picker)
        except (ImportError, ValueError) as error:
            raise unittest.SkipTest(f"Optional GTK libraries unavailable: {error}")

    def test_name_matches_take_priority_over_descriptions(self):
        rows = [("Abyssal", "abyssal", "blue water", "Nature"),
                ("Blueprint", "blueprint", "ink", "Technical")]
        self.assertEqual(self.picker.matching(rows, "BLUE"), [1])
        self.assertEqual(self.picker.matching(rows, "water blue"), [0])
        self.assertEqual(self.picker.matching(rows, "technical"), [1])
        self.assertEqual(self.picker.matching(rows, "unknown"), [])

    def test_preview_finds_bundled_art_without_installing_it(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            theme = self.picker.ROOT / "themes/lamplight"
            conf = load_script("rice-theme").read_conf(theme / "theme.conf")
            conf["wallpaper_root"] = str(root)
            for mode in self.picker.MODES:
                name = Path(conf[f"default_{mode}"]).name
                conf[f"default_{mode}"] = str(root / mode / name)
                path = self.picker.wallpaper(theme, conf, mode)
                self.assertEqual(path, theme / "wallpapers" / mode / name)
                self.assertIsNotNone(self.picker.thumbnail(path, 160))
            self.assertFalse(list(root.iterdir()))

    def test_missing_image_has_a_safe_fallback(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            conf = {"wallpaper_root": str(root)}
            self.assertIsNone(self.picker.wallpaper(root, conf, "dark"))
            self.assertIsNone(self.picker.thumbnail(None, 160))
