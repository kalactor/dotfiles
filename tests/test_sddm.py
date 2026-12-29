"""Verify the SDDM data contract without touching the installed greeter."""
from configparser import ConfigParser
from pathlib import Path
import shutil
import tempfile
import unittest

from helpers import ROOT, load_script


GREETER = ROOT / "system/sddm/themes/rice"
THEMES = ROOT / "rice/.config/rice/themes"
WALLUST = ROOT / "wallust/.config/wallust"


class GreeterTests(unittest.TestCase):
    def setUp(self):
        self.rc = load_script("rice-contrast")
        self.rc.HOME = ROOT / "rice"
        entries = self.rc.parse_wallust_templates(WALLUST / "wallust.toml")
        self.template, target = next((path, dest) for name, path, dest in entries if name == "sddm")
        self.assertEqual(target.name, "sddm.conf")

    def test_render_all_variants(self):
        metadata = ConfigParser()
        metadata.read(GREETER / "metadata.desktop")
        config = metadata["SddmGreeterTheme"]["ConfigFile"]
        stock = self.rc.read_palette(GREETER / config)
        themes = {path.parent.name for path in THEMES.glob("*/theme.conf")}
        self.assertEqual(themes, set(self.rc.SDDM_FOCUS))
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            manifest, target, palette = tmp / "wallust.toml", tmp / "theme.conf", tmp / "colors.env"
            manifest.write_text(f"[templates.sddm]\ntemplate='{self.template}'\ntarget='{target}'\n")
            for slug in themes:
                theme = self.rc.read_palette(THEMES / slug / "theme.conf")
                for index, mode in enumerate(("dark", "light")):
                    with self.subTest(theme=slug, mode=mode):
                        shutil.copyfile(THEMES / slug / f"{mode}.env", palette)
                        self.assertEqual(self.rc.main([
                            "--quiet", "--trusted", "--theme", slug, "--mode", mode,
                            "--config", str(manifest), "--palette-file", str(palette),
                        ]), 0)
                        values = self.rc.read_palette(target)
                        self.assertTrue(stock.keys() <= values.keys())
                        self.assertEqual(values["title"], theme["name"])
                        self.assertEqual(values["profile"], self.rc.lock_style(slug))
                        self.assertEqual(values["rounding"], theme["look_rounding"])
                        self.assertEqual(int(values["focusX"]), self.rc.SDDM_FOCUS[slug][index])
                        self.assertEqual(values["customWallpaper"], "1")
                        for fg, bg in (("buttonFg", "button"), ("surfaceFg", "surface"),
                                       ("muted", "surface"), ("danger", "bg"), ("fg", "bg")):
                            self.assertGreaterEqual(self.rc.contrast(values[fg], values[bg]), 4.5)

    def test_dynamic_layout_has_no_previous_theme_metadata(self):
        layout = self.rc.sddm_layout("", "dark")
        self.assertIn("title=Hyprland\n", layout)
        self.assertIn("focusX=50\n", layout)
        self.assertEqual(layout, self.rc.sddm_layout("../mclaren", "light"))
