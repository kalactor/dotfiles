"""Atmosphere uses only local fixtures in the test suite."""

import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from helpers import ROOT, load_script

RICE = ROOT / "rice/.config/rice"
sys.path.insert(0, str(RICE))
import atmosphere as app
from atmosphere_data import condition, phase_at, scenes, tint

THEME = RICE / "themes/atmosphere"
rc = load_script("rice-contrast")


class Conditions(unittest.TestCase):
    def test_city_matches_and_explicit_coordinates(self):
        with patch.object(app, "request") as req:
            self.assertEqual(app.places("-10.112,-120.567"), [("Custom location", "-10.11,-120.57")])
            for query in ("200,4", "nan,5", "2,181"):
                with self.assertRaises(ValueError):
                    app.places(query)
            req.assert_not_called()
            req.return_value = {
                "results": [{"name": "Nice", "country": "France", "latitude": 43.71, "longitude": 7.26}]
            }
            self.assertEqual(app.places("Nice"), [("Nice, France", "43.71,7.26")])

    def test_forecast(self):
        sample = dict(
            current=dict(
                temperature_2m=16.7, apparent_temperature=15.8, cloud_cover=89, weather_code=61
            ),
            daily=dict(
                time=[f"2026-04-0{i}" for i in range(1, 6)],
                weather_code=[0, 1, 71, 96, 48],
                temperature_2m_min=[4] * 5,
                temperature_2m_max=[20] * 5,
            ),
        )
        with patch.object(app, "request", return_value=sample):
            report = app.fetch("13,11")
            self.assertEqual(report["sky"], "rain")
            self.assertEqual([r[1] for r in report["days"]], ["clear", "fair", "snow", "storm", "fog"])
            self.assertEqual(report["temp"], 17)

    def test_weather_categories(self):
        self.assertEqual(condition(1, 92), "cloudy")
        self.assertEqual(condition(0, 35), "fair")
        self.assertEqual(condition(82, 90), "showers")
        self.assertEqual(condition(66, 100), "rain")
        with self.assertRaises(ValueError):
            condition(101)

    def test_cache_outage_and_location_isolation(self):
        with patch.object(
            app, "fetch", side_effect=[dict(sky="snow", temp=-1), OSError(), TimeoutError()]
        ) as call:
            report = app.update("3,4", {}, 1000)
            self.assertIs(report, app.update("3,4", report, 1899))
            self.assertEqual(call.call_count, 1)
            stale = app.update("3,4", report, 1900)
            self.assertTrue(stale["offline"])
            self.assertEqual(stale["stable"], "snow")
            self.assertNotIn("sky", app.update("3,5", stale, 1901))

    def test_dry_change_needs_confirmation_rain_is_immediate(self):
        result = {}
        with patch.object(
            app, "fetch", side_effect=[dict(sky=s) for s in ("clear", "fair", "fair", "rain")]
        ):
            for n, sky in enumerate(("clear", "clear", "fair", "rain")):
                result = app.update("2,3", result, 1000 + n * 900)
                self.assertEqual(result["stable"], sky)

    def test_solar_boundaries_and_forced_mode(self):
        rise = datetime(2026, 2, 20, 6, 0, tzinfo=timezone.utc)
        setting = rise + timedelta(hours=12)
        for mode, mins, phase in (
            ("dark", -46, "night"),
            ("dark", -30, "twilight"),
            ("light", 0, "dawn"),
            ("light", 440, "day"),
            ("dark", 440, "night"),
            ("light", 715, "sunset"),
            ("dark", 721, "twilight"),
            ("dark", 801, "night"),
        ):
            self.assertEqual(phase_at(mode, rise + timedelta(minutes=mins), rise, setting), phase)
        self.assertEqual(phase_at("light", rise, None, None), "day")

    def test_resolve_offline_then_pin_and_return_to_live(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with (
                patch.multiple(
                    app,
                    STATE=root / "state.json",
                    REPORT=root / "cache.json",
                    CACHE=root,
                    WALLS=THEME / "wallpapers",
                    MODE=ROOT / "bin/.local/bin/rice-mode",
                ),
                patch.object(app, "fetch", side_effect=OSError()) as request,
            ):
                app.configure(location="0.00,0.00")
                for pin, expected in [(None, "clear"), ("storm", "storm"), (None, "clear")]:
                    app.configure(preview=pin)
                    path, heat = app.resolve("dark")
                    self.assertIn(f"-{expected}-", path.name)
                    self.assertEqual(heat, "mild")
                request.assert_called_once()
                self.assertEqual((root / "state.json").stat().st_mode & 0o777, 0o600)

    def test_consumers_share_forecast_without_polling_or_leaking_previous_location(self):
        from widget_data import parse_weather

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with (
                patch.multiple(app, CACHE=root, STATE=root / "state.json", REPORT=root / "cache.json"),
                patch.object(app, "fetch") as network,
            ):
                app.configure(location="2.00,3.00")
                app.write(
                    app.REPORT,
                    dict(
                        location="2.00,3.00",
                        sky="rain",
                        temp=18,
                        feels=16,
                        cloud=99,
                        observed=app.time.time(),
                        offline=False,
                    ),
                )
                payload, stale = app.payload()
                self.assertFalse(stale)
                self.assertEqual(parse_weather(payload).condition, "Rain")
                self.assertEqual(parse_weather(payload).temp, "18°")
                app.configure(location="4.00,5.00")
                self.assertEqual(app.payload(), (None, True))
                network.assert_not_called()

    def test_preview_cannot_reactivate_a_different_theme(self):
        with patch.object(app, "active", return_value=False), patch.object(app, "configure") as save:
            with self.assertRaises(ValueError):
                app.preview("storm")
            save.assert_not_called()


class Prints(unittest.TestCase):
    def test_every_print_and_temperature_band(self):
        for mode in ("light", "dark"):
            base = rc.read_palette(THEME / (mode + ".env"))
            folder = THEME / "wallpapers" / mode
            self.assertEqual({n for n, _, _ in scenes(mode)}, {p.name for p in folder.glob("*.webp")})
            for name, sky, phase in scenes(mode):
                sample = rc.sample_wallpaper(folder / name)
                for heat in ("cold", "mild", "hot"):
                    with self.subTest(scene=name, heat=heat):
                        colors = tint(base, mode, name, heat, rc.mix)
                        background = rc.effective_background(colors["background"], sample, 0.78 * 0.96)
                        pal = rc.compute_palette(colors, None, background, sample, mode)
                        self.assertEqual(rc.check_palette(pal), [])
                        for key in ("accent", "muted"):
                            self.assertGreaterEqual(rc.contrast(pal[key], pal["surface_alt"]), 4.5)
                        well = rc.mix(pal["surface"], pal["accent"], 0.08)
                        self.assertGreaterEqual(rc.contrast(pal["accent"], well), 4.5)
