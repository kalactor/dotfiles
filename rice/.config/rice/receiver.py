"""Cairo faceplate and playback animation for the Shortwave desktop."""
from datetime import timedelta
import math
from time import monotonic

import cairo
from gi.repository import Gdk, GdkPixbuf, Gio, GLib
from shortwave import SILENCE, Spectrum

MONO = "JetBrainsMono Nerd Font Bold"
ICONS = "JetBrainsMono Nerd Font Propo"
INK = (.115, .085, .065)
GOLD = (1, .76, .38)


def panel(cr, x, y, w, h, r, top, bottom):
    gradient = cairo.LinearGradient(0, y, 0, y+h)
    gradient.add_color_stop_rgb(0, *top)
    gradient.add_color_stop_rgb(1, *bottom)
    cr.set_source(gradient)
    cr.new_sub_path()
    for i, (cx, cy) in enumerate(((x+w-r, y+r), (x+w-r, y+h-r), (x+r, y+h-r), (x+r, y+r))):
        cr.arc(cx, cy, r, (i-1)*math.pi/2, i*math.pi/2)
    cr.close_path()
    cr.fill()


def meter(cr, x, y, level, label):
    """One backlit stereo meter, in a 170 × 73 design box."""
    cr.save()
    cr.translate(x, y)
    panel(cr, 0, 0, 170, 73, 6, INK, (.33, .23, .16))
    panel(cr, 4, 4, 162, 64, 3, (.82, .54, .25), (1, .89, .65))
    cr.rectangle(4, 4, 162, 64)
    cr.clip()
    cr.select_font_face("DejaVu Sans Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    cr.set_font_size(9)
    for i in range(41):
        angle = (i/40-.5)*1.51
        dx, dy = math.sin(angle), -math.cos(angle)
        cr.set_source_rgb(*((.7, .12, .04) if i >= 32 else INK))
        cr.set_line_width(1.4 if i%5 == 0 else .8)
        inner = 77 if i%5 else 72
        cr.move_to(85+dx*inner, 101+dy*inner)
        cr.line_to(85+dx*81, 101+dy*81)
        cr.stroke()
        if i%5 == 0:
            text = ("−20", "10", "7", "5", "3", "2", "1", "0", "+3")[i//5]
            cr.move_to(85+dx*90-cr.text_extents(text).width/2, 104+dy*90)
            cr.show_text(text)
    cr.set_source_rgb(*INK)
    cr.set_font_size(11)
    cr.move_to(77, 53)
    cr.show_text("VU")
    cr.move_to(13, 61)
    cr.show_text(label)
    angle = (level-.5)*1.51
    cr.set_line_width(1.65)
    cr.move_to(85, 101)
    cr.line_to(85+84*math.sin(angle), 101-84*math.cos(angle))
    cr.stroke()
    cr.restore()


class Receiver:
    def __init__(self, art):
        self.art = art
        self.frame = SILENCE
        self.needles = [0., 0.]
        self.angle = self.speed = self.flipped = 0.
        self.timer = None
        self.cover = self.request = None
        self.url = ""
        self.spectrum = Spectrum(self.levels)

    def bind(self, window, redraw):
        self.redraw = redraw
        window.connect("destroy", lambda *_: self.spectrum.stop())

    def levels(self, frame):
        self.frame = frame

    def update(self, playing, url):
        self.spectrum.set_playing(playing)
        if playing:
            self.animate()
        if url == self.url:
            return
        self.url, self.cover = url, None
        if self.request:
            self.request.cancel()
        if not url or not url.startswith(("file://", "https://")):
            return
        request = self.request = Gio.Cancellable()

        def loaded(source, result):
            try:
                pix = GdkPixbuf.Pixbuf.new_from_stream_finish(result)
                if not request.is_cancelled():
                    self.cover = pix
                    self.redraw("music")
            except GLib.Error:
                pass

        def opened(file, result):
            try:
                stream = file.read_finish(result)
                GdkPixbuf.Pixbuf.new_from_stream_at_scale_async(stream, 120, 120, False, request, loaded)
            except GLib.Error:
                pass  # Some players offer no accessible cover. Keep the printed label.

        Gio.File.new_for_uri(url).read_async(GLib.PRIORITY_DEFAULT, request, opened)

    def flip(self):
        self.flipped = monotonic()
        self.animate()

    def animate(self):
        if not self.timer:
            self.last = monotonic()
            self.timer = GLib.timeout_add(33, self.step)

    def step(self):
        now = monotonic()
        dt, self.last = min(.1, now-self.last), now
        target = float(self.art.track.playing)
        self.speed += (target-self.speed)*(1-math.exp(-dt*6))
        self.angle = (self.angle + self.speed*dt*math.tau*33.333/60) % math.tau
        for i in range(2):
            peak = max(self.frame[12*i:12*i+12])/255
            rate = 17 if peak > self.needles[i] else 5
            self.needles[i] += (peak-self.needles[i])*(1-math.exp(-rate*dt))
        rotating = target or max(self.speed, *self.needles) >= .005
        flipping = now-self.flipped < .45
        if "music" in self.art.items and (rotating or not flipping):
            self.redraw("music")
        if flipping:
            self.redraw("clock")
        if not rotating and not flipping:
            self.timer = None
            return False
        return True

    def panel(self):
        a = self.art
        cr, w, h = a.cr, a.width, a.height
        panel(cr, 0, 0, w, h, 12, (.48,.28,.15), (.19,.10,.06))
        panel(cr, 7, 2, w-14, h-5, 7, a.colors["surface_alt"], a.colors["surface"])
        for x in (17, w-17):
            for y in (12, h-13):
                a.circle(x, y, 3, "muted", .6)
                a.line(x-2, y+1, x+2, y-1, "surface")

    def clock(self, now):
        a, cr = self.art, self.art.cr
        a.circle(34, 28, 4, "accent")
        a.text("SHORTWAVE", 47, 28, 13, "fg", "Inter Heavy", spacing=2.3)
        a.text(now.strftime("%a   %d %b").upper(), 251, 28, 13, "muted", MONO, spacing=1)
        old = (now-timedelta(minutes=1)).strftime("%H%M")
        phase = min(1., (monotonic()-self.flipped)/.4)
        for i, digit in enumerate(now.strftime("%H%M")):
            x = (30, 113, 217, 300)[i]
            panel(cr, x, 50, 78, 99, 6, (.12,.10,.09), (.03,.025,.02))
            cr.save()
            cr.translate(x+39, 99)
            if digit != old[i] and phase < 1:
                cr.scale(1, max(.015, abs(math.cos(phase*math.pi))))
                if phase < .5:
                    digit = old[i]
            panel(cr, -37, -47, 74, 94, 5, (.27,.235,.20), INK)
            cr.set_source_rgb(*GOLD)
            cr.select_font_face("Inter Display", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            cr.set_font_size(81)
            ext = cr.text_extents(digit)
            cr.move_to(-ext.x_bearing-ext.width/2, -ext.y_bearing-ext.height/2)
            cr.show_text(digit)
            cr.restore()
            cr.set_source_rgb(.04,.03,.025)
            cr.rectangle(x, 98, 78, 2.6)
            cr.fill()
        for y in (88, 110):
            a.circle(204, y, 3.5, "accent")
        for j in range(69):
            a.line(34+5*j, 169, 34+5*j, 161 if j%4 == 0 else 165, "muted", 1, .72)
        x = 34 + 340*now.minute/59
        a.line(x, 157, x, 173, "accent", 3)

    def music(self):
        a, cr, t = self.art, self.art.cr, self.art.track
        cr.save()
        cr.translate(89, 68)
        cr.rotate(self.angle)
        cr.set_source_rgb(.045,.04,.038)
        cr.arc(0, 0, 51, 0, math.tau)
        cr.fill()
        for r in range(25, 51, 3):
            cr.set_source_rgba(.85,.82,.75,.23)
            cr.set_line_width(.7)
            cr.arc(0, 0, r, 0, math.tau)
            cr.stroke()
        cr.set_source_rgb(*GOLD)
        cr.arc(0, 0, 23, 0, math.tau)
        cr.fill()
        if self.cover:
            cr.arc(0, 0, 23, 0, math.tau)
            cr.clip()
            cr.scale(46/120, 46/120)
            Gdk.cairo_set_source_pixbuf(cr, self.cover, -60, -60)
            cr.paint()
        else:
            cr.set_source_rgb(*INK)
            for i, height in enumerate((3, 6, 10, 5, 7, 4, 2)):
                cr.rectangle(-10+3*i, -8-height/2, 2, height)
            cr.rectangle(-9, 9, 18, 1.5)
            cr.rectangle(-6, 13, 12, 1)
            cr.fill()
        cr.restore()
        a.circle(89, 68, 3, "surface")
        if t.progress:
            cr.arc(89, 68, 53, -math.pi/2, math.tau*(t.progress-.25))
            a.color("accent")
            cr.set_line_width(2)
            cr.stroke()
        a.text(t.title or "Phono", 161, 34, 19, "fg", "Inter SemiBold", 216)
        a.text(t.artist or ("Stereo" if t.playing else "Paused" if t.title else "Standby"),
               161, 58, 14, "muted", MONO, 216)
        ox, oy, _, _ = a.items["music"]
        for (x, y), glyph in zip(a.buttons.values(), ("󰒮", "󰏤" if t.playing else "󰐊", "󰒭")):
            a.circle(x-ox, y-oy, 17, "accent", .14)
            a.text(glyph, x-ox, y-oy, 20, "accent" if t.title else "muted", ICONS, center=True)
        for i, label in enumerate("LR"):
            meter(cr, 28+182*i, 130, self.needles[i], label)
        for i, bin_value in enumerate(self.frame):
            x = 31+15*i
            a.line(x, 215, x, 213-9*bin_value/255, "accent_alt", 9, .85 if bin_value else .30)


def overlay(cr, colors, title, label, kind, level, accent, text):
    """Render the interpolated control setting, independent of music playback."""

    panel(cr, 15, 10, 386, 100, 12, (.53,.33,.18), (.23,.11,.06))
    panel(cr, 21, 12, 374, 94, 7, colors["surface_alt"], colors["surface"])
    cr.set_source_rgb(*colors["surface_fg"])
    text(cr, title.upper(), 41 if kind == "brightness" else 221, 38, 14)
    cr.set_source_rgb(*accent)
    if kind != "brightness":
        text(cr, label, 220, 72, 22)
        meter(cr, 34, 23, level, "M" if kind == "mic" else "V")
        return
    text(cr, label, 372, 38, 17, right=True)
    panel(cr, 38, 55, 340, 38, 4, INK, (.07, .055, .04))
    cr.set_source_rgb(*GOLD)
    for j in range(41):
        x = 52 + j*7.8
        cr.rectangle(x, 62, 1.2, 18 if j%5 == 0 else 9)
    cr.fill()
    cr.set_source_rgb(1, .41, .14)
    cr.rectangle(50+312*level, 58, 4, 32)
    cr.fill()
