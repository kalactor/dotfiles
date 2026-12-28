"""Exercise menu selection and rendering without executing any power command."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

from helpers import ROOT, load_script

CONFIG = ROOT / "wlogout/.config/wlogout"
THEMES = ROOT / "rice/.config/rice/themes"

with patch.object(sys, "path", [str(CONFIG), *sys.path]):
    logout = load_script("rice-logout")


def palette(path):
    return dict(line.split("=", 1) for line in path.read_text().splitlines() if "=#" in line)


def luminance(color):
    rgb = [int(color[i:i+2], 16) / 255 for i in (1, 3, 5)]
    linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb]
    return sum(v * weight for v, weight in zip(linear, (.2126, .7152, .0722)))


class PowerMenus(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in ("layouts.json", "style.css", "layout"):
            (self.root / name).write_bytes((CONFIG / name).read_bytes())
        self.colors = palette(THEMES / "perilune/light.env")
        (self.root / "colors.css").write_text("".join(
            f"@define-color {k} {v};\n" for k, v in self.colors.items()))
        self.enterContext(patch.multiple(logout, CONF=self.root, CACHE=self.root, STATE=self.root / "saved"))
        self.layouts, self.actions = logout.catalog()

    def test_theme_coverage_and_contrast(self):
        assigned = [theme for spec in self.layouts.values() for theme in spec["themes"]]
        self.assertCountEqual(assigned, [p.name for p in THEMES.iterdir() if p.is_dir()])
        for theme in assigned:
            for variant in ("light", "dark"):
                with self.subTest(theme=theme, variant=variant):
                    colors = palette(THEMES / theme / f"{variant}.env")
                    for fg, bg, minimum in (("surface_fg", "surface", 4.5), ("muted", "surface", 4.5),
                                            ("selection_fg", "selection_bg", 4.5),
                                            ("accent", "surface", 3), ("danger", "surface", 3)):
                        low, high = sorted(luminance(colors[k]) for k in (fg, bg))
                        self.assertGreaterEqual((high + .05) / (low + .05), minimum, fg)

    def test_retired_layout_and_pin(self):
        logout.STATE.write_text("minimal")
        self.assertEqual(logout.selection(self.layouts), "auto")
        self.assertEqual(logout.theme_default(self.layouts), "cards")
        logout.main(["--set", "ledger"])
        for theme, layout in (("perilune", "orbit"), ("redbull", "pitlane"), ("sumi", "bloom")):
            (self.root / "theme-name").write_text(theme)
            self.assertEqual(logout.theme_default(self.layouts), layout)
            self.assertEqual(logout.selection(self.layouts), "ledger")
        logout.main(["--set", "auto"])
        self.assertEqual(logout.selection(self.layouts), "auto")

    def test_preview_and_cancel_do_not_save(self):
        with patch.object(logout.subprocess, "run"), patch.object(logout, "focused_display"), \
                patch.object(logout, "can_hibernate", return_value=False), \
                patch.object(logout, "choose", return_value=None), patch.object(logout, "launch") as launch:
            logout.main(["--pick"])
            launch.assert_not_called()
            logout.main(["--preview", "grid"])
            self.assertEqual(launch.call_args.args[0], "grid")
            self.assertTrue(launch.call_args.args[-1])
            self.assertFalse(logout.STATE.exists())

    def test_actions_and_logind(self):
        for spec in self.layouts.values():
            for available in (True, False):
                items = logout.buttons(spec, self.actions, available)
                keys = {item["keybind"] for item in items}
                self.assertEqual(len(keys), len(items))
                self.assertTrue(set("lers").issubset(keys))
                self.assertEqual("u" in keys, not spec.get("compact"))
                self.assertEqual("h" in keys, len(items) == 6 and available)
                self.assertEqual("c" in keys, len(items) == 6 and not available)
        self.assertEqual(self.actions["logout"]["action"], "hyprshutdown")

    def test_native_preview_order_and_disabled_actions(self):
        for name, spec in self.layouts.items():
            with self.subTest(layout=name):
                items = logout.buttons(spec, self.actions, False)
                thumbnail = logout.menu_art.preview(name, spec, items, logout.palette())
                ElementTree.fromstring(thumbnail)
                stage = self.root / name
                stage.mkdir()
                logout.stage(stage, name, spec, items, self.colors, 1, True)
                rows = list(map(json.loads, (stage / "layout").read_text().splitlines()))
                cols = spec["columns"]
                order = [item["label"] for i in range(cols) for item in items[i::cols]]
                self.assertEqual([row["label"] for row in rows], order)
                for row in rows:
                    self.assertEqual(row["action"], "true")
                    for suffix in (".svg", "-active.svg"):
                        doc = ElementTree.parse(stage / (row["label"] + suffix))
                        self.assertIn(row["text"], list(doc.getroot().itertext()))

    def test_geometry_is_centered(self):
        for spec in self.layouts.values():
            count = len(logout.buttons(spec, self.actions, False))
            for width, height in ((1920, 1080), (801, 599), (900, 1440)):
                factor, args = logout.geometry(spec, count, width, height)
                opts = dict(zip(args[::2], args[1::2]))
                self.assertGreater(factor, 0)
                self.assertLessEqual(factor, 1)
                for side, opposite in (("-L", "-R"), ("-T", "-B")):
                    self.assertGreater(opts[side], 0)
                    self.assertLessEqual(abs(opts[side] - opts[opposite]), 1)
