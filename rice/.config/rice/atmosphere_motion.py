"""Non-interactive, low frame rate weather layers above hyprpaper, below apps."""

import json
import math
import random
import subprocess
import time

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from atmosphere import active
from atmosphere_data import CACHE, STATE, WALLS
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk
from gi.repository import GtkLayerShell as Layer
from widget_data import load

LINK = CACHE / "wallpaper"
rng = random.Random(74)
DROPS = [(rng.random(), rng.random(), rng.uniform(0.32, 1)) for _ in range(230)]


def particles(cr, w, h, sky, night, t):
    if sky in ("rain", "storm", "showers", "snow"):
        snow = sky == "snow"
        for u, v, z in DROPS[: 85 if sky == "showers" else 215]:
            x = (u + 0.018 * math.sin(t * 0.6 + v * 30) if snow else u - t * 0.12 * z) % 1
            y = (v + t * z * (0.06 if snow else 0.62)) % 1
            cr.set_source_rgba(0.87, 0.96, 1, z * (0.72 if snow else 0.36))
            if snow:
                cr.arc(x * w, y * h, 2.6 * z, 0, math.tau)
                cr.fill()
            else:
                cr.move_to(x * w, y * h)
                cr.rel_line_to(-5 * z, 15 * z)
                cr.set_line_width(1)
                cr.stroke()
    elif night and sky in ("clear", "fair"):
        for u, v, z in DROPS[:84]:
            cr.set_source_rgba(0.95, 0.98, 1, 0.35 + 0.34 * math.sin(t * z * 2 + u * 75))
            cr.arc(u * w, v * h * 0.24, 1.4 * z, 0, math.tau)
            cr.fill()
    else:
        fog = sky == "fog"
        for u, v, z in DROPS[:10]:
            cr.save()
            cr.translate(((u + t * 0.01 * z) % 1 * 1.6 - 0.3) * w, h * ((0.43 if fog else 0) + 0.27 * v))
            cr.scale(0.36 * w * z, 0.08 * h * z)
            gradient = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
            gradient.add_color_stop_rgba(0, 0.97, 0.98, 1, 0.17 if fog else 0.09)
            gradient.add_color_stop_rgba(1, 0.97, 0.98, 1, 0)
            cr.set_source(gradient)
            cr.paint()
            cr.restore()


class Coast:
    def __init__(self):
        self.display = Gdk.Display.get_default()
        self.windows = []
        self.paused = True
        self.frame = self.previous = None
        self.timer = None
        self.path = None
        self.display.connect("monitor-added", self.rebuild)
        self.display.connect("monitor-removed", self.rebuild)
        self.watch = Gio.File.new_for_path(str(CACHE)).monitor_directory(Gio.FileMonitorFlags.NONE, None)
        self.watch.connect("changed", self.changed)
        self.rebuild()
        self.status()
        GLib.timeout_add_seconds(3, self.status)

    def rebuild(self, *_):
        for win in self.windows:
            win.destroy()
        self.windows.clear()
        for i in range(self.display.get_n_monitors()):
            win = Gtk.Window(decorated=False)
            win.set_app_paintable(True)
            win.set_visual(win.get_screen().get_rgba_visual())
            Layer.init_for_window(win)
            Layer.set_namespace(win, "rice-atmosphere")
            Layer.set_layer(win, Layer.Layer.BACKGROUND)
            Layer.set_monitor(win, self.display.get_monitor(i))
            Layer.set_keyboard_mode(win, Layer.KeyboardMode.NONE)
            Layer.set_exclusive_zone(win, -1)
            for edge in (Layer.Edge.LEFT, Layer.Edge.RIGHT, Layer.Edge.TOP, Layer.Edge.BOTTOM):
                Layer.set_anchor(win, edge, True)
            win.connect("map", lambda w: w.input_shape_combine_region(cairo.Region()))
            win.connect("draw", self.draw)
            win.show_all()
            self.windows.append(win)

    def changed(self, monitor, file, other, event):
        if file.get_basename() == "wallpaper" or (other and other.get_basename() == "wallpaper"):
            self.sync()

    def sync(self):
        path = LINK.resolve()
        if path == self.path or self.paused or not path.is_relative_to(WALLS) or not path.is_file():
            return
        self.path = path
        self.sky = path.stem.split("-")[1]
        self.previous = self.frame
        self.start = time.monotonic()
        if self.previous:
            self.tick()
        try:
            self.frame = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), 1920, 1080, True)
        except GLib.Error:
            self.frame = None

    def status(self):
        if not active():
            Gtk.main_quit()
            return False
        paused = not load(STATE).get("effects", True)
        if not paused:
            try:

                def query(what):
                    return json.loads(subprocess.check_output(["hyprctl", "-j", what], timeout=1))

                outputs = query("monitors")
                visible = {m["activeWorkspace"]["id"] for m in outputs if m.get("dpmsStatus", True)}
                paused = not visible or any(
                    w["id"] in visible and w.get("hasfullscreen") for w in query("workspaces")
                )
            except (OSError, ValueError, KeyError, subprocess.SubprocessError):
                paused = True
        if paused != self.paused:
            self.paused = paused
            if paused:
                self.frame = self.previous = self.path = None
                for win in self.windows:
                    win.queue_draw()
            else:
                self.sync()
                if not self.timer:
                    self.timer = GLib.timeout_add(66, self.tick)
        return True

    def tick(self):
        if self.paused:
            self.timer = None
            return False
        for win in self.windows:
            win.queue_draw()
        return True

    def draw(self, win, cr):
        cr.set_operator(cairo.OPERATOR_CLEAR)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        if self.paused or not self.path:
            return True
        w, h = win.get_allocated_width(), win.get_allocated_height()
        t = time.monotonic()
        if self.previous:
            opacity = 1 - min(1, (t - self.start) / 1.3)
            pix = self.previous
            if opacity <= 0:
                self.previous = None
            else:
                cr.save()
                scale = max(w / pix.get_width(), h / pix.get_height())
                cr.translate((w - pix.get_width() * scale) / 2, (h - pix.get_height() * scale) / 2)
                cr.scale(scale, scale)
                Gdk.cairo_set_source_pixbuf(cr, pix, 0, 0)
                cr.paint_with_alpha(opacity * opacity * (3 - 2 * opacity))
                cr.restore()
        particles(cr, w, h, self.sky, self.path.parent.name == "dark", t)
        return True


if __name__ == "__main__" and active() and Layer.is_supported():
    coast = Coast()
    Gtk.main()
