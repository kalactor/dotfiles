"""Perilune phase estimates and the two-display wallpaper handoff."""

from datetime import datetime
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest

from helpers import ROOT, SCRIPTS

ORBIT = ROOT / "rice/.config/rice/themes/perilune/orbit.py"


class PeriluneTests(unittest.TestCase):
    def test_lunar_phase_and_illumination(self):
        module = runpy.run_path(str(ORBIT))
        for instant, expected in [
            ("2024-04-08T18:00+00:00", ("New moon", 0)),
            ("2024-04-23T23:49+00:00", ("Full moon", 100)),
        ]:
            turn = module["phase"](datetime.fromisoformat(instant).timestamp())
            self.assertEqual(module["describe"](turn), expected)
        for turn, name in [(0.25, "First quarter"), (0.75, "Last quarter")]:
            self.assertEqual(module["describe"](turn), (name, 50))

    def test_upper_display_recovers_even_when_primary_is_already_correct(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            cache = home / ".cache/rice"
            cache.mkdir(parents=True)
            (cache / "theme-mode").write_text("light")
            (cache / "theme-engine").write_text("static")
            (cache / "theme-name").write_text("perilune")
            folder = home / ".config/rice/themes/perilune"
            (folder / "horizon").mkdir(parents=True)
            horizon = folder / "horizon/light.jpg"
            horizon.touch()
            main = home / "walls/light/primary.jpg"
            main.parent.mkdir(parents=True)
            main.touch()
            (folder / "theme.conf").write_text(f"wallpaper_root={home}/walls\n")
            ctl = home / "hyprctl"
            ctl.write_text("""#!/bin/sh
case "$2" in
  listactive) echo "DP-3: $PRIMARY"; echo "HDMI-A-1: $UPPER" ;;
  wallpaper) echo "$3" > "$HOME/request" ;;
  *) exit 1 ;;
esac
""")
            ctl.chmod(0o755)
            for theme, current, expected in (("perilune", main, horizon), ("other", horizon, main)):
                (folder.parent / theme).mkdir(exist_ok=True)
                (folder.parent / theme / "theme.conf").write_text(f"wallpaper_root={home}/walls\n")
                env = dict(os.environ, HOME=tmp, PATH=f"{home}:{os.environ['PATH']}",
                           PRIMARY=str(main), UPPER=str(current), RICE_THEME_NAME=theme,
                           RICE_THEME_ENGINE="static")
                subprocess.run([SCRIPTS / "wall", "ensure-mode", "light"], check=True, env=env)
                self.assertEqual((home / "request").read_text().strip(), f"HDMI-A-1,{expected},cover")
