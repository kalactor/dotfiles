from __future__ import annotations

import contextlib
import io
import json
import os
import re
import subprocess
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

    def test_perilune_has_an_independent_bar_and_calendar(self):
        root = ROOT / "waybar/.config/waybar"
        with mock.patch.object(self.bar, "BASE", root):
            layouts = self.bar.load_layouts()
            self.set_theme("redbull")
            self.bar.save_style("gallery")
            self.set_theme("perilune")
            self.assertEqual(self.bar.selected_profile(layouts), "perilune")
            config = self.bar.build_config("default", layouts)
            self.assertIn("custom/luna", config["modules-center"])
            self.assertIn("orbit.py", config["custom/luna"]["on-click"])
            self.bar.save_style("ink")
            self.assertNotIn("custom/luna", self.bar.build_config("default", layouts))
            self.set_theme("redbull")
            self.assertEqual(self.bar.selected_profile(layouts), "gallery")
            self.set_theme("perilune")
            self.assertEqual(self.bar.selected_profile(layouts), "ink")
            self.bar.save_style("auto")
            self.assertEqual(self.bar.selected_profile(layouts), "perilune")
            self.assertEqual((self.cache / "bar-style").read_text().strip(), "gallery")

    def test_style_survives_theme_changes_until_auto_restores_saved_layout(self):
        root = ROOT / "waybar/.config/waybar"
        self.set_theme("gulf")
        self.bar.STATE.write_text("island\n")
        with mock.patch.object(self.bar, "BASE", root), \
                mock.patch.object(self.bar, "sync", return_value=0) as sync:
            layouts = self.bar.load_layouts()
            self.assertEqual(self.bar.main(["style", "ink"]), 0)
            for theme in ("gulf", "lamplight", "night-riviera"):
                self.set_theme(theme)
                self.assertEqual(self.bar.active_layout(layouts), "default")
                self.assertEqual(self.bar.paths("default", layouts)[1].name, "style-ink.css")
            self.assertEqual(self.bar.main(["style", "auto"]), 0)
            sync.assert_called_with("island", layouts)
            self.assertFalse((self.cache / "bar-style").exists())
            self.set_theme("gulf")
            self.assertEqual(self.bar.paths("default", layouts)[1].name, "style-racing.css")

    def test_cancel_picker_keeps_previous_style_without_reloading(self):
        self.bar.save_style("nature")
        with mock.patch.object(self.bar, "load_layouts", return_value=LAYOUTS), \
                mock.patch.object(self.bar, "pick_style", return_value=None), \
                mock.patch.object(self.bar, "sync") as sync:
            self.assertEqual(self.bar.main(["pick"]), 0)
        sync.assert_not_called()
        self.assertEqual((self.cache / "bar-style").read_text(), "nature\n")

    def test_failed_picker_selection_restores_night_riviera(self):
        layouts = dict(LAYOUTS, profiles={"ink": []})
        self.set_theme("night-riviera")
        with mock.patch.object(self.bar, "load_layouts", return_value=layouts), \
                mock.patch.object(self.bar, "pick_style", return_value="ink"), \
                mock.patch.object(self.bar, "sync", side_effect=[1, 0]) as sync, \
                mock.patch.object(self.bar, "notify"):
            self.assertEqual(self.bar.main(["pick"]), 1)
        self.assertEqual(sync.call_args_list, [mock.call("default", layouts), mock.call("board", layouts)])
        self.assertEqual(self.bar.saved_style(layouts), "auto")

    def test_removed_style_falls_back_to_theme(self):
        self.set_theme("night-riviera")
        (self.cache / "bar-style").write_text("removed\n")
        self.assertEqual(self.bar.active_layout(LAYOUTS), "board")

    def test_layouts_are_enabled_only_for_night_riviera(self):
        self.set_theme("night-riviera")
        self.assertTrue(self.bar.layouts_enabled())
        for theme in ("mclaren", "gruvbox", ""):
            self.set_theme(theme)
            self.assertFalse(self.bar.layouts_enabled())

    def test_restore_for_another_theme_returns_the_default_bar(self):
        self.set_theme("mclaren")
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
        self.set_theme("mclaren")
        with mock.patch.object(self.bar, "load_layouts", return_value=LAYOUTS), \
                mock.patch.object(self.bar, "launch", return_value=0) as themed, \
                mock.patch.object(self.bar, "notify") as notify, \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(self.bar.main(["set", "minimal"]), 0)
            self.assertEqual(self.bar.main(["next"]), 0)
        themed.assert_not_called()
        self.assertEqual(notify.call_count, 2)

    def test_standard_profiles_cover_all_other_themes_exactly_once(self):
        root = ROOT / "waybar" / ".config" / "waybar"
        layouts = json.loads((root / "layouts.json").read_text())
        expected = {p.parent.name for p in
                    (ROOT / "rice/.config/rice/themes").glob("*/theme.conf")}
        expected.remove("night-riviera")
        seen = []
        with mock.patch.object(self.bar, "BASE", root):
            for profile, themes in layouts["profiles"].items():
                for theme in themes:
                    self.set_theme(theme)
                    seen.append(theme)
                    _, style = self.bar.paths("default", layouts)
                    self.assertTrue(style.is_file())
                    self.assertEqual(style.name, f"style-{profile}.css")
            for layout in ["default", *layouts["order"]]:
                config = self.bar.build_config(layout, layouts)
                self.assertNotIn("name", config)  # Hyprland layer stays "waybar"
                self.assertEqual("DP-3", config["output"])
                self.assertEqual(config["custom/mode"]["signal"], 10)
                modules = sum((config.get("modules-" + side, [])
                               for side in ("left", "center", "right")), [])
                visible = []
                while modules:
                    key = modules.pop()
                    visible.append(key)
                    self.assertIn(key, config)
                    self.assertNotEqual(config[key].get("interval"), 0)
                    modules.extend(config[key].get("modules", []))
                self.assertNotIn("idle_inhibitor", visible)
                self.assertEqual(visible.count("custom/quick"), 1, layout)
                self.assertEqual(config["custom/quick"]["on-click"], "$HOME/.local/bin/rice-quick")
                self.assertEqual(visible.count("custom/awake"), 1, layout)
                awake = config["custom/awake"]
                self.assertEqual(awake["signal"], 11)
                self.assertEqual(awake["on-click"], awake["exec"] + " toggle")
                self.assertIn("{}", awake.get("format", "{}"))
        self.assertCountEqual(seen, expected)

    def test_stay_awake_reads_only_our_idle_lock_on_each_bar_start(self):
        helper = ROOT / "waybar/.config/waybar/awake.sh"
        fake = self.cache / "systemd-inhibit"
        fake.write_text('#!/bin/sh\necho "$LOCKS"\n')
        fake.chmod(0o755)
        lock = dict(uid=os.getuid(), who="rice-awake", what="idle", mode="block")
        others = [dict(lock, uid=os.getuid() + 1), dict(lock, who="player"),
                  dict(lock, what="sleep"), dict(lock, mode="delay")]
        for locks, expected in [(others, "deactivated"), (others + [lock], "activated"),
                                ([lock], "activated"), ([], "deactivated")]:
            env = dict(os.environ, PATH=f"{self.cache}:{os.environ['PATH']}", LOCKS=json.dumps(locks))
            output = subprocess.check_output([helper], text=True, env=env)
            self.assertEqual(json.loads(output)["class"], expected)

    def test_stay_awake_toggle_starts_and_stops_only_its_own_user_service(self):
        helper = ROOT / "waybar/.config/waybar/awake.sh"
        fake = self.cache / "systemctl"
        fake.write_text(
            '#!/bin/sh\n'
            'if [ "$2" = is-active ]; then exit "$RESULT"; fi\n'
            'echo "$*"\n'
        )
        fake.chmod(0o755)
        for result, action in [("3", "start"), ("0", "stop")]:
            env = dict(os.environ, PATH=f"{self.cache}:{os.environ['PATH']}", RESULT=result)
            output = subprocess.check_output([helper, "toggle"], text=True, env=env)
            self.assertEqual(output.strip(), f"--user {action} rice-awake.service")

    def test_theme_button_follows_selection_and_falls_back_for_custom_themes(self):
        root = ROOT / "waybar" / ".config" / "waybar"
        with mock.patch.object(self.bar, "BASE", root):
            layouts = self.bar.load_layouts()
            config = self.bar.build_config("default", layouts)
            self.assertEqual(config["modules-left"][0], "custom/theme")
            self.assertEqual(config["modules-center"], ["clock#date", "clock", "custom/weather"])
            self.assertTrue(config["fixed-center"])
            self.assertEqual(config["custom/theme"]["signal"], config["custom/mode"]["signal"])
            self.assertIn("rice-theme", config["custom/theme"]["on-click"])
            self.assertIn("wall pick", config["custom/theme"]["on-click-right"])
            icons = layouts["icons"]
            for theme in [*sum(layouts["profiles"].values(), []), "personal"]:
                self.set_theme(theme)
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    self.assertEqual(self.bar.main(["icon"]), 0)
                glyph = json.loads(output.getvalue())["text"]
                self.assertTrue(glyph)
                if theme != "personal":
                    self.assertEqual(glyph, icons[theme])

    def test_sync_only_signals_when_generated_config_and_layer_match(self):
        self.set_theme("gruvbox")
        config, style = self.cache / "bar.json", self.cache / "style.css"
        config.write_text('{"output":"DP-3"}')
        with (
            mock.patch.object(self.bar, "paths", return_value=(config, style)),
            mock.patch.object(self.bar, "live_bar", return_value=123) as live,
            mock.patch.object(self.bar, "build_config", return_value={"output": "DP-3"}),
            mock.patch.object(self.bar, "launch", return_value=0) as launch,
            mock.patch.object(self.bar.os, "kill") as signal_bar,
        ):
            self.assertEqual(self.bar.sync("default", LAYOUTS), 0)
            signal_bar.assert_called_once_with(123, self.bar.signal.SIGRTMIN + 10)
            launch.assert_not_called()
            config.write_text("{}")
            self.bar.sync("default", LAYOUTS)
            launch.assert_called_once_with("default", LAYOUTS)
            live.return_value = None
            self.bar.sync("default", LAYOUTS)
            self.assertEqual(launch.call_count, 2)

    def test_quiet_controls_and_hover_are_legible_on_every_palette(self):
        rc = load_script("rice-contrast")
        root = ROOT / "rice/.config/rice/themes"

        directory = ROOT / "waybar/.config/waybar"
        style = (directory / "base.css").read_text() + (directory / "style.css").read_text()

        def mix_amount(name, foreground, background="bar_bg"):
            match = re.search(
                rf"@define-color {name} mix\(@{background}, @{foreground}, ([0-9.]+)\);",
                style,
            )
            self.assertIsNotNone(match)
            return float(match.group(1))

        quiet_amount = mix_amount("quiet", "bar_fg")
        hover_amount = mix_amount("hover", "bar_accent")
        rail_amount = mix_amount("rail", "surface")
        subtle_amount = mix_amount("subtle", "bar_fg", "rail")
        over_amount = mix_amount("over", "bar_fg", "rail")

        def blend(bg, fg, alpha):
            return rc.rgb_to_hex(tuple(
                round(a + (b - a) * alpha)
                for a, b in zip(rc.hex_to_rgb(bg), rc.hex_to_rgb(fg))
            ))

        for path in root.glob("*/*.env"):
            p = rc.read_palette(path)
            bg, fg = p["bar_bg"], p["bar_fg"]
            quiet = blend(bg, fg, quiet_amount)
            hover = blend(bg, p["bar_accent"], hover_amount)
            self.assertGreaterEqual(rc.contrast(quiet, bg), 4.5, path)
            self.assertGreaterEqual(rc.contrast(fg, hover), 4.5, path)
            if path.parent.name == "night-riviera":
                self.assertGreaterEqual(rc.contrast(p["accent_fg"], p["bar_accent"]), 4.5)
                continue
            rail = blend(bg, p["surface"], rail_amount)
            subtle = blend(rail, fg, subtle_amount)
            over = blend(rail, fg, over_amount)
            for ink in (fg, quiet, subtle, p["bar_accent"], p["bar_danger"],
                        p["bar_success"], p["bar_warning"], p["bar_info"]):
                self.assertGreaterEqual(rc.contrast(ink, rail), 4.5, path)
            self.assertGreaterEqual(rc.contrast(subtle, over), 4.5, path)
