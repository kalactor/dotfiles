"""Check lock-screen rendering without starting a session locker."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from helpers import ROOT, load_script

THEMES = ROOT / "rice/.config/rice/themes"
HYPR = ROOT / "hypr/.config/hypr"
TEMPLATE = ROOT / "wallust/.config/wallust/templates/hyprlock-colors.conf"
rc = load_script("rice-contrast")


class LockThemes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.enterContext(patch.object(rc, "HOME", self.home))
        self.generated = self.home / "hyprlock-colors.conf"
        self.config = self.home / "wallust.toml"
        self.config.write_text(
            f'[templates]\nhyprlock.template = "{TEMPLATE}"\nhyprlock.target = "{self.generated}"\n'
        )

    def generate(self, theme, mode, *options):
        palette = self.home / "palette.env"
        palette.write_bytes((THEMES / theme / f"{mode}.env").read_bytes())
        result = rc.main(["--quiet", "--config", str(self.config), "--palette-file", str(palette),
                          "--trusted", "--mode", mode, *options])
        self.assertEqual(result, 0)
        return self.generated.read_text()

    def test_every_theme_and_mode(self):
        assigned = [theme for themes in rc.LOCK_STYLES.values() for theme in themes]
        self.assertCountEqual(assigned, [p.name for p in THEMES.iterdir() if p.is_dir()])
        for style, themes in rc.LOCK_STYLES.items():
            self.assertTrue((HYPR / "lock" / f"{style}.conf").is_file())
            for theme in themes:
                for mode in ("light", "dark"):
                    with self.subTest(theme=theme, mode=mode):
                        conf = self.generate(theme, mode, "--theme", theme)
                        self.assertIn(f"$lockStyle = {style}\n", conf)
                        self.assertIn(f"$lockMode = {mode}\n", conf)
                        self.assertNotIn("{{", conf)
                        palette = rc.read_palette(THEMES / theme / f"{mode}.env")
                        for key, role in (("ink", "surface_fg"), ("surface", "surface"),
                                          ("red", "danger"), ("caps", "warning"), ("checking", "success")):
                            self.assertIn(f"${key} = rgba({palette[role][1:].lower()}ff)", conf)

    def test_switch_uses_incoming_theme_before_cache_is_updated(self):
        cache = self.home / ".cache/rice"
        cache.mkdir(parents=True)
        (cache / "theme-name").write_text("perilune\n")
        self.assertIn("$lockStyle = perilune", self.generate("perilune", "light"))
        self.assertIn("$lockStyle = racing", self.generate("gulf", "dark", "--theme", "gulf"))
        self.assertEqual(rc.lock_style("unknown"), "almanac")

    def test_phase_label_and_horizon_assets(self):
        perilune = THEMES / "perilune"
        for mode in ("light", "dark"):
            self.assertTrue((perilune / "horizon" / f"{mode}.jpg").is_file())
        result = subprocess.check_output(
            ["python3", "-B", perilune / "orbit.py", "lock"], text=True, timeout=5)
        self.assertRegex(result.strip(), r"^[A-Za-z ]+ ·  \d{1,3}% illuminated$")
