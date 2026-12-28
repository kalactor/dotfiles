"""Perilune desktop, Waybar readout and lunar calendar. All times are local."""

import calendar
from datetime import datetime
import json
from math import cos, pi, radians, sin, tau
from pathlib import Path
import sys
import time

PHASES = ("New moon", "Waxing crescent", "First quarter", "Waxing gibbous",
          "Full moon", "Waning gibbous", "Last quarter", "Waning crescent")
CACHE = Path.home() / ".cache/rice"


def phase(timestamp):
    """Approximate elongation in turns, using the main lunar perturbations.

    The epoch is J2000.0. This is a visual aid, not an eclipse predictor.
    """
    days = (timestamp - 946728000) / 86400
    elongation = radians(297.8502 + 12.19074912 * days)
    sun = radians(357.5291 + 0.98560028 * days)
    moon = radians(134.9634 + 13.06499295 * days)
    correction = (6.289 * sin(moon) - 2.100 * sin(sun)
                  + 1.274 * sin(2 * elongation - moon)
                  + 0.658 * sin(2 * elongation) + 0.214 * sin(2 * moon)
                  + 0.110 * sin(elongation))
    return ((elongation + radians(correction)) / tau) % 1


def describe(turn):
    return PHASES[int(turn * 8 + .5) % 8], round(50 * (1 - cos(turn * tau)))


def badge():
    turn = phase(time.time())
    label, percent = describe(turn)
    icon = "○" if percent < 3 else "●" if percent > 97 else "◑" if turn < .5 else "◐"
    print(json.dumps({"text": f"{icon}  {percent}%",
                      "tooltip": f"{label} · ≈ {percent}% illuminated\nOpen lunar calendar"}))


def ink(cr, color, alpha=1):
    cr.set_source_rgba(*(int(color[i:i+2], 16) / 255 for i in [1, 3, 5]), alpha)


def text(cr, value, x, y, size, color, font="Inter Display Medium", spacing=0, align=0):
    from gi.repository import Pango, PangoCairo

    layout = PangoCairo.create_layout(cr)
    desc = Pango.FontDescription(font)
    desc.set_absolute_size(int(size * Pango.SCALE))
    layout.set_font_description(desc)
    layout.set_text(value, -1)
    if spacing:
        attrs = Pango.AttrList()
        attrs.insert(Pango.attr_letter_spacing_new(int(spacing * Pango.SCALE)))
        layout.set_attributes(attrs)
    width, height = layout.get_pixel_size()
    ink(cr, color)
    cr.move_to(x - width * align, y - height / 2)
    PangoCairo.show_layout(cr, layout)


def disc(cr, x, y, r, color, alpha=1, stroke=0):
    ink(cr, color, alpha)
    cr.arc(x, y, r, 0, tau)
    if stroke:
        cr.set_line_width(stroke)
        cr.stroke()
    else:
        cr.fill()


def lunar_disc(cr, x, y, radius, turn, color):
    disc(cr, x, y, radius, color, .15)
    cr.save()
    cr.translate(x, y)
    cr.scale(radius if turn <= .5 else -radius, radius)
    cr.arc(0, 0, 1, -pi/2, pi/2)
    # A lit hemisphere projects to an elliptical terminator.
    for i in range(41):
        a = pi/2 - pi * i / 40
        cr.line_to(cos(a) * cos(tau * turn), sin(a))
    ink(cr, color)
    cr.fill()
    cr.restore()
    disc(cr, x, y, radius, color, .72, .9)


def clock(cr, now, palette):
    fg, accent, muted = (palette[k] for k in ("foreground", "accent", "muted"))
    cr.translate(178, 346)
    # The small mark follows the same inclination as the print's orbit.
    cr.save()
    cr.translate(20, 12)
    cr.rotate(-.49)
    disc(cr, 0, 0, 12.5, fg)
    cr.scale(1, .26)
    disc(cr, 0, 0, 23, accent, 1, 2.5)
    cr.restore()
    text(cr, "PERILUNE", 60, 12, 16, fg, "Inter Bold", 6)
    text(cr, now.strftime("%A   /   %d %B %Y").upper(), 2, 235, 16, fg, "Inter SemiBold", 2)
    for value, x in [(now.strftime("%H"), 92), (now.strftime("%M"), 325)]:
        text(cr, value, x, 124, 166, fg, "Inter Display Light", -6, .5)
    for y in (105, 154):
        disc(cr, 208, y, 7.5, accent)
    ink(cr, fg, .3)
    cr.set_line_width(1)
    cr.move_to(2, 290.5)
    cr.line_to(424, 290.5)
    cr.stroke()
    turn = phase(now.timestamp())
    label, percent = describe(turn)
    lunar_disc(cr, 28, 346, 25, turn, accent)
    text(cr, label, 75, 331, 23, fg, "Inter Display SemiBold")
    text(cr, f"{percent}% ILLUMINATED", 76, 362, 13, muted, "Inter SemiBold", 1.45)
    # A synodic cycle, with today's position marked between new moons.
    for i in range(31):
        h = 16 if i % 5 == 0 else 6
        ink(cr, fg, .5)
        cr.move_to(289 + i * 4.5, 347 - h / 2)
        cr.rel_line_to(0, h)
        cr.stroke()
    disc(cr, 289 + turn * 135, 328, 4, accent)


def almanac(cr, now, palette, offset):
    fg, accent, muted = (palette[k] for k in ("foreground", "accent", "muted"))
    year, m = divmod(now.year * 12 + now.month - 1 + offset, 12)
    month = m + 1
    text(cr, datetime(year, month, 1).strftime("%B %Y"), 34, 41, 28, fg, "Inter Display SemiBold")
    text(cr, "PERILUNE", 526, 42, 12, accent, "Inter Bold", 3, 1)
    for i, name in enumerate(calendar.day_abbr):
        text(cr, name.upper(), 64 + i * 72, 96, 12, muted, "Inter SemiBold", 1, .5)
    for row, week in enumerate(calendar.monthcalendar(year, month)):
        for col, day in enumerate(week):
            if not day:
                continue
            today = (year, month, day) == (now.year, now.month, now.day)
            x, y = 64 + 72 * col, 143 + row * 64
            turn = phase(datetime(year, month, day, 12).timestamp())
            if today:
                disc(cr, x, y + 9, 30, accent, .12)
                disc(cr, x, y + 9, 30, accent, 1, 1.4)
            color = accent if today else fg
            lunar_disc(cr, x, y, 10.5, turn, color)
            text(cr, str(day), x, y + 26, 13, color, "Inter SemiBold", align=.5)
    text(cr, "←  →   Month      ·      Home   Today      ·      Esc   Close",
         280, 529, 14, muted, align=.5)


def window(is_calendar):
    import cairo
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    gi.require_version("GtkLayerShell", "0.1")
    gi.require_version("PangoCairo", "1.0")
    from gi.repository import Gdk, GLib, Gtk, GtkLayerShell as Layer

    palette = dict(line.split("=", 1) for line in (CACHE / "colors.env").read_text().splitlines()
                   if "=" in line and not line.startswith("#"))
    win = Gtk.Window(title="Perilune", decorated=False)
    win.set_app_paintable(True)
    win.set_visual(win.get_screen().get_rgba_visual())
    Layer.init_for_window(win)
    Layer.set_namespace(win, "perilune-calendar" if is_calendar else "perilune-clock")
    Layer.set_layer(win, Layer.Layer.OVERLAY if is_calendar else Layer.Layer.BOTTOM)
    Layer.set_exclusive_zone(win, -1)
    for edge in (Layer.Edge.TOP, Layer.Edge.BOTTOM, Layer.Edge.LEFT, Layer.Edge.RIGHT):
        Layer.set_anchor(win, edge, True)
    offset = 0

    def draw(widget, cr):
        w, h = widget.get_allocated_width(), widget.get_allocated_height()
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, .35 if is_calendar else 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        cr.translate(w/2, h/2)
        if is_calendar:
            scale = min(1, (w-20)/560, (h-20)/570)
            cr.scale(scale, scale)
            cr.translate(-280, -285)
            ink(cr, palette["surface"])
            for i, (x, y) in enumerate([(540, 20), (540, 550), (20, 550), (20, 20)]):
                cr.arc(x, y, 20, (i-1)*pi/2, i*pi/2)
            cr.fill()
            almanac(cr, datetime.now(), palette, offset)
        else:
            scale = min(w/1920, h/1080)
            cr.scale(scale, scale)
            cr.translate(-960, -540)
            clock(cr, datetime.now(), palette)
        return True

    def key(_, event):
        nonlocal offset
        if event.keyval == Gdk.KEY_Escape:
            win.destroy()
        elif event.keyval in (Gdk.KEY_Left, Gdk.KEY_Right):
            offset = max(-1200, min(1200, offset + (1 if event.keyval == Gdk.KEY_Right else -1)))
        elif event.keyval == Gdk.KEY_Home:
            offset = 0
        win.queue_draw()
        return True

    def tick():
        win.queue_draw()
        GLib.timeout_add(int(60000 - time.time() * 1000 % 60000) + 25, tick)
        return False

    if is_calendar:
        Layer.set_keyboard_mode(win, Layer.KeyboardMode.EXCLUSIVE)
        win.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        win.connect("button-press-event", lambda *_: win.destroy())
        win.connect("key-press-event", key)
    else:
        # monitors.lua anchors the primary output at the origin.
        display = win.get_display()
        Layer.set_monitor(win, display.get_monitor_at_point(0, 0))
        Layer.set_keyboard_mode(win, Layer.KeyboardMode.NONE)
        win.connect("realize", lambda w: w.input_shape_combine_region(cairo.Region()))
        tick()
    win.connect("draw", draw)
    win.connect("destroy", lambda *_: Gtk.main_quit())
    win.show_all()
    Gtk.main()


if __name__ == "__main__":
    if sys.argv[1:] == ["badge"]:
        badge()
    elif sys.argv[1:] == ["lock"]:
        label, percent = describe(phase(time.time()))
        print(f"{label}  ·  {percent}% illuminated")
    else:
        window(sys.argv[1:] == ["calendar"])
