"""Rofi profile selection, previews and palette integration."""
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

from helpers import ROOT, load_script

rofi = load_script("rice-rofi")
contrast = load_script("rice-contrast")
CONF = ROOT / "rofi/.config/rofi"
THEMES = ROOT / "rice/.config/rice/themes"
TEMPLATE = ROOT / "wallust/.config/wallust/templates/rofi-colors.rasi"


class LauncherTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cache = Path(temp.name)
        self.enterContext(patch.multiple(rofi, CONF=CONF, CACHE=self.cache))

    def test_all_styles_and_themes(self):
        slugs = [slug for _, themes in rofi.STYLES.values() for slug in themes]
        self.assertCountEqual(slugs, [p.name for p in THEMES.iterdir() if p.is_dir()])
        self.assertCountEqual(rofi.STYLES, [p.stem for p in (CONF / "styles").glob("*.rasi")])
        for key, (_, themes) in rofi.STYLES.items():
            for slug in themes:
                (self.cache / "theme-name").write_text(slug)
                self.assertEqual(rofi.default(), key)

    def test_pins_survive_theme_switch_and_auto_can_be_restored(self):
        rofi.main(["--set", "gallery"])
        (self.cache / "theme-name").write_text("perilune")
        rofi.main(["--sync"])
        self.assertIn("styles/gallery.rasi", rofi.read("rofi-active.rasi"))
        rofi.main(["--set", "auto"])
        self.assertIn("styles/orbit.rasi", rofi.read("rofi-active.rasi"))
        self.assertEqual(rofi.choice(), "auto")

    def test_missing_art_and_unknown_layout(self):
        (self.cache / "rofi-style").write_text("retired")
        with patch.object(rofi, "wallpaper", return_value=None):
            rofi.main(["--sync"])
        self.assertIn("styles/vista.rasi", rofi.read("rofi-active.rasi"))
        self.assertIn("enabled: false", rofi.read("rofi-active.rasi"))

    def test_picker_cancel_never_saves_or_launches(self):
        with patch.object(rofi, "pick", return_value=None), patch.object(rofi.os, "execlp") as launch:
            self.assertEqual(rofi.main(["--pick"]), 0)
            launch.assert_not_called()
            self.assertFalse(list(self.cache.iterdir()))

    def test_preview_and_contrast_for_light_and_dark(self):
        for key, (_, themes) in rofi.STYLES.items():
            for theme in themes:
                for mode in ("light", "dark"):
                    with self.subTest(theme=theme, mode=mode):
                        palette = contrast.read_palette(THEMES / theme / f"{mode}.env")
                        text = contrast.render_text(TEMPLATE.read_text(), palette)
                        colors = dict(re.findall(r"([\w-]+):\s*(#[\da-fA-F]{6});", text))
                        ElementTree.fromstring(rofi.thumbnail(key, colors))
                        for fg, bg in (("fg", "bg"), ("muted", "well"), ("accent", "well"),
                                       ("selected-fg", "selected")):
                            self.assertGreaterEqual(contrast.contrast(colors[fg], colors[bg]), 4.5)
