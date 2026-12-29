"""Keep the checked-in showcase aligned with the desktop configuration."""
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
THEMES = ROOT / "rice/.config/rice/themes"
ASSETS = ROOT / "assets"
ROLES = ("background", "foreground", "accent", "accent_alt", "selection_bg", "success")


class ShowcaseTests(unittest.TestCase):
    def test_gallery_includes_both_modes_for_each_theme(self):
        gallery = (ROOT / "docs/themes.md").read_text()
        for conf in THEMES.glob("*/theme.conf"):
            slug = conf.parent.name
            for mode in ("light", "dark"):
                with self.subTest(theme=slug, mode=mode):
                    name = f"{slug}-{mode}"
                    self.assertIn(f"`theme-set {slug}`", gallery)
                    for path in (ASSETS / "themes" / f"{name}.webp",
                                 ASSETS / "palettes" / f"{name}.svg"):
                        self.assertIn(f"](../{path.relative_to(ROOT)})", gallery)
                        self.assertGreater(path.stat().st_size, 0)

    def test_swatch_fills_and_labels_match_palette(self):
        for env in THEMES.glob("*/*.env"):
            if env.stem not in ("light", "dark"):
                continue
            with self.subTest(palette=env):
                colors = dict(line.split("=", 1) for line in env.read_text().splitlines()
                              if "=" in line and not line.startswith("#"))
                expected = [colors[role].upper() for role in ROLES]
                svg = ASSETS / "palettes" / f"{env.parent.name}-{env.stem}.svg"
                root = ET.parse(svg).getroot()
                self.assertEqual([r.get("fill") for r in root.findall("{*}rect")], expected)
                self.assertEqual([t.text for t in root.findall("{*}text")], expected)
