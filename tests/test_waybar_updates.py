"""Follow Waybar's update events without opening Kitty or changing packages."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from helpers import ROOT, load_script

WAYBAR = ROOT / "waybar/.config/waybar"
UPDATES = WAYBAR / "updates.sh"


class WaybarUpdates(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = dict(os.environ, XDG_RUNTIME_DIR=tmp.name, PATH=f"{tmp.name}:/usr/bin",
                        MODULE=str(UPDATES))
        self.stub("checkupdates", """
            echo check >> checks
            cat packages
            exit "${CHECK_EXIT:-0}"
        """)
        # Stand in for Waybar by running the configured status command on each signal.
        self.stub("pkill", """
            echo "$*" >> signals
            "$MODULE" >> readings
        """)
        self.stub("kitty", """
            echo "$*" >> terminals
            if [[ -z ${SECOND_CLICK:-} ]]; then
                SECOND_CLICK=1 "$MODULE" upgrade
            fi
            if [[ -f remaining ]]; then mv remaining packages; fi
            exit "${TERMINAL_EXIT:-0}"
        """)
        (self.root / "packages").write_text("linux 1 -> 2\nmesa 4 -> 5\n")

    def stub(self, name, body):
        file = self.root / name
        file.write_text("#!/usr/bin/env bash\nset -eu\n" + body)
        file.chmod(0o755)

    def invoke(self, *args, code=0, **overrides):
        proc = subprocess.run([UPDATES, *args], cwd=self.root, env={**self.env, **overrides},
                              capture_output=True, text=True, timeout=5)
        self.assertEqual(proc.returncode, code, proc.stderr)
        return json.loads(proc.stdout) if proc.stdout else None

    def readings(self):
        return [json.loads(line) for line in (self.root / "readings").read_text().splitlines()]

    def test_refresh_after_upgrade_and_no_duplicate_terminal(self):
        (self.root / "remaining").write_text("")
        self.invoke("upgrade")
        busy, finished = self.readings()
        self.assertEqual(busy["class"], "updating")
        self.assertEqual(finished["text"], "")
        self.assertEqual((self.root / "terminals").read_text().splitlines(), ["-e sudo pacman -Syu"])
        self.assertEqual((self.root / "checks").read_text().splitlines(), ["check"])

    def test_cancelled_terminal_rechecks_packages(self):
        self.invoke("upgrade", TERMINAL_EXIT="130", code=130)
        self.assertEqual(self.readings()[-1]["text"], "2")

    def test_recheck_reports_remaining_updates_even_after_success(self):
        (self.root / "remaining").write_text("mesa 4 -> 5\n")
        self.invoke("upgrade")
        status = self.readings()[-1]
        self.assertEqual(status["text"], "1")
        self.assertIn("1 package update\n", status["tooltip"])
        self.assertIn("mesa 4 → 5", status["tooltip"])

    def test_empty_and_failed_checks_are_distinct(self):
        self.assertEqual(self.invoke(CHECK_EXIT="2")["text"], "")
        for error in ("1", "124"):
            self.assertEqual(self.invoke(CHECK_EXIT=error)["class"], "error")

    def test_tooltip_is_bounded_and_escaped(self):
        (self.root / "packages").write_text("test 1&2 -> 3\n" * 13)
        result = self.invoke()
        self.assertEqual(result["text"], "13")
        self.assertEqual(result["tooltip"].count("1&amp;2 → 3"), 10)
        self.assertIn("and 3 more", result["tooltip"])

    def test_manual_refresh_targets_only_the_update_signal(self):
        self.invoke("refresh")
        self.assertFalse((self.root / "terminals").exists())
        bar = load_script("rice-bar")
        with patch.multiple(bar, BASE=WAYBAR, CACHE=self.root, THEME_NAME=self.root / "theme-name"):
            layouts = bar.load_layouts()
            for layout in ("default", *layouts["order"]):
                config = bar.build_config(layout, layouts)
                module = config["custom/updates"]
                self.assertFalse(module["exec-on-event"])
                self.assertEqual(module["interval"], 3600)
                self.assertEqual(module["on-click"], module["exec"] + " upgrade")
                self.assertEqual(module["on-click-right"], module["exec"] + " refresh")
                self.assertEqual((self.root / "signals").read_text().strip(),
                                 f"-RTMIN+{module['signal']} -H -u {os.getuid()} -x waybar")
                for key, other in config.items():
                    if key != "custom/updates" and isinstance(other, dict):
                        self.assertNotEqual(module["signal"], other.get("signal"), key)
