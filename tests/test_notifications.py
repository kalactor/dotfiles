"""Desktop notification behavior without sending anything to the user's session."""
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

from helpers import ROOT, SCRIPTS, load_script


class NotificationTests(unittest.TestCase):
    def test_initial_state_and_signals_show_the_same_muted_status(self):
        module = runpy.run_path(str(ROOT / "waybar/.config/waybar/notifications.py"))
        proxy = Mock()
        proxy.call_sync.return_value.unpack.return_value = ((True, False, 2, False),)
        params = Mock()
        params.unpack.return_value = (2, True, False, False)
        with patch("builtins.print") as output:
            module["refresh"](proxy)
            module["on_signal"](proxy, None, "SubscribeV2", params)
        initial, update = [json.loads(c.args[0]) for c in output.call_args_list]
        self.assertEqual(initial, update)
        self.assertEqual(update["text"], "\u2002DND 2")
        self.assertEqual(module["status"](0, False, True)["text"], "Paused")
        self.assertEqual(module["status"](0, False, False)["text"], "")

    def test_bell_only_reserves_a_gap_for_visible_text(self):
        module = runpy.run_path(str(ROOT / "waybar/.config/waybar/notifications.py"))
        for count, expected in [(0, ""), (1, "\u20021"), (100, "\u2002100")]:
            with patch("builtins.print") as output:
                module["emit"](module["status"](count, False, False))
            self.assertEqual(json.loads(output.call_args.args[0])["text"], expected)

    def test_screenshot_actions_target_the_saved_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, script in {
                "grim": 'printf png > "$1"',
                "slurp": "exit 1",
                "wl-copy": "cat >/dev/null",
                "notify-send": 'printf "%s\\n" "$@" > "$HOME/alert"; echo "$ACTION"',
                "satty": 'echo "$2" > "$HOME/annotate"',
                "dolphin": 'echo "$2" > "$HOME/folder"',
            }.items():
                command = root / name
                command.write_text("#!/bin/sh\n" + script + "\n")
                command.chmod(0o755)
            for action in ("annotate", "folder"):
                env = dict(os.environ, HOME=tmp, PATH=f"{tmp}:{os.environ['PATH']}",
                           RICE_SCREENSHOT_DIR=str(root / "test shots"), ACTION=action)
                subprocess.run([SCRIPTS / "rice-screenshot", "full"], env=env, check=True)
                args = (root / "alert").read_text().splitlines()
                saved = Path(args[args.index("-i") + 1])
                self.assertEqual(saved.read_text(), "png")
                self.assertEqual(args[-1], saved.name)
                self.assertIn("annotate=Annotate", args)
                self.assertIn("folder=Show in folder", args)
                self.assertEqual((root / action).read_text().strip(), str(saved))

    def test_theme_notification_colors_and_contrast(self):
        rc = load_script("rice-contrast")
        template = (ROOT / "wallust/.config/wallust/templates/swaync-colors.css").read_text()
        css = (ROOT / "swaync/.config/swaync/style.css").read_text()
        def mix(a, b, amount):
            return rc.rgb_to_hex(tuple(round(x * (1 - amount) + y * amount)
                                      for x, y in zip(rc.hex_to_rgb(a), rc.hex_to_rgb(b))))
        for path in (ROOT / "rice/.config/rice/themes").glob("*/*.env"):
            palette = rc.read_palette(path)
            colors = rc.render_text(template, palette)
            self.assertIn("@define-color accent " + palette["accent"], colors)
            surface, fg, accent = (palette[k] for k in ("surface", "surface_fg", "accent"))
            self.assertIn("mix(@surface, @accent, 0.08)", css)
            self.assertGreaterEqual(rc.contrast(accent, mix(surface, accent, .08)), 4.5, path)
            self.assertGreaterEqual(rc.contrast(palette["accent_fg"], accent), 4.5, path)
            self.assertGreaterEqual(rc.contrast(mix(surface, fg, .76),
                                                mix(surface, accent, .06)), 4.5, path)
