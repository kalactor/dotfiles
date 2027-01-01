#!/usr/bin/env python3
"""Capture the desktop components in an offscreen GTK window, without applying a theme."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[1]
RICE = REPO / "rice/.config/rice"
BAR = REPO / "waybar/.config/waybar"
SCRIPTS = REPO / "bin/.local/bin"
TEMPLATE = REPO / "wallust/.config/wallust/templates/waybar-colors.css"
sys.path[:0] = [str(RICE), str(BAR)]

import widget_view as widgets
from widget_view import data, Gdk, Gtk
from gi.repository import GdkPixbuf
from themes.perilune import orbit
import bar_picker

LAYOUTS = json.loads((BAR / "layouts.json").read_text())
WIDTH, HEIGHT = 1920, 1080
CONTRAST = runpy.run_path(str(SCRIPTS / "rice-contrast"))
ROLES = ("background", "foreground", "accent", "accent_alt", "selection_bg", "success")


def swatches(colors, output):
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="68" viewBox="0 0 720 68">']
    for i, key in enumerate(ROLES):
        code = colors[key].upper()
        if not re.fullmatch("#[A-F0-9]{6}", code):
            raise ValueError(f"Invalid {key} for {output}")
        ink = max(["#000000", "#FFFFFF"], key=lambda c: CONTRAST["contrast"](c, code))
        svg.extend([f'<rect x="{120*i}" width="120" height="68" fill="{code}"/>',
                    f'<text x="{120*i+60}" y="41" text-anchor="middle" font-family="monospace" '
                    f'font-size="21" fill="{ink}">{code}</text>'])
    output.write_text("\n".join([*svg, "</svg>\n"]))


def capture(slug, mode, image, conf, colors, target):
    now = datetime(2026, 5, 14, 9 if mode == "light" else 21, 42)
    lunar, items = data.layers(slug, {})
    art = widgets.Artwork(slug, mode, items, colors, int(conf.get("look_rounding", 10)))
    art.stats = (18, 46, 63)
    art.weather = data.Weather("󰖕", "18°", "Partly cloudy", "Feels like 17°")
    art.track = widgets.Track("Morning light" if mode == "light" else "After hours",
                              "Studio session", True, .62)
    if art.receiver:
        art.receiver.needles = [.72, .61]
        art.receiver.levels(bytes([25, 70, 55, 140, 99, 91, 40, 153, 210, 120, 177, 201] * 2))
    bg = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(image), WIDTH, HEIGHT, False)

    def draw(_, cr):
        Gdk.cairo_set_source_pixbuf(cr, bg, 0, 0)
        cr.paint()
        if lunar:
            cr.save()
            orbit.clock(cr, now, colors)
            cr.restore()
        scale, x, y = widgets.placement(WIDTH, HEIGHT, art.position, art.width, art.height)
        cr.translate(x, y)
        cr.scale(scale, scale)
        art.draw(cr, now)

    profile = "board" if slug == "night-riviera" else widgets.style(slug)
    css = CONTRAST["render_text"](TEMPLATE.read_text(), colors)
    (bar_picker.ROOT / "colors.css").write_text(css)
    bar = bar_picker.preview(profile, LAYOUTS["icons"].get(slug, "◆"), now)
    if lunar:
        _, percent = orbit.describe(orbit.phase(now.timestamp()))
        def sync_phase(w):
            if w.get_name() == "custom-luna":
                w.set_text(f"◐  {percent}%")
            if isinstance(w, Gtk.Container):
                w.foreach(sync_phase)
        sync_phase(bar)
    bar.show_all()
    width = {"board": WIDTH, "perilune": 1180}.get(profile, bar.get_preferred_width().natural_width)
    bar.set_size_request(width, -1)
    win = Gtk.OffscreenWindow()
    fixed = Gtk.Fixed()
    scene = Gtk.DrawingArea(width_request=WIDTH, height_request=HEIGHT)
    scene.connect("draw", draw)
    fixed.put(scene, 0, 0)
    fixed.put(bar, (WIDTH-width)//2, 0)
    win.add(fixed)
    win.show_all()
    while Gtk.events_pending():
        Gtk.main_iteration_do(False)
    pixels = win.get_pixbuf()
    if not pixels or (pixels.get_width(), pixels.get_height()) != (WIDTH, HEIGHT):
        raise RuntimeError(f"Unexpected capture size for {slug}")
    ok, png = pixels.save_to_bufferv("png", [], [])
    win.destroy()
    if not ok:
        raise RuntimeError(f"Could not capture {slug}")
    subprocess.run(["magick", "png:-", "-strip", "-quality", "85", str(target)],
                   input=png, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    themes = RICE / "themes"
    slugs = sorted(p.parent.name for p in themes.glob("*/theme.conf"))
    parser.add_argument("--theme", choices=slugs, action="append")
    parser.add_argument("--output", type=Path, default=REPO/"assets")
    args = parser.parse_args()
    jobs = []
    for slug in args.theme or slugs:
        folder = themes / slug
        conf = CONTRAST["read_palette"](folder/"theme.conf")
        for mode in ("light", "dark"):
            image = Path(conf["default_" + mode]).expanduser()
            bundled = folder / "wallpapers" / mode / image.name
            if bundled.is_file():
                image = bundled
            if not image.is_file():
                parser.error(f"Missing {image}. See docs/credits.md or select --theme perilune.")
            colors = CONTRAST["read_palette"](folder / (mode + ".env"))
            jobs.append((slug, mode, image, conf, colors))
    for part in ("themes", "palettes"):
        (args.output / part).mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="rice-gallery-") as temp:
        # Mirror the sibling layout that Stow creates, in a private profile.
        data.ROOT = Path(temp) / "rice"
        data.ROOT.symlink_to(RICE)
        bar_picker.ROOT = Path(temp) / "waybar"
        bar_picker.ROOT.mkdir()
        shutil.copyfile(BAR / "layouts.json", bar_picker.ROOT / "layouts.json")
        for path in BAR.glob("*.css"):
            if path.name != "colors.css":
                shutil.copyfile(path, bar_picker.ROOT / path.name)
        for slug, mode, image, conf, colors in jobs:
            name = f"{slug}-{mode}"
            capture(slug, mode, image, conf, colors, args.output/"themes"/(name+".webp"))
            swatches(colors, args.output/"palettes"/(name+".svg"))
            print(name, widgets.style(slug), flush=True)


if __name__ == "__main__":
    main()
