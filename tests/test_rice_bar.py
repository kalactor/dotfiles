from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import ROOT, load_script


LAYOUTS = {
    "default": "board",
    "order": ["board", "island", "minimal"],
    "layouts": {"board": {}, "island": {}, "minimal": {}},
}


class RiceBarTests(unittest.TestCase):
    """Night Riviera layouts must disappear when another theme is active."""

    @classmethod
    def setUpClass(cls):
        cls.bar = load_script("rice-bar")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cache = Path(self.tmp.name)
        patcher = mock.patch.multiple(
            self.bar,
            CACHE=self.cache,
            THEME_NAME=self.cache / "theme-name",
            STATE=self.cache / "bar-layout",
            LOG_DIR=self.cache / "waybar",
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def set_theme(self, name: str) -> None:
        (self.cache / "theme-name").write_text(name + "\n", encoding="utf-8")

    def test_layouts_are_enabled_only_for_night_riviera(self):
        self.set_theme("night-riviera")
        self.assertTrue(self.bar.layouts_enabled())
        for theme in ("mercedes", "gruvbox", ""):
            self.set_theme(theme)
            self.assertFalse(self.bar.layouts_enabled())

    def test_restore_for_another_theme_returns_the_default_bar(self):
        self.set_theme("mercedes")
        with mock.patch.object(self.bar, "load_layouts", return_value=LAYOUTS), \
                mock.patch.object(self.bar, "launch_default", return_value=0) as default, \
                mock.patch.object(self.bar, "launch", return_value=0) as themed:
            self.assertEqual(self.bar.main(["restore"]), 0)
        default.assert_called_once_with()
        themed.assert_not_called()

    def test_restore_for_night_riviera_uses_the_saved_layout(self):
        self.set_theme("night-riviera")
        (self.cache / "bar-layout").write_text("island\n", encoding="utf-8")
        with mock.patch.object(self.bar, "load_layouts", return_value=LAYOUTS), \
                mock.patch.object(self.bar, "launch_default", return_value=0) as default, \
                mock.patch.object(self.bar, "launch", return_value=0) as themed:
            self.assertEqual(self.bar.main(["restore"]), 0)
        themed.assert_called_once_with("island", LAYOUTS, notify_user=False)
        default.assert_not_called()

    def test_layout_module_overrides_merge_without_leaking_the_key(self):
        layouts = {
            "layouts": {
                "board": {
                    "modules-right": ["network"],
                    "module-overrides": {"network": {"format": "NET {essid}"}},
                }
            }
        }
        base = {"modules-right": [], "network": {"format": "old", "tooltip": True}}
        with mock.patch.object(self.bar, "load_jsonc", return_value=base):
            config = self.bar.build_config("board", layouts)
        self.assertNotIn("module-overrides", config)
        self.assertEqual(config["network"]["format"], "NET {essid}")
        self.assertTrue(config["network"]["tooltip"])

    def test_repository_ships_the_board_island_and_minimal_layouts(self):
        layouts = json.loads(
            (ROOT / "waybar" / ".config" / "waybar" / "layouts.json").read_text(encoding="utf-8")
        )
        self.assertEqual(layouts["order"], ["board", "island", "minimal"])
        self.assertEqual(set(layouts["layouts"]), {"board", "island", "minimal"})
        self.assertTrue((ROOT / "waybar" / ".config" / "waybar" / "style-island.css").is_file())
        self.assertNotIn("timetable", layouts["layouts"])

    def test_set_and_next_do_nothing_for_another_theme(self):
        self.set_theme("mercedes")
        with mock.patch.object(self.bar, "load_layouts", return_value=LAYOUTS), \
                mock.patch.object(self.bar, "launch", return_value=0) as themed, \
                mock.patch.object(self.bar, "notify") as notify, \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(self.bar.main(["set", "minimal"]), 0)
            self.assertEqual(self.bar.main(["next"]), 0)
        themed.assert_not_called()
        self.assertEqual(notify.call_count, 2)
