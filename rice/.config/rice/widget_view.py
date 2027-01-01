"""A primary-display GTK layer below application windows."""
from dataclasses import dataclass
from datetime import datetime
import math
import re
import runpy
import shutil
import subprocess
import threading

import cairo
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
gi.require_version("PangoCairo", "1.0")
gi.require_version("Playerctl", "2.0")
from gi.repository import Gdk, GLib, Gtk, GtkLayerShell as Layer, Pango, PangoCairo, Playerctl

import widget_data as data

FONTS = {"warm": "Noto Serif", "ink": "Noto Serif", "technical": "JetBrainsMono Nerd Font",
         "racing": "Inter Display Heavy Italic", "gallery": "Inter Display Black",
         "ticket": "JetBrainsMono Nerd Font Bold"}
ICONS = "JetBrainsMono Nerd Font"
HEIGHTS = {"clock": 174, "weather": 94, "music": 98, "system": 106}
CONTROLS = (("previous", "󰒮"), ("play_pause", "󰐊"), ("next", "󰒭"))
TAU = math.tau


@dataclass(frozen=True)
class Track:
    title: str = ""
    artist: str = ""
    playing: bool = False
    progress: float = 0


def style(slug):
    profiles = data.load(data.ROOT.parent / "waybar/layouts.json").get("profiles", {})
    if slug == "night-riviera":
        return "ticket"
    return next((name for name, themes in profiles.items() if slug in themes), "nature")


def layout(position, items, heights=HEIGHTS):
    """Return each section's x, y, width and height in design pixels."""
    x, y = 0, 0
    result = {}
    for item in items:
        if position == "lunar":
            w = {"weather": 218, "music": 316, "system": 255}[item]
            result[item] = (x, 0, w, 118)
            x += w
        else:
            result[item] = (0, y, 408, heights[item])
            y += heights[item]
    return result


def placement(width, height, position, w, h):
    scale = min(width/1920, height/1080)
    if position == "lunar":
        return scale, (width-1920*scale)/2 + 178*scale, (height-1080*scale)/2 + 899*scale
    scale = min(1.45, max(.86, scale), width/(w+48), height/(h+160))
    margin = 88*scale
    x = min(margin, (width-w*scale)/2)
    y = 122*scale if position[0] == "t" else height-h*scale-margin
    return scale, x if position[1] == "l" else width-w*scale-x, y


class Artwork:
    def __init__(self, slug, mode, items, palette, radius):
        self.slug = slug
        self.style = style(slug)
        self.position = data.POSITIONS.get(slug, ("tl", "tl"))[mode == "light"]
        self.strip = self.position == "lunar"
        self.receiver = None
        heights = HEIGHTS
        if slug == "shortwave":
            from receiver import Receiver
            self.receiver = Receiver(self)
            heights = dict(HEIGHTS, music=224, clock=184)
        self.items = layout(self.position, items, heights)
        self.width = max(x+w for x, _, w, _ in self.items.values())
        self.height = max(y+h for _, y, _, h in self.items.values())
        self.radius = min(30, radius*1.5)
        self.colors = {k: tuple(i/255 for i in bytes.fromhex(v[1:])) for k, v in palette.items()
                       if re.fullmatch(r"#[0-9a-fA-F]{6}", v)}
        self.colors["fg"] = self.colors["foreground" if self.strip else "surface_fg"]
        self.name = data.title(slug)
        self.weather = data.Weather("󰖐", "…", "Checking weather", "")
        self.track = Track()
        self.stats = (None, None, None)
        self.buttons = {}
        if "music" in self.items:
            x, y, w, h = self.items["music"]
            for i, (action, _) in enumerate(CONTROLS):
                cx = x + (w/2 + (i-1)*48 if self.strip else w-104+i*33)
                self.buttons[action] = (cx, y+(87 if self.strip else h/2))
                if self.receiver:
                    self.buttons[action] = (x+202+i*54, y+94)

    def color(self, role, alpha=1):
        self.cr.set_source_rgba(*self.colors[role], alpha)

    def text(self, value, x, y, size, role="fg", font="Inter Medium", width=None, center=False, spacing=0):
        layout = PangoCairo.create_layout(self.cr)
        desc = Pango.FontDescription(font)
        desc.set_absolute_size(int(Pango.SCALE*size))
        layout.set_font_description(desc)
        layout.set_single_paragraph_mode(True)
        layout.set_text(str(value), -1)
        if spacing:
            attrs = Pango.AttrList()
            attrs.insert(Pango.attr_letter_spacing_new(int(spacing*Pango.SCALE)))
            layout.set_attributes(attrs)
        if width:
            layout.set_width(int(Pango.SCALE*width))
            layout.set_ellipsize(Pango.EllipsizeMode.END)
        w, h = layout.get_pixel_size()
        self.color(role)
        self.cr.move_to(x-w/2 if center else x, y-h/2)
        PangoCairo.show_layout(self.cr, layout)

    def line(self, x, y, x2, y2, role, thickness=1, alpha=1):
        self.cr.set_line_width(thickness)
        self.cr.move_to(x, y)
        self.cr.line_to(x2, y2)
        self.color(role, alpha)
        self.cr.stroke()

    def circle(self, x, y, r, role, alpha=1, stroke=0):
        self.color(role, alpha)
        self.cr.arc(x, y, r, 0, TAU)
        if stroke:
            self.cr.set_line_width(stroke)
            self.cr.stroke()
        else:
            self.cr.fill()

    def card(self):
        cr, w, h, r = self.cr, self.width, self.height, self.radius
        if self.strip:
            self.line(0, .5, w, .5, "fg", alpha=.32)
            return
        for i, (x, y) in enumerate(((w-r-1, r+1), (w-r-1, h-r-1), (r+1, h-r-1), (r+1, r+1))):
            cr.arc(x, y, r, (i-1)*TAU/4, i*TAU/4)
        cr.close_path()
        self.color("surface", .952)
        cr.fill_preserve()
        self.color("accent", .5)
        cr.set_line_width(1.6)
        cr.stroke()
        if self.style == "technical":
            for x in range(12, w, 18):
                for y in range(12, h, 18):
                    self.circle(x, y, .8, "accent", .16)
        elif self.style == "racing":
            for i in range(3):
                self.line(28+10*i, 3, 39+10*i, 3, ("accent","accent_alt","fg")[i], 4)
        elif self.style == "ticket":
            for y in range(12, h-10, 13):
                self.line(10, y, 10, y+6, "accent", 1, .55)
                self.line(w-10, y, w-10, y+6, "accent", 1, .55)

    def dial(self, now):
        cr = self.cr
        cr.save()
        cr.translate(332, 88)
        if self.style == "racing":
            # Minute gauge with a mark at each five-minute interval.
            for i in range(61):
                angle = math.radians(138 + 4.4*i)
                dx, dy = math.cos(angle), math.sin(angle)
                r = 34 if i%5 == 0 else 39
                self.line(r*dx, r*dy, 46*dx, 46*dy, "accent", 2.3, 1 if i <= now.minute else .22)
            self.text(now.strftime("%M"), 0, -1, 31, "fg", FONTS["racing"], center=True)
            self.text("MIN", 0, 25, 11, "accent", "Inter Bold", center=True, spacing=2)
            cr.restore()
            return
        if self.style == "ticket":
            cr.rectangle(-42, -40, 84, 80)
            self.color("accent")
            cr.fill()
            self.text(now.strftime("%a").upper(), 0, -22, 14, "accent_fg", "Inter Bold", center=True, spacing=2)
            self.line(-42, -7, 42, -7, "surface", 1, .65)
            self.text(now.strftime("%d"), 0, 15, 36, "accent_fg", FONTS["ticket"], center=True)
            cr.restore()
            return
        if self.style == "gallery":
            cr.rectangle(-44, -44, 88, 88)
            self.color("accent_alt", .19)
            cr.fill()
        if self.style in ("ink", "nature"):
            self.circle(10, -14, 20, "accent", .38)
            for i, role in enumerate(("accent_alt", "accent")):
                cr.move_to(-45, 22)
                cr.curve_to(-8, -24+32*i, 8, 27-42*i, 45, 4+16*i)
                cr.line_to(45, 26)
                cr.line_to(-45, 26)
                cr.close_path()
                self.color(role, .44 if i == 0 else .85)
                cr.fill()
            for y, width in ((31, 31), (36, 16), (41, 6)):
                self.line(-width, y, width, y, "accent_alt", 1.5)
            cr.restore()
            return
        self.circle(0, 0, 43, "accent", .12)
        for i in range(60):
            if self.style == "warm" and i%5:
                continue
            a = TAU*i/60
            t = 33 if i%5 == 0 else 39
            self.line(t*math.sin(a), -t*math.cos(a), 41*math.sin(a), -41*math.cos(a),
                      "accent" if i%5 == 0 else "muted", 2 if i%5 == 0 else 1)
        for angle, length, weight, role in (((now.hour+now.minute/60)/12, 21, 4, "fg"),
                                             (now.minute/60, 30, 2.5, "accent")):
            self.line(0, 0, length*math.sin(angle*TAU), -length*math.cos(angle*TAU), role, weight)
        self.circle(0, 0, 4, "accent")
        cr.restore()

    def clock(self, now, w, h):
        font = FONTS.get(self.style, "Inter Display Light")
        size = 68 if self.style in ("technical", "ticket") else 78
        self.text(self.name.upper(), 28, 32, 13, "accent", "Inter Bold", width=262, spacing=2.6)
        self.text(now.strftime("%H:%M"), 24, 86, size, "fg", font, spacing=-2)
        self.text(now.strftime("%A, %d %B"), 28, 144, 17, "fg", "Inter Medium", width=345)
        self.dial(now)

    def conditions(self, w, h):
        state = self.weather
        x, y = (0, 41) if self.strip else (26, h/2)
        self.text(state.icon, x+20, y, 37, "accent", ICONS, center=True)
        self.text(state.temp, x+54, y, 33, "fg", "Inter Display SemiBold")
        if self.strip:
            self.text(state.condition, x, 88, 17, width=w-18)
        else:
            self.text(state.condition, 179, 35 if state.detail else 47, 17, "fg", "Inter SemiBold", w-200)
            self.text(state.detail, 179, 61, 14, "muted", width=w-200)

    def music(self, w, h):
        t = self.track
        x, y = (50, 41) if self.strip else (50, 48)
        self.circle(x, y, 22, "accent_alt", .17)
        for r in (14, 19):
            self.circle(x, y, r, "accent_alt", .44, 1)
        self.circle(x, y, 7, "accent")
        self.circle(x, y, 2, "surface")
        if t.progress > 0:
            self.cr.arc(x, y, 23, -TAU/4, TAU*(t.progress-.25))
            self.color("accent")
            self.cr.set_line_width(2.5)
            self.cr.stroke()
        tw = w-100 if self.strip else w-210
        self.text(t.title or "Music", x+36, y-12, 17, "fg", "Inter SemiBold", tw)
        self.text(t.artist or ("Playing" if t.playing else "Paused" if t.title else "Nothing playing"),
                  x+36, y+13, 14, "muted", width=tw)
        if not t.title:
            cx, cy = (w/2, 87) if self.strip else (w-71, y)
            for i, height in enumerate((2, 4, 7, 4, 9, 12, 6, 3, 7, 4, 2)):
                bx = cx+(i-5)*6
                self.line(bx, cy-height, bx, cy+height, "accent_alt", 3, .66)
            return
        ox, oy, _, _ = self.items["music"]
        for action, glyph in CONTROLS:
            bx, by = self.buttons[action]
            if action == "play_pause":
                self.circle(bx-ox, by-oy, 15, "accent", .19)
                if t.playing:
                    glyph = "󰏤"
            self.text(glyph, bx-ox, by-oy, 21, "accent", ICONS, center=True)

    def system(self, w, h):
        left = 22 if self.strip else 28
        width = (w-left-(0 if self.strip else 16))/3
        for n, (name, value) in enumerate(zip(("CPU","RAM","Disk"), self.stats)):
            x = left+n*width
            role = "danger" if (value or 0) >= 90 else ("accent", "accent_alt", "accent")[n]
            self.text(name.upper(), x, h/2-25, 12, "muted", "Inter Bold", spacing=1.3)
            self.text("—" if value is None else f"{value}%", x, h/2+2, 24,
                      "fg", "Inter Display SemiBold")
            self.line(x, h/2+24, x+width-18, h/2+24, role, 4, .22)
            if value:
                self.line(x, h/2+24, x+(width-18)*value/100, h/2+24, role, 4)

    def draw(self, cr, now):
        self.cr = cr
        cr.save()
        if self.receiver:
            self.receiver.panel()
        else:
            self.card()
        _, top, _, bottom = cr.clip_extents()
        for key, (x, y, w, h) in self.items.items():
            if y+h <= top or y >= bottom:
                continue
            cr.save()
            cr.translate(x, y)
            if y:
                self.line(26, .5, w-26, .5, "fg", alpha=.16)
            if x:
                self.line(.5, 23, .5, h-8, "fg", alpha=.25)
            if self.receiver and key == "clock":
                self.receiver.clock(now)
            elif self.receiver and key == "music":
                self.receiver.music()
            elif key == "clock":
                self.clock(now, w, h)
            elif key == "weather":
                self.conditions(w, h)
            elif key == "music":
                self.music(w, h)
            else:
                self.system(w, h)
            cr.restore()
        cr.restore()
        self.cr = None


class Desktop:
    def __init__(self, art):
        self.art = art
        self.player = None
        self.window = win = Gtk.Window(decorated=False)
        win.set_app_paintable(True)
        win.set_visual(win.get_screen().get_rgba_visual())
        win.set_accept_focus(False)
        Layer.init_for_window(win)
        Layer.set_namespace(win, "rice-widgets")
        Layer.set_layer(win, Layer.Layer.BOTTOM)
        Layer.set_keyboard_mode(win, Layer.KeyboardMode.NONE)
        Layer.set_exclusive_zone(win, -1)
        for edge in (Layer.Edge.TOP, Layer.Edge.LEFT):
            Layer.set_anchor(win, edge, True)
        win.connect("map", self.inputs)
        win.connect("draw", self.draw)
        win.connect("destroy", lambda *_: Gtk.main_quit())
        win.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        win.connect("button-press-event", self.pressed)
        win.get_screen().connect("monitors-changed", self.position)
        self.position()
        if art.receiver:
            art.receiver.bind(win, self.redraw_section)
        if "music" in art.items:
            self.manager = Playerctl.PlayerManager()
            self.manager.connect("name-appeared", self.attach)
            self.manager.connect("player-vanished", self.refresh_track)
            for name in self.manager.props.player_names:
                self.attach(self.manager, name)
        if "system" in art.items:
            self.meters = runpy.run_path(str(data.ROOT.parents[1]/".local/bin/rice-memory"))
            self.prev = self.meters["cpu_times"]()
        if "weather" in art.items:
            self.get_weather()
        win.show_all()
        self.tick()
        if art.receiver and "clock" in art.items:
            self.minute(initial=True)

    def redraw_section(self, key):
        x, y, w, h = self.art.items[key]
        s = self.scale
        self.window.queue_draw_area(int(x*s), int(y*s), math.ceil(w*s)+1, math.ceil(h*s)+1)

    def minute(self, initial=False):
        if not initial:
            self.art.receiver.flip()
        now = datetime.now()
        GLib.timeout_add(60000 - (now.second*1000 + now.microsecond//1000), self.minute)
        return False

    def position(self, *_):
        monitor = self.window.get_display().get_monitor_at_point(0, 0)
        if not monitor:
            return
        Layer.set_monitor(self.window, monitor)
        geo = monitor.get_geometry()
        a = self.art
        self.scale, x, y = placement(geo.width, geo.height, a.position, a.width, a.height)
        self.window.set_size_request(math.ceil(a.width*self.scale), math.ceil(a.height*self.scale))
        Layer.set_margin(self.window, Layer.Edge.LEFT, round(x))
        Layer.set_margin(self.window, Layer.Edge.TOP, round(y))
        if self.window.get_mapped():
            self.inputs(self.window)

    def inputs(self, window):
        region = cairo.Region()
        if self.player:
            s = self.scale
            for x, y in self.art.buttons.values():
                region.union(cairo.RectangleInt(round((x-16)*s), round((y-16)*s), round(32*s), round(32*s)))
        window.input_shape_combine_region(region)

    def pressed(self, _, event):
        if self.player and event.button == 1:
            for action, (x, y) in self.art.buttons.items():
                if abs(event.x/self.scale-x) <= 16 and abs(event.y/self.scale-y) <= 16:
                    try:
                        getattr(self.player, action)()
                    except GLib.Error:
                        self.refresh_track()
                    break

    def draw(self, _, cr):
        cr.set_operator(cairo.OPERATOR_CLEAR)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        cr.scale(self.scale, self.scale)
        self.art.draw(cr, datetime.now())
        return True

    def tick(self):
        if "system" in self.art.items:
            now = self.meters["cpu_times"]()
            total = now[0]-self.prev[0]
            cpu = round(100*(1-(now[1]-self.prev[1])/total)) if total > 0 else None
            self.prev = now
            ram = self.meters["analyze"](self.meters["read_meminfo"]())["percent"]
            disk = shutil.disk_usage("/")
            self.art.stats = cpu, ram, round(100*disk.used/disk.total)
        if self.player and self.art.track.playing:
            self.refresh_track()
        self.window.queue_draw()
        if "system" in self.art.items or "music" in self.art.items:
            GLib.timeout_add_seconds(3, self.tick)
        elif "clock" in self.art.items and not self.art.receiver:
            GLib.timeout_add_seconds(60-datetime.now().second, self.tick)
        return False

    def attach(self, manager, name):
        try:
            player = Playerctl.Player.new_from_name(name)
        except GLib.Error:
            return
        for signal in ("metadata", "playback-status", "seeked"):
            player.connect(signal, self.refresh_track)
        manager.manage_player(player)
        self.refresh_track()

    def refresh_track(self, *_):
        players = self.manager.props.players
        active = next((p for p in players if p.props.playback_status == Playerctl.PlaybackStatus.PLAYING),
                      next((p for p in players if p.props.playback_status == Playerctl.PlaybackStatus.PAUSED), None))
        track = Track()
        cover = ""
        if active:
            try:
                playing = active.props.playback_status == Playerctl.PlaybackStatus.PLAYING
                metadata = active.props.metadata.unpack()
                length = metadata.get("mpris:length", 0)
                cover = metadata.get("mpris:artUrl", "")
                progress = active.get_position()/length if length else 0
                track = Track(active.get_title() or active.props.player_name, active.get_artist() or "",
                              playing, min(1, max(0, progress)))
            except (GLib.Error, AttributeError, TypeError):
                active = None
        self.art.track = track
        if self.art.receiver:
            self.art.receiver.update(track.playing, cover)
        self.player = active
        if self.window.get_mapped():
            self.inputs(self.window)
        self.window.queue_draw()

    def get_weather(self):
        def update(weather, retry):
            self.art.weather = weather
            self.window.queue_draw()
            # Atmosphere only reads the shared forecast here. Its timer owns network I/O.
            delay = 60 if self.art.slug == "atmosphere" else (180 if retry else 900)
            GLib.timeout_add_seconds(delay, self.get_weather)

        def request():
            result = data.Weather("󰖪", "—", "Weather offline", "Retrying soon")
            retry = True
            try:
                payload, retry = data.weather()
                if payload:
                    result = data.parse_weather(payload)
                    if retry:
                        result = data.Weather(result.icon, result.temp, result.condition + " · cached", "Last reading")
            except (ValueError, KeyError, IndexError, OSError, subprocess.SubprocessError):
                pass
            GLib.idle_add(update, result, retry)

        threading.Thread(target=request, daemon=True).start()
        return False


def main():
    slug = data.theme()
    _, items = data.layers(slug, data.load(data.STATE))
    if not items:
        return
    colors = dict(re.findall(r"^(\w+)=(#[0-9a-fA-F]{6})$", data.read(data.CACHE/"colors.env"), re.M))
    look = dict(line.split("=", 1) for line in data.read(data.CACHE/"look.env").splitlines() if "=" in line)
    art = Artwork(slug, data.read(data.CACHE/"theme-mode"), items, colors, int(look.get("rounding", 12)))
    Desktop(art)
    Gtk.main()


if __name__ == "__main__":
    main()
