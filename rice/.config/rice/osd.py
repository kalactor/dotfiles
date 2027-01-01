"""Click-through, themed media-key feedback. One surface per session."""
from concurrent.futures import ThreadPoolExecutor
import json
import math
import subprocess
import sys
from time import monotonic

import cairo
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, Gio, GLib, Gtk, GtkLayerShell as Layer, Pango, PangoCairo

import osd_controls as controls

WIDTH, HEIGHT = 416, 120
TITLES = {"volume": "Volume", "brightness": "Brightness", "mic": "Microphone"}
ROLES = {"volume": "accent", "brightness": "warning", "mic": "info"}


def color(cr, rgb, alpha=1):
    cr.set_source_rgba(*rgb, alpha)


def box(cr, x, y, w, h, radius):
    r = min(w/2, h/2, radius)
    cr.new_sub_path()
    for i, (cx, cy) in enumerate(((x+w-r, y+r), (x+w-r, y+h-r),
                                  (x+r, y+h-r), (x+r, y+r))):
        cr.arc(cx, cy, r, (i-1)*math.pi/2, i*math.pi/2)
    cr.close_path()


def text(cr, label, x, y, size, right=False):
    layout = PangoCairo.create_layout(cr)
    font = Pango.FontDescription("Inter Semi-Bold")
    font.set_absolute_size(Pango.SCALE*size)
    layout.set_font_description(font)
    layout.set_text(label, -1)
    w, h = layout.get_pixel_size()
    cr.move_to(x-w if right else x, y-h/2)
    PangoCairo.show_layout(cr, layout)


def glyph(cr, kind, level, muted):
    cr.save()
    cr.translate(60, 60)
    cr.set_line_width(2.35)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    if kind == "brightness":
        cr.rotate(level*math.pi/4)
        cr.arc(0, 0, 5.8, 0, math.tau)
        cr.stroke()
        for _ in range(8):
            cr.move_to(0, -10)
            cr.line_to(0, -13)
            cr.rotate(math.pi/4)
        cr.stroke()
    elif kind == "volume":
        cr.move_to(-12, -4)
        for point in ((-7, -4), (-1, -9), (-1, 9), (-7, 4), (-12, 4)):
            cr.line_to(*point)
        cr.close_path()
        cr.stroke()
        if muted:
            cr.move_to(5, -3)
            cr.line_to(11, 3)
            cr.move_to(11, -3)
            cr.line_to(5, 3)
            cr.stroke()
        elif level:
            for radius in (7, 12):
                if radius == 12 and level < .42:
                    break
                cr.arc(0, 0, radius, -.72, .72)
                cr.stroke()
    else:
        box(cr, -4.5, -12, 9, 15, 4.5)
        cr.stroke()
        cr.arc(0, -1.5, 9, 0, math.pi)
        cr.move_to(0, 8)
        cr.line_to(0, 12)
        cr.move_to(-4, 12)
        cr.line_to(4, 12)
        cr.stroke()
        if muted:
            cr.move_to(-11, -11)
            cr.line_to(11, 11)
            cr.stroke()
    cr.restore()


def paint(cr, theme, kind, value, level, muted=False, error=False, phase=0):
    """Draw the card at its resting position. Level is the interpolated fill."""
    colors, r = theme.colors, theme.radius
    accent = colors["danger" if muted or error else ROLES[kind]]
    label = "Unavailable" if error else "Muted" if muted else "…" if value is None else f"{value}%"
    if theme.receiver:
        from receiver import overlay
        return overlay(cr, colors, TITLES[kind], label, kind, 0 if muted or error else level, accent, text)
    fg = colors["surface_fg"]
    for i in range(1, 14):
        box(cr, 20-i, 24-i, 376+2*i, 80+2*i, r+i)
        cr.set_source_rgba(0, 0, 0, .035*(1-i/14))
        cr.fill()
    box(cr, 20, 20, 376, 80, r)
    color(cr, colors["surface"], .985)
    cr.fill_preserve()
    tint = cairo.LinearGradient(20, 20, 396, 100)
    tint.add_color_stop_rgba(0, *accent, .09)
    tint.add_color_stop_rgba(1, *accent, 0)
    cr.set_source(tint)
    cr.fill_preserve()
    cr.set_line_width(1.2)
    color(cr, accent, .38)
    cr.stroke()
    box(cr, 35, 35, 50, 50, r*.75)
    color(cr, accent, .15)
    cr.fill()
    color(cr, accent)
    glyph(cr, kind, level, muted)
    color(cr, fg)
    text(cr, TITLES[kind], 102, 46, 17)
    if kind == "brightness":
        color(cr, fg, .68)
        text(cr, "DP-3", 213, 47, 12)
    color(cr, accent)
    text(cr, label, 374, 46, 18, right=True)
    box(cr, 102, 68, 272, 9, min(r, 4.5))
    color(cr, fg, .14)
    cr.fill_preserve()
    cr.save()
    cr.clip()
    color(cr, accent, .42 if muted else 1)
    if value is None and not error:
        box(cr, 102+206*(.5-.5*math.cos(phase*math.tau)), 68, 66, 9, 4.5)
    elif level > 0 and not error:
        box(cr, 102, 68, level*272, 9, min(r, 4.5))
    cr.fill()
    color(cr, colors["surface"], .65)
    for i in range(1, 4):
        cr.rectangle(101+68*i, 68, 2, 9)
    cr.fill()
    cr.restore()


def monitor(kind):
    display = Gdk.Display.get_default()
    try:
        outputs = json.loads(controls.run("hyprctl", "-j", "monitors", timeout=.4))
        target = next(m for m in outputs if m["focused"])
        if kind == "brightness":
            target = next((m for m in outputs if m["name"] == "DP-3"), target)
        for i in range(display.get_n_monitors()):
            output = display.get_monitor(i)
            rect = output.get_geometry()
            if (rect.x, rect.y) == (target["x"], target["y"]):
                return output
    except (OSError, RuntimeError, ValueError, KeyError, StopIteration, subprocess.SubprocessError):
        pass
    return display.get_monitor(0)


def ease(t):
    return 1-(1-min(1, max(0, t)))**3


class Overlay:
    def __init__(self):
        self.window = win = Gtk.Window(decorated=False)
        win.set_app_paintable(True)
        win.set_visual(win.get_screen().get_rgba_visual())
        win.set_accept_focus(False)
        win.set_size_request(WIDTH, HEIGHT)
        Layer.init_for_window(win)
        Layer.set_namespace(win, "rice-osd")
        Layer.set_layer(win, Layer.Layer.OVERLAY)
        Layer.set_keyboard_mode(win, Layer.KeyboardMode.NONE)
        Layer.set_exclusive_zone(win, 0)
        Layer.set_anchor(win, Layer.Edge.BOTTOM, True)
        Layer.set_margin(win, Layer.Edge.BOTTOM, 48)
        win.connect("map", lambda w: w.input_shape_combine_region(cairo.Region()))
        win.connect("draw", self.draw)
        self.kind = self.value = None
        self.level = self.opacity = 0
        self.frame = self.dismiss = 0
        self.theme = controls.theme()

    def show(self, kind, value, muted=False, error=False, waiting=False):
        now = monotonic()
        visible = self.window.get_visible()
        if not visible or kind != self.kind or now-self.changed > .45:
            self.theme = controls.theme()
            Layer.set_monitor(self.window, monitor(kind))
        self.start = self.level if visible and self.kind == kind else 0
        self.target = min(1, max(0, (value or 0)/100))
        self.kind, self.value = kind, value
        self.muted, self.error = muted, error
        self.changed = now
        self.fading = False
        if self.dismiss:
            GLib.source_remove(self.dismiss)
        self.dismiss = 0 if waiting else GLib.timeout_add(1250, self.fade)
        self.window.get_accessible().set_name(TITLES[kind])
        if not visible:
            self.opacity = 0
            self.window.show_all()
        self.animate()
        self.window.queue_draw()

    def animate(self):
        if not self.frame:
            self.previous = monotonic()
            self.frame = self.window.add_tick_callback(self.tick)

    def fade(self):
        self.dismiss = 0
        self.fading = True
        self.animate()
        return False

    def tick(self, win, clock):
        now = monotonic()
        dt = (now-self.previous)/self.theme.speed
        self.previous = now
        self.level = self.start + (self.target-self.start)*ease((now-self.changed)/(.19*self.theme.speed))
        if self.fading:
            self.opacity = max(0, self.opacity-dt/.19)
            if not self.opacity:
                win.hide()
                self.frame = 0
                return False
        else:
            self.opacity = min(1, self.opacity+dt/.16)
        win.queue_draw()
        # A settled card needs no frames during its hold interval.
        if (not self.fading and self.opacity == 1 and now-self.changed >= .19*self.theme.speed
                and (self.value is not None or self.error)):
            self.frame = 0
            return False
        return True

    def draw(self, win, cr):
        cr.set_operator(cairo.OPERATOR_CLEAR)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        alpha = ease(self.opacity)
        cr.translate(0, 13*(1-alpha))
        cr.push_group()
        paint(cr, self.theme, self.kind, self.value, self.level, self.muted, self.error, monotonic())
        cr.pop_group_to_source()
        cr.paint_with_alpha(alpha)
        return True


class Controller:
    """Keep slow DDC/CI transactions independent from PipeWire and GTK."""
    def __init__(self):
        self.overlay = Overlay()
        self.workers = ThreadPoolExecutor(max_workers=2)
        self.busy = set()
        self.queues = {"audio": [], "display": []}
        self.latest = None
        self.estimate = None

    def adjust(self, _, parameter):
        action = parameter.get_string()
        if action not in controls.ACTIONS:
            return
        self.latest = action.split("-")[0]
        lane = "display" if self.latest == "brightness" else "audio"
        controls.enqueue(self.queues[lane], action)
        if lane == "display":
            if lane not in self.busy:
                self.estimate = controls.last_brightness()
            if action != "brightness":
                self.estimate = controls.predict(self.estimate, "+" if action.endswith("up") else "-")
            self.overlay.show("brightness", self.estimate, waiting=True)
        self.process(lane)

    def process(self, lane):
        if lane in self.busy or not self.queues[lane]:
            return
        self.busy.add(lane)
        kind, steps = self.queues[lane].pop(0)
        job = self.workers.submit(controls.change, kind, steps)
        job.add_done_callback(lambda result: GLib.idle_add(self.finish, lane, kind, result))

    def finish(self, lane, kind, result):
        self.busy.remove(lane)
        try:
            state = result.result()
        except (OSError, RuntimeError, ValueError, IndexError, subprocess.SubprocessError):
            state = None
        if kind == self.latest and (lane == "audio" or not self.queues[lane]):
            if state is None:
                self.overlay.show(kind, None, error=True)
            else:
                self.overlay.show(kind, state.value, muted=not state.active)
        self.process(lane)


def main(command):
    app = Gio.Application(application_id="org.rice.OSD")
    action = Gio.SimpleAction.new("adjust", GLib.VariantType.new("s"))
    app.add_action(action)
    app.register(None)
    if app.get_is_remote():
        if command != "serve":
            app.activate_action("adjust", GLib.Variant("s", command))
            app.get_dbus_connection().flush_sync(None)
        return
    controller = Controller()
    action.connect("activate", controller.adjust)
    if command != "serve":
        app.activate_action("adjust", GLib.Variant("s", command))
    Gtk.main()


if __name__ == "__main__":
    main(sys.argv[1])
