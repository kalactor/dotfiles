"""Test selection and weather with a private home, service stub and no network."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from helpers import ROOT, SCRIPTS

CONF = ROOT / "rice/.config/rice"
with patch.object(sys, "path", [str(CONF), *sys.path]):
    import widget_data as widgets


class PreferencesTests(unittest.TestCase):
    def test_quick_settings_colors_are_defined_by_the_shared_palette(self):
        css = (CONF/"quick.css").read_text()
        colors = (ROOT/"wallust/.config/wallust/templates/waybar-colors.css").read_text()
        roles = set(re.findall(r"@(\w+)", css))
        defined = set(re.findall(r"@define-color (\w+)", colors))
        self.assertEqual(roles - defined, set())

    def test_every_theme_has_two_placements(self):
        installed = {p.parent.name for p in (CONF/"themes").glob("*/theme.conf")}
        self.assertEqual(set(widgets.POSITIONS), installed)
        for slug, choices in widgets.POSITIONS.items():
            self.assertEqual(len(choices), 2)
            expected = {"lunar"} if slug == "perilune" else {"tl", "tr", "bl", "br"}
            self.assertTrue(set(choices) <= expected)

    def test_perilune_uses_the_lunar_clock_only(self):
        lunar, items = widgets.layers("perilune", {})
        self.assertTrue(lunar)
        self.assertEqual(items, ["weather", "music", "system"])
        self.assertEqual(widgets.layers("perilune", {"perilune": ["clock"]}), (True, []))
        self.assertEqual(widgets.layers("perilune", {"visible": False}), (False, []))

    def test_last_widget_can_be_switched_back_on(self):
        state = {"dune": ["music"]}
        widgets.change("dune", state, "music")
        self.assertEqual(widgets.layers("dune", state), (False, []))
        widgets.change("dune", state, "toggle")
        self.assertEqual(widgets.layers("dune", state), (False, list(widgets.ITEMS)))

    def test_commands_keep_selections_local_and_visibility_global(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home/".config").mkdir()
            (home/".config/rice").symlink_to(CONF)
            marker = home/".cache/rice/theme-name"
            marker.parent.mkdir(parents=True)
            marker.write_text("mclaren")
            trace = home/"calls"
            stub = home/"systemctl"
            stub.write_text('#!/bin/sh\necho "$*" >> "$HOME/calls"\n')
            stub.chmod(0o755)
            env = dict(os.environ, HOME=tmp, PATH=f"{tmp}:/usr/bin", PYTHONDONTWRITEBYTECODE="1")

            def run(action):
                return subprocess.check_output([SCRIPTS/"rice-widgets", action], env=env, text=True)

            for key in widgets.ITEMS:
                run(key)
                self.assertNotIn(key, json.loads(run("status"))["widgets"])
                run(key)
                self.assertIn(key, json.loads(run("status"))["widgets"])
            run("weather")
            run("off")
            marker.write_text("perilune")
            run("restore")
            self.assertEqual(trace.read_text().splitlines()[-2:],
                             ["--user stop rice-perilune.service", "--user stop rice-widgets.service"])
            run("on")
            self.assertIn("weather", json.loads(run("status"))["widgets"])
            marker.write_text("mclaren")
            self.assertNotIn("weather", json.loads(run("status"))["widgets"])
            run("reset")
            self.assertEqual(json.loads(run("status"))["widgets"], list(widgets.ITEMS))


class WeatherTests(unittest.TestCase):
    payload = {"text": "☂ -3", "tooltip": "<b>Rain &amp; snow</b> -3°\nFeels Like: -6°\nWind: 2 km/h"}

    def setUp(self):
        self.cache = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(widgets, "CACHE", self.cache))
        self.query = self.enterContext(patch.object(widgets.subprocess, "check_output"))

    def test_parse_wttrbar(self):
        self.assertEqual(widgets.parse_weather(self.payload),
                         widgets.Weather("☂", "-3°", "Rain & snow", "Feels like -6°"))
        for payload in ({}, {"text": "", "tooltip": "offline"}, None):
            with self.assertRaises(ValueError):
                widgets.parse_weather(payload)

    def test_fresh_read_is_shared_and_location_changes_invalidate_it(self):
        self.query.side_effect = ["here", json.dumps(self.payload), "here", "there", OSError()]
        self.assertEqual(widgets.weather(), (self.payload, False))
        self.assertEqual(widgets.weather(), (self.payload, False))
        self.assertEqual(self.query.call_count, 3)
        self.assertEqual(widgets.weather(), (None, True))

    def test_offline_sample_expires(self):
        self.query.side_effect = ["here", json.dumps(self.payload), "here", OSError(), "here", "invalid"]
        widgets.weather()
        for age, expected in ((1200, self.payload), (8000, None)):
            old = time.time()-age
            os.utime(self.cache/"widget-weather.json", (old, old))
            self.assertEqual(widgets.weather(), (expected, True))
