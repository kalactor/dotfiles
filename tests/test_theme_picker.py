"""Previewing themes must never change the desktop or the light/dark mode."""

import contextlib
import importlib.util
import io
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
        rows = [("Abyssal", "abyssal", "blue water"), ("Blue Note", "blue-note", "jazz")]
        self.assertEqual(self.picker.matching(rows, "BLUE"), [1])
        self.assertEqual(self.picker.matching(rows, "water blue"), [0])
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
