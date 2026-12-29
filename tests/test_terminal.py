"""Render the terminal stack together and test interactive startup in isolation."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import tomllib
import unittest

from helpers import ROOT, load_script


class TerminalThemeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rc = load_script("rice-contrast")
        manifest = ROOT / "wallust/.config/wallust/wallust.toml"
        cls.entries = {name: path for name, path, _ in cls.rc.parse_wallust_templates(manifest)}

    def test_every_variant_uses_the_same_roles(self):
        root = ROOT / "rice/.config/rice/themes"
        for path in sorted(root.glob("*/*.env")):
            if path.stem not in ("dark", "light"):
                continue
            with self.subTest(theme=path.parent.name, mode=path.stem):
                palette = self.rc.read_palette(path)
                def render(name):
                    return self.rc.render_text(self.entries[name].read_text(), palette, name)

                kitty = dict(line.split() for line in render("kitty").splitlines()
                             if line.strip() and not line.startswith("#"))
                prompt = tomllib.loads(render("starship"))
                fetch = json.loads(render("fastfetch"))
                for color in (kitty["active_tab_background"], kitty["active_border_color"],
                              prompt["palettes"][prompt["palette"]]["accent"],
                              fetch["display"]["color"]["title"]):
                    self.assertEqual(color, palette["accent"])
                self.assertEqual(kitty["active_tab_foreground"], palette["accent_fg"])
                self.assertIn(f'theme[selected_fg]="{palette["selection_fg"]}"', render("btop"))
                self.assertIn(f'theme[meter_bg]="{palette["surface_alt"]}"', render("btop"))
                self.assertIn(f"horizontal_gradient_color_2 = '{palette['accent']}'", render("cava"))
                self.assertIn(f"gradient_color_1 = '{palette['accent_alt']}'", render("cava"))

    def test_monitor_configs_select_generated_themes(self):
        self.assertIn('color_theme = "wallust.theme"', (ROOT / "btop/.config/btop/btop.conf").read_text())
        self.assertIn("theme = 'wallust'", (ROOT / "cava/.config/cava/config").read_text())

    def test_fetch_startup_uses_available_space_and_runs_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            stub = home / "fastfetch"
            stub.write_text('#!/bin/sh\necho "$2"\n')
            stub.chmod(0o755)
            generated = home / ".cache/rice/fastfetch.jsonc"
            generated.parent.mkdir(parents=True)
            fallback = home / ".config/fastfetch/terminal-startup-config.jsonc"
            for shell, rc in (("bash", "bash/.bashrc"), ("zsh", "zsh/.zshrc")):
                if not shutil.which(shell):
                    continue
                text = (ROOT / rc).read_text()
                start = text.index('if [[ -n "$KITTY_WINDOW_ID"')
                guard = text[start:text.index("\nfi", start)+3]
                for cols, lines, ready, expected in ((120, 30, False, fallback),
                                                     (120, 30, True, generated),
                                                     (42, 30, True, fallback),
                                                     (120, 12, True, fallback)):
                    with self.subTest(shell=shell, cols=cols, lines=lines, ready=ready):
                        if ready:
                            generated.touch()
                        else:
                            generated.unlink(missing_ok=True)
                        env = {"PATH": f"{tmp}:/usr/bin", "HOME": tmp, "KITTY_WINDOW_ID": "42"}
                        script = f"COLUMNS={cols}; LINES={lines}\n{guard}\n{guard}\n"
                        args = [shell, "-fc"] if shell == "zsh" else [shell, "--norc", "-c"]
                        lines_out = subprocess.check_output([*args, script], env=env, text=True)
                        self.assertEqual(lines_out.splitlines(), [str(expected)])
