#!/usr/bin/env python3
"""Tests for rice-walls and the wallpaper manifest."""
from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from helpers import ROOT, load_script

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None

RICE = ROOT / "rice" / ".config" / "rice"
MANIFEST = RICE / "walls.manifest"
THEMES = RICE / "themes"


def run(walls, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        status = walls.main(list(args))
    return status, out.getvalue()


def theme_conf(theme: str) -> dict[str, str]:
    values = {}
    for line in (THEMES / theme / "theme.conf").read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.startswith("#"):
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
    return values


class ManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.walls = load_script("rice-walls")
        cls.entries = cls.walls.read_manifest(MANIFEST)

    def test_every_entry_is_well_formed(self):
        self.assertTrue(self.entries)
        for entry in self.entries:
            theme, mode, name = entry["rel"].split("/")
            self.assertTrue((THEMES / theme / "theme.conf").is_file(), entry["rel"])
            self.assertIn(mode, ("light", "dark"))
            self.assertRegex(entry["size"], r"^\d+x\d+$", entry["rel"])
            self.assertTrue(
                entry["recipe"] in ("-", "bundled") or entry["recipe"].startswith("wallhaven:"), entry["rel"]
            )

    def test_every_theme_has_light_and_dark_wallpapers(self):
        for theme in sorted(p.name for p in THEMES.iterdir() if (p / "theme.conf").is_file()):
            for mode in ("light", "dark"):
                self.assertTrue(
                    any(e["rel"].startswith(f"{theme}/{mode}/") for e in self.entries),
                    f"{theme} has no {mode} wallpaper in the manifest",
                )

    def test_theme_defaults_are_listed_in_the_manifest(self):
        listed = {e["rel"] for e in self.entries}
        for theme in sorted(p.name for p in THEMES.iterdir() if (p / "theme.conf").is_file()):
            conf = theme_conf(theme)
            for key in ("default_light", "default_dark"):
                rel = conf[key].replace("~/Pictures/walls/", "")
                self.assertIn(rel, listed, f"{theme} {key} is not in walls.manifest")
                self.assertTrue(Path(rel).name.startswith("01-"), rel)

    def test_all_bundled_art_is_present_and_matches_the_manifest(self):
        bundled = [entry for entry in self.entries if entry["recipe"] == "bundled"]
        self.assertEqual({entry["rel"].split("/")[0] for entry in bundled},
                         {"atmosphere", "lamplight", "phosphor", "karesansui", "perilune",
                          "gulf", "vermeer", "bauhaus", "sumi", "yozakura", "shortwave"})
        for entry in bundled:
            theme, mode, name = entry["rel"].split("/")
            source = THEMES / theme / "wallpapers" / mode / name
            self.assertTrue(source.is_file(), entry["rel"])
            if Image is not None:
                self.assertEqual(self.walls.image_size(source), entry["size"])


@unittest.skipIf(Image is None, "Pillow is required")
class CheckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.walls = load_script("rice-walls")

    def test_lamplight_restores_both_modes_offline_and_keeps_existing_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            args = ["--manifest", str(MANIFEST), "--walls-root", str(root), "--theme", "lamplight"]
            status, text = run(self.walls, "--install-bundled", *args)
            self.assertEqual(status, 0, text)
            self.assertIn("2 fetched", text)
            status, text = run(self.walls, "--check", *args)
            self.assertEqual(status, 0, text)
            day = root / "lamplight/light/01-lamplight-morning.jpg"
            (root / "lamplight/dark/01-lamplight-moonrise.jpg").unlink()
            Image.new("RGB", (2560, 1440), "red").save(day)
            before = day.read_bytes()
            status, text = run(self.walls, "--fetch", *args)
            self.assertEqual(status, 0, text)
            self.assertIn("1 fetched", text)
            self.assertEqual(day.read_bytes(), before)

    def write_manifest(self, root: Path, size: str) -> Path:
        path = root / "walls.manifest"
        path.write_text(
            "# comment\nfoo/light/01-a.jpg\t%s\t-\thttps://example.test/a\n" % size, encoding="utf-8"
        )
        return path

    def test_missing_file_is_reported_with_its_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = self.write_manifest(root, "64x36")
            status, text = run(self.walls, "--manifest", str(manifest), "--walls-root", str(root / "w"))
            self.assertEqual(status, 1, text)
            self.assertIn("manual", text)
            self.assertIn("https://example.test/a", text)

    def test_matching_file_passes_and_resized_file_is_flagged(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            image = root / "w" / "foo" / "light" / "01-a.jpg"
            image.parent.mkdir(parents=True)
            Image.new("RGB", (64, 36), "#ffffff").save(image)
            status, text = run(
                self.walls, "--manifest", str(self.write_manifest(root, "64x36")), "--walls-root", str(root / "w")
            )
            self.assertEqual(status, 0, text)
            status, text = run(
                self.walls, "--manifest", str(self.write_manifest(root, "128x72")), "--walls-root", str(root / "w")
            )
            self.assertEqual(status, 1, text)
            self.assertIn("changed", text)


if __name__ == "__main__":
    unittest.main()
