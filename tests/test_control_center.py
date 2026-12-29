"""Local settings, including the files consumed by Hyprland and Kitty."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from helpers import ROOT, SCRIPTS

CONF = ROOT / "rice/.config/rice"
with patch.object(sys, "path", [str(CONF), *sys.path]):
    import control_data as data


class CenterTests(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.cache = self.home/".cache/rice"
        self.cache.mkdir(parents=True)
        self.kitty = self.home/".config/kitty"
        self.kitty.mkdir(parents=True)
        shutil.copyfile(ROOT/"kitty/.config/kitty/kitty.conf", self.kitty/"kitty.conf")
        self.enterContext(patch.multiple(data, ROOT=CONF, HOME=self.home, CACHE=self.cache,
                                         LOOKS=self.home/".local/state/rice/looks", KITTY=self.kitty))
        self.command = self.enterContext(patch.object(data.quick, "run"))
        (self.cache/"theme-name").write_text("lamplight")

    def test_all_theme_profiles_and_palette_roles(self):
        (self.home/".config/rice").symlink_to(CONF)
        result = subprocess.check_output([SCRIPTS/"rice-theme", "--json"],
                                         env={**os.environ, "HOME": str(self.home)}, text=True)
        slugs = [r[1] for r in json.loads(result)]
        self.assertCountEqual(slugs, [p.parent.name for p in (CONF/"themes").glob("*/theme.conf")])
        for slug in slugs:
            with self.subTest(slug=slug):
                defaults, values = data.look_values(slug)
                self.assertEqual(defaults, values)
                self.assertEqual(set(data.FIELDS), set(defaults))
                for key, (_, low, high, _) in data.FIELDS.items():
                    self.assertTrue(low <= defaults[key] <= high, key)
        roles = set(re.findall(r"@(\w+)", (CONF/"control_center.css").read_text()))
        css = ROOT/"wallust/.config/wallust/templates/waybar-colors.css"
        self.assertFalse(roles - set(re.findall(r"@define-color (\w+)", css.read_text())))

    def test_profile_only_writes_changes_and_rolls_back_on_error(self):
        _, values = data.look_values("lamplight")
        values["rounding"] = 23
        data.save_look("lamplight", values)
        self.command.assert_called_once_with("hyprctl", "reload", timeout=10)
        self.assertEqual(data.look_path("lamplight").read_text(), "rounding=23\n")
        self.command.side_effect = RuntimeError("reload failed")
        with self.assertRaises(RuntimeError):
            data.save_look("lamplight", {"rounding": 1})
        self.assertEqual(data.look_values("lamplight")[1], values)
        self.command.side_effect = None
        data.save_look("lamplight", {})
        self.assertFalse(data.look_path("lamplight").exists())

    def test_rejects_stale_or_invalid_window_settings(self):
        with self.assertRaises(RuntimeError):
            data.save_look("dune", {"rounding": 17})
        with self.assertRaises(ValueError):
            data.look_path("../other")
        for value in (1000, -2, 4.5, float("nan")):
            with self.assertRaises(ValueError):
                data.save_look("lamplight", {"rounding": value})
        self.command.assert_not_called()

    @unittest.skipUnless(shutil.which("lua"), "Lua unavailable")
    def test_hyprland_reads_incoming_theme_before_cached_marker_changes(self):
        (self.cache/"look.env").write_text("profile=perilune\nrounding=18\n")
        data.LOOKS.mkdir(parents=True)
        data.look_path("perilune").write_text("rounding=22\n")
        data.look_path("lamplight").write_text("rounding=3\n")
        script = """
        package.loaded.vars = {}
        hl = setmetatable({}, {__index=function() return function() end end})
        dofile("hypr/.config/hypr/look.lua")
        assert(package.loaded.vars.rounding == 22)
        """
        subprocess.run(["lua", "-e", script], env={**os.environ, "HOME": str(self.home)},
                       cwd=ROOT, check=True)

    def test_wallpaper_collision_preserves_the_original(self):
        source = self.home/"mountain dawn.jpg"
        source.write_bytes(b"photo")
        folder = self.home/"light"
        first = data.import_image(source, folder)
        source.write_bytes(b"another")
        second = data.import_image(source, folder)
        self.assertEqual(first.read_bytes(), b"photo")
        self.assertEqual(second.read_bytes(), b"another")
        self.assertEqual(data.import_image(first, folder), first)
        self.assertCountEqual(data.wallpapers(folder), [first, second])

    def test_profile_choices_match_the_installed_menus(self):
        for name in ("rofi", "wlogout", "waybar"):
            (self.home/".config"/name).symlink_to(ROOT/name/".config"/name)
        bar, launcher, power = data.menus()
        self.assertEqual(bar[1], "bar-style")
        self.assertIn("paddock", launcher[3])
        self.assertIn("cards", power[3])
        (self.cache/"theme-name").write_text("perilune")
        self.assertEqual(data.menus()[0][1], "bar-style-perilune")

    def test_kitty_override_is_optional_and_bounded(self):
        original, values = data.terminal_values()
        self.assertEqual(set(original), set(data.TERMINAL))
        values.update(font_size="16", cursor_shape="block")
        data.save_terminal(values)
        self.assertEqual(data.terminal_values(), (original, values))
        with self.assertRaises(ValueError):
            data.save_terminal({"font_size": "14\ninvalid"})
        self.assertEqual(data.terminal_values()[1], values)
        data.save_terminal({})
        self.assertFalse((self.kitty/"rice-local.conf").exists())
        self.assertEqual(data.terminal_values()[1], original)
