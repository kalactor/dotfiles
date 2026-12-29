"""A regular GTK window for the Rice desktop, sharing the keyboard helpers."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from functools import lru_cache
import json
from math import pi
from pathlib import Path
import re
import subprocess
import sys

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_foreign("cairo")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk, Pango

import control_data as data
from control_data import ROOT, CACHE, BIN, read
import quick_controls as quick
import widget_data
from theme_picker import wallpaper

V = Gtk.Orientation.VERTICAL
CENTER = Gtk.Align.CENTER
PAGES = {
    "themes": ("Themes", "applications-graphics"),
    "wallpapers": ("Wallpapers", "image-x-generic"),
    "layouts": ("Bar & menus", "view-grid"),
    "windows": ("Windows", "view-dual"),
    "widgets": ("Widgets", "view-app-grid"),
    "terminal": ("Terminal", "utilities-terminal"),
    "hardware": ("Sound & display", "audio-volume-high"),
    "system": ("System", "preferences-system"),
    "shortcuts": ("Shortcuts", "input-keyboard"),
    "health": ("Diagnostics", "dialog-information"),
}
WORKERS = ThreadPoolExecutor(5)
ART = ThreadPoolExecutor(3)


def col(gap=0, name="box"):
    return Gtk.Box(orientation=V, spacing=gap, name=name)


def row(gap=0, name="box"):
    return Gtk.Box(spacing=gap, name=name)


def expand(container, child):
    container.pack_start(child, True, True, 0)
    return child


def label(text, name="copy", shrink=False):
    w = Gtk.Label(label=text, xalign=0, name=name)
    if shrink:
        w.set_ellipsize(Pango.EllipsizeMode.END)
        w.set_width_chars(1)
        w.set_max_width_chars(1)
    return w


def icon(symbol, size=18):
    img = Gtk.Image.new_from_icon_name(symbol + "-symbolic", Gtk.IconSize.BUTTON)
    img.set_pixel_size(size)
    return img


def button(content, action, name="action", tip=None):
    w = Gtk.Button(name=name)
    if isinstance(content, str):
        caption = label(content, "buttontext")
        caption.set_xalign(0.5)
        w.add(caption)
    else:
        w.add(content)
    if tip:
        w.set_tooltip_text(tip)
    if tip or isinstance(content, str):
        w.get_accessible().set_name(tip or content)
    w.connect("clicked", lambda *_: action())
    return w


def style(w, cls, active):
    context = w.get_style_context()
    (context.add_class if active else context.remove_class)(cls)


def line(title, detail=None, control=None, symbol=None):
    box = row(14, "line")
    if symbol:
        box.add(icon(symbol, 21))
    copy = expand(box, col(4))
    copy.add(label(title, "item", True))
    if detail:
        hint = label(detail, "hint", True)
        hint.set_tooltip_text(detail)
        copy.add(hint)
    if control:
        control.set_valign(CENTER)
        box.add(control)
    return box


def combo(choices, current, changed):
    w = Gtk.ComboBoxText()
    for key, title in choices.items():
        w.append(key, title)
    w.set_active_id(current)
    w.connect("changed", lambda item: changed(item.get_active_id()))
    return w


def toggle(active, changed):
    w = Gtk.Switch(active=active, valign=CENTER)
    w.connect("notify::active", lambda *_: changed(w.get_active()))
    return w


def async_result(pool, work, done):
    def finish(future):
        if future.cancelled():
            return
        error = future.exception()
        GLib.idle_add(done, None if error else future.result(), error)
    job = pool.submit(work)
    job.add_done_callback(finish)
    return job


@lru_cache(maxsize=60)
def thumbnail(path, width, stamp):
    return GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), width, -1, True)


def rounded(cr, w, h, radius):
    r = min(radius, w/2, h/2)
    for i, (x, y) in enumerate(((w-r, r), (w-r, h-r), (r, h-r), (r, r))):
        cr.arc(x, y, r, (i-1)*pi/2, i*pi/2)
    cr.close_path()


def picture(path, height=108, hero=False, overlay=None):
    """Decode off the UI thread and cover the current allocation without stretching."""
    art = Gtk.DrawingArea(height_request=height)
    pixbuf = None

    def draw(widget, cr):
        w, h = widget.get_allocated_width(), widget.get_allocated_height()
        rounded(cr, w, h, 16 if hero else 10)
        cr.clip()
        cr.set_source_rgb(.09, .10, .12)
        cr.paint()
        if pixbuf:
            iw, ih = pixbuf.get_width(), pixbuf.get_height()
            target = w*.76 if hero else w
            scale = max(target/iw, h/ih)
            cr.save()
            cr.translate(w - (target + iw*scale)/2, (h - ih*scale)*(.30 if hero else .5))
            cr.scale(scale, scale)
            Gdk.cairo_set_source_pixbuf(cr, pixbuf, 0, 0)
            cr.paint()
            cr.restore()
        if hero:
            shade = cairo.LinearGradient(0, 0, w, 0)
            for stop, alpha in ((0, 1), (.245, 1), (.47, .48), (.70, 0)):
                shade.add_color_stop_rgba(stop, .09, .10, .12, alpha)
            cr.set_source(shade)
            cr.paint()

        if overlay:
            overlay(cr, w, h)

    art.connect("draw", draw)
    if path and path.is_file():
        def ready(result, error):
            nonlocal pixbuf
            if result:
                pixbuf = result
                art.queue_draw()
        path = path.resolve()
        job = async_result(ART, lambda: thumbnail(path, 1080 if height > 120 else 390, path.stat().st_mtime_ns), ready)
        art.connect("destroy", lambda *_: job.cancel())
    return art


def palette(colors):
    strip = Gtk.DrawingArea(width_request=126, height_request=18)
    def draw(widget, cr):
        for i, key in enumerate(("background", "foreground", "accent", "accent_alt", "success", "warning")):
            value = Gdk.RGBA()
            if value.parse(colors.get(key, "")):
                Gdk.cairo_set_source_rgba(cr, value)
                cr.arc(9 + i*21, 9, 7.5, 0, pi*2)
                cr.fill_preserve()
                cr.set_source_rgba(1, 1, 1, .35)
                cr.stroke()
    strip.connect("draw", draw)
    return strip


class Center:
    def __init__(self, app):
        self.win = win = Gtk.ApplicationWindow(application=app, title="Rice Control Center", name="rice")
        win.set_default_size(1110, 766)
        win.set_size_request(760, 510)
        win.set_icon_name("preferences-desktop")
        self.css = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_screen(win.get_screen(), self.css,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)
        self.page = "themes"
        self.busy = False
        self.generation = 0
        self.nav = {}
        self.message_timer = 0
        self.closed = False
        self.query = ""
        self.catalog = []
        shell = row()
        win.add(shell)
        self.side = sidebar = col(5, "rail")
        navigation = Gtk.ScrolledWindow()
        navigation.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        navigation.add(sidebar)
        shell.add(navigation)
        brand = row(11, "brand")
        logo = Gtk.DrawingArea(width_request=34, height_request=38)
        logo.connect("draw", self.logo)
        brand.add(logo)
        title = col()
        title.add(label("Rice", "brandname"))
        title.add(label("Control Center", "hint"))
        brand.add(title)
        sidebar.add(brand)
        for key, (title, symbol) in PAGES.items():
            if key in ("themes", "hardware"):
                sidebar.add(label("DESKTOP" if key == "themes" else "SYSTEM", "section"))
            child = row(12)
            child.add(icon(symbol))
            child.add(label(title, "navtitle"))
            self.nav[key] = button(child, lambda k=key: self.show(k), "nav", title)
            sidebar.add(self.nav[key])
        self.profile = col(3, "profile")
        sidebar.pack_end(self.profile, False, False, 0)
        area = expand(shell, col())
        top = row(9, "top")
        area.add(top)
        self.title = expand(top, label("", "title", True))
        self.mode_buttons = {}
        modes = row(1, "modes")
        for key, symbol in (("light", "weather-clear"), ("dark", "weather-clear-night"),
                            ("auto", "preferences-system-time")):
            item = row(6)
            item.add(icon(symbol, 15))
            item.add(label(key.title(), "modetitle"))
            tip = "Follow sunrise and sunset" if key == "auto" else "Use " + key + " mode"
            b = button(item, lambda m=key: self.command("rice-mode", m), "mode", tip)
            self.mode_buttons[key] = b
            modes.add(b)
        top.add(modes)
        top.add(button(icon("view-refresh"), self.refresh, "tool", "Reload settings"))
        top.add(button(icon("window-close"), win.close, "tool", "Close"))
        self.feedback = row(10, "notice")
        self.spinner = Gtk.Spinner()
        self.feedback.add(self.spinner)
        self.message = expand(self.feedback, label("", "item", True))
        area.add(self.feedback)
        self.scroll = expand(area, Gtk.ScrolledWindow())
        self.scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.body = col(18, "body")
        self.scroll.add(self.body)
        win.connect("key-press-event", self.key)
        win.connect("destroy", self.close)
        win.show_all()
        self.feedback.hide()
        self.refresh()
        self.poll = GLib.timeout_add_seconds(2, self.watch)

    def logo(self, widget, cr):
        rgba = widget.get_style_context().get_color(Gtk.StateFlags.NORMAL)
        cr.translate(17, widget.get_allocated_height()/2)
        for n in range(4):
            cr.rotate(pi/2)
            cr.set_source_rgba(rgba.red, rgba.green, rgba.blue, 1 - .16*n)
            cr.move_to(2, 0)
            cr.curve_to(3, -11, 8, -15, 16, -15)
            cr.curve_to(17, -5, 11, -1, 2, 0)
            cr.fill()

    def key(self, _, event):
        if event.keyval == Gdk.KEY_Escape:
            self.win.close()
            return True
        if event.state & Gdk.ModifierType.CONTROL_MASK:
            if event.keyval == Gdk.KEY_f and self.search:
                self.search.grab_focus()
                return True
            if event.keyval == Gdk.KEY_r:
                self.refresh()
                return True
        return False

    def close(self, *_):
        self.closed = True
        GLib.source_remove(self.poll)

    def files(self):
        return tuple(read(CACHE/k) for k in ("theme-name", "mode", "effective-mode", "bar-style",
                     "bar-style-perilune", "bar-layout", "rofi-style", "wlogout-layout", "colors.env")) + (
            str((CACHE/"wallpaper").resolve()), read(widget_data.STATE))

    def watch(self):
        if not self.busy and self.files() != self.saved:
            self.refresh()
        return True

    def refresh(self):
        if self.busy:
            return
        self.saved = self.files()
        self.slug, mode, self.variant = self.saved[:3]
        self.variant = self.variant or "dark"
        self.name = data.pairs(ROOT/"themes"/self.slug/"theme.conf").get("name", "Wallpaper palette")
        colors = ROOT.parent/"waybar/colors.css"
        source = read(colors)
        if not source:
            fallback = data.pairs(ROOT/"themes/perilune/dark.env")
            source = "\n".join(f"@define-color {k} {v};" for k, v in fallback.items()
                               if re.fullmatch("#[0-9a-fA-F]{6}", v))
        self.css.load_from_data((source + "\n" + read(ROOT/"control_center.css")).encode())
        for key, b in self.mode_buttons.items():
            style(b, "selected", key == mode)
        for w in self.profile.get_children():
            w.destroy()
        self.profile.add(label(self.name, "item", True))
        self.profile.add(label(self.variant.title() + "  ·  " + ("Automatic" if mode == "auto" else "Manual"), "hint"))
        self.profile.show_all()
        self.show(self.page)

    def show(self, key):
        if self.busy:
            return
        if self.page != key:
            self.query = ""
        self.generation += 1
        self.search = None
        self.page = key
        self.title.set_text(PAGES[key][0])
        for k, nav in self.nav.items():
            style(nav, "selected", k == key)
        for child in self.body.get_children():
            child.destroy()
        try:
            getattr(self, key)()
        except (OSError, RuntimeError, KeyError, ValueError, subprocess.SubprocessError) as error:
            self.notice(str(error), True)
        self.body.show_all()
        self.scroll.get_vadjustment().set_value(0)

    def notice(self, text, failed=False):
        if self.message_timer:
            GLib.source_remove(self.message_timer)
            self.message_timer = 0
        self.message.set_text(text.splitlines()[-1] if text else "Action failed")
        self.message.set_tooltip_text(text)
        style(self.feedback, "failed", failed)
        self.feedback.show()
        if self.busy:
            self.spinner.show()
            self.spinner.start()
        else:
            self.spinner.stop()
            self.spinner.hide()
            def clear():
                self.feedback.hide()
                self.message_timer = 0
            self.message_timer = GLib.timeout_add_seconds(7 if failed else 3, clear)

    def action(self, work, success="Settings updated"):
        if self.busy:
            return
        self.busy = True
        self.body.set_sensitive(False)
        self.notice("Applying changes…")
        app = self.win.get_application()
        app.hold()
        def done(result, error):
            app.release()
            if not self.closed:
                self.busy = False
                self.body.set_sensitive(True)
                self.refresh()
                self.notice(str(error) if error else success, bool(error))
        async_result(WORKERS, work, done)

    def command(self, tool, *args):
        self.action(lambda: quick.run(BIN/tool, *args, timeout=180))

    def launch(self, *args):
        try:
            subprocess.Popen(args, start_new_session=True, stdin=subprocess.DEVNULL)
        except OSError as error:
            self.notice(str(error), True)

    def load(self, work, display, failure=None):
        generation = self.generation
        def done(result, error):
            if self.closed or generation != self.generation:
                return
            if error:
                if failure:
                    failure(str(error))
                else:
                    self.notice(str(error), True)
            else:
                display(result)
                self.body.show_all()
        async_result(WORKERS, work, done)

    def section(self, text):
        self.body.add(label(text, "subtitle"))
        card = col(2, "card")
        self.body.add(card)
        return card

    def gallery(self, rows, select, active, title, query=False):
        header = row(10)
        header.add(label(title, "subtitle"))
        count = expand(header, label("", "hint", True))
        self.body.add(header)
        grid = Gtk.Grid(column_spacing=14, row_spacing=14, column_homogeneous=True)
        self.body.add(grid)
        cards = {}

        def update(key):
            for item, w in cards.items():
                style(w, "current", item == key)

        def populate():
            for w in grid.get_children():
                w.destroy()
            cards.clear()
            for key, name, info, path in rows:
                terms = (name + " " + info + " " + key).casefold()
                if query and not all(word in terms for word in self.query.casefold().split()):
                    continue
                tile = col(9)
                if path:
                    tile.add(picture(path))
                else:
                    missing = label("Wallpaper missing", "hint")
                    missing.set_size_request(-1, 108)
                    missing.set_xalign(.5)
                    tile.add(missing)
                description = row(5, "tiletitle")
                expand(description, label(name, "item", True))
                if key == active:
                    description.add(icon("object-select", 17))
                tile.add(description)
                def choose(k=key):
                    update(k)
                    select(k)
                b = button(tile, choose, "tile", name + (" · " + info if info else ""))
                index = len(cards)
                cards[key] = b
                grid.attach(b, index % 3, index // 3, 1, 1)
            # Keep filtered results at their usual aspect ratio.
            if 0 < len(cards) < 3:
                grid.attach(Gtk.Box(), 2, 0, 1, 1)
            update(self.candidate if query else active)
            count.set_text(str(len(cards)) if cards else "No matches")
            grid.show_all()

        if query:
            self.search = Gtk.SearchEntry(placeholder_text="Search themes", width_chars=20)
            self.search.set_text(self.query)
            def changed(entry):
                self.query = entry.get_text()
                populate()
            self.search.connect("search-changed", changed)
            header.add(self.search)
        populate()

    def themes(self):
        self.catalog = json.loads(quick.run(BIN/"rice-theme", "--json"))
        hero = Gtk.Overlay()
        self.body.add(hero)
        rows = []
        for name, slug, detail, group in self.catalog:
            directory = ROOT/"themes"/slug
            art = wallpaper(directory, data.pairs(directory/"theme.conf"), self.variant)
            if slug == self.slug and (CACHE/"wallpaper").is_file():
                art = CACHE/"wallpaper"
            rows.append((slug, name, group, art))

        def preview(key):
            self.candidate = key
            active = key == self.slug
            for w in hero.get_children():
                w.destroy()
            _, name, group, path = next((r for r in rows if r[0] == key),
                                        (key, self.name, "Dynamic", CACHE/"wallpaper"))
            colors = data.pairs(CACHE/"colors.env" if active else ROOT/"themes"/key/(self.variant+".env"))
            hero.add(picture(path, 220, True))
            text = col(8, "cover")
            text.set_halign(Gtk.Align.START)
            text.set_valign(CENTER)
            text.add(label(("CURRENT" if active else "PREVIEW") + "   /   " + group.upper(), "eyebrow"))
            text.add(label(name, "headline"))
            text.add(palette(colors))
            if active and key == "atmosphere":
                apply = button("Weather & scenes", lambda: self.launch(BIN/"rice-atmosphere", "panel"), "heroaction")
            elif active:
                apply = button("Change wallpaper", lambda: self.show("wallpapers"), "heroaction")
            elif path is None:
                apply = button("Wallpaper missing", lambda: None)
                apply.set_sensitive(False)
            else:
                apply = button("Apply theme", lambda: self.command("theme-set", key), "heroaction")
            apply.set_halign(Gtk.Align.START)
            text.add(apply)
            hero.add_overlay(text)
            hero.show_all()
            self.scroll.get_vadjustment().set_value(0)

        preview(self.slug)
        self.gallery(rows, preview, self.slug, "Theme library", True)

    def wallpapers(self):
        folder = data.wallpaper_root(self.slug, self.variant)
        current = (CACHE/"wallpaper").resolve()
        self.body.add(picture(current, 260))
        if self.slug == "atmosphere":
            self.body.add(label("Atmosphere follows local weather and sunlight. Choose a scene or return to live weather.", "hint", True))
            self.body.add(button("Weather & scenes", lambda: self.launch(BIN/"rice-atmosphere", "panel"), "primary"))
            return
        actions = row(9)
        for op, title in (("prev", "Previous"), ("random", "Shuffle"), ("next", "Next")):
            actions.add(button(title, lambda key=op: self.command("wall", key)))
        expand(actions, label(current.name, "hint", True))
        actions.add(button("Import image", lambda: self.import_image(folder), "primary"))
        self.body.add(actions)
        rows = [(str(p), p.stem.replace("-", " "), "", p) for p in data.wallpapers(folder)]
        self.gallery(rows, lambda path: self.command("wall", "set", path), str(current),
                     self.name + "   /   " + self.variant.title())

    def import_image(self, folder):
        picker = Gtk.FileChooserNative.new("Copy and apply wallpaper", self.win,
                                           Gtk.FileChooserAction.OPEN, "Copy and apply", "Cancel")
        images = Gtk.FileFilter()
        images.set_name("Wallpapers")
        for ext in data.IMAGES:
            images.add_pattern("*" + ext)
            images.add_pattern("*" + ext.upper())
        picker.set_filter(images)
        if picker.run() == Gtk.ResponseType.ACCEPT:
            source = Path(picker.get_filename())
            def work():
                info = GdkPixbuf.Pixbuf.get_file_info(str(source))
                if not info or not info[0]:
                    raise ValueError("This image could not be read")
                path = data.import_image(source, folder)
                quick.run(BIN/"wall", "set", path, timeout=180)
            self.action(work, "Wallpaper imported")
        picker.destroy()

    def layouts(self):
        note = ("Perilune keeps a separate Waybar style for its lunar clock." if self.slug == "perilune"
                else "Choose a fixed layout or let each theme choose its own.")
        self.body.add(label(note, "hint", True))
        for title, marker, command, choices in data.menus():
            self.body.add(label(title, "subtitle"))
            grid = Gtk.Grid(column_homogeneous=True, column_spacing=8, row_spacing=8)
            self.body.add(grid)
            saved = read(CACHE/marker, "auto")
            for i, (key, text) in enumerate({"auto": "Follow theme", **choices}.items()):
                item = button(text, lambda k=key, cmd=command: self.command(*cmd, k), "choice")
                style(item, "selected", saved == key)
                grid.attach(item, i % 4, i // 4, 1, 1)
        if self.slug == "night-riviera" and read(CACHE/"bar-style", "auto") == "auto":
            switch = combo({k: k.title() for k in ("board", "island", "minimal")},
                           read(CACHE/"bar-layout", "board"), lambda k: self.command("rice-bar", "set", k))
            self.body.add(line("Night Riviera layout", "Waybar placement and modules", switch))
        previews = row(9)
        previews.add(button("Preview power menu", lambda: self.launch(
            BIN/"rice-logout", "--preview", read(CACHE/"wlogout-layout", "auto"))))
        previews.add(button("Open launcher", lambda: self.launch("rofi", "-show", "drun")))
        self.body.add(previews)

    def windows(self):
        if not self.slug:
            self.body.add(label("Select a named theme to customize its windows.", "hint"))
            return
        defaults, values = data.look_values(self.slug)
        if not values:
            raise ValueError("This theme has no window profile")
        actions = row(8)
        expand(actions, label("Settings for " + self.name, "subtitle", True))
        slug = self.slug
        actions.add(button("Reset to theme", lambda: self.action(lambda: data.save_look(slug, {}))))
        save = button("Apply changes", lambda: self.action(lambda: data.save_look(slug, values)), "primary")
        actions.add(save)
        self.body.add(actions)
        original = values.copy()
        save.set_sensitive(False)
        card = None
        for key, (title, low, high, step) in data.FIELDS.items():
            if key not in defaults:
                continue
            if card is None or key == "rounding":
                card = self.section("Geometry")
            elif key == "active_opacity":
                card = self.section("Transparency & effects")
            elif key == "anim_scale":
                card = self.section("Motion")
            slider = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, low, high, step)
            slider.set_digits(3 if step < .01 else 2 if step < 1 else 0)
            slider.set_draw_value(False)
            slider.set_value(values[key])
            slider.set_size_request(218, -1)
            val = label("", "value")
            val.set_width_chars(6)
            group = row(14)
            group.add(slider)
            group.add(val)
            def change(w, k=key, number=val):
                values[k] = round(w.get_value(), 3)
                number.set_text(f"{values[k]:g}")
                save.set_sensitive(values != original)
            change(slider)
            slider.connect("value-changed", change)
            card.add(line(title, control=group))

    def widget_preview(self, slug, items):
        # Use the desktop renderer without starting a player or weather service.
        import widget_view
        palette = data.pairs(CACHE/"colors.env")
        if not palette:
            return None
        clock = None
        if slug == "perilune" and "clock" in items:
            from themes.perilune.orbit import clock
            items = [k for k in items if k != "clock"]
        art = None
        if items:
            radius = int(data.pairs(CACHE/"look.env").get("rounding", 12))
            art = widget_view.Artwork(slug, self.variant, items, palette, radius)
            art.weather = widget_data.Weather("󰖐", "—", "Weather", "")
            cached = widget_data.load(CACHE/"widget-weather.json")
            if cached.get("payload"):
                try:
                    art.weather = widget_data.parse_weather(cached["payload"])
                except ValueError:
                    pass

        def draw(cr, width, height):
            if clock:
                cr.save()
                cr.scale(.28, .28)
                cr.translate(-80, -200)
                clock(cr, datetime.now(), palette)
                cr.restore()
            if art:
                factor = min(.62, (height-28)/art.height, (width-48)/art.width)
                x = width-24-art.width*factor if art.position.endswith("r") else 24
                y = (height-art.height*factor)/2 if not art.strip else height-art.height*factor-10
                if art.strip:
                    x = 24
                    cr.set_source_rgba(*(int(palette["background"][i:i+2], 16)/255 for i in (1, 3, 5)), .95)
                    cr.rectangle(x-8, y-2, art.width*factor+16, art.height*factor+6)
                    cr.fill()
                cr.translate(x, y)
                cr.scale(factor, factor)
                art.draw(cr, datetime.now())
        return draw

    def widgets(self):
        slug = widget_data.theme()
        visible, items = widget_data.preferences(slug, widget_data.load(widget_data.STATE))
        preview = self.widget_preview(slug, items) if visible and items else None
        self.body.add(picture(CACHE/"wallpaper", 222, overlay=preview))
        switch = toggle(visible and bool(items), lambda v: self.command("rice-widgets", "on" if v else "off"))
        self.body.add(line("Show desktop widgets", "Visibility applies across themes", switch, "video-display"))
        card = self.section("Widgets for " + self.name)
        for key, title, desc, image in (
            ("clock", "Clock", "Time and date", "preferences-system-time"),
            ("weather", "Weather", "Local conditions and temperature", "weather-few-clouds"),
            ("music", "Music", "Current track and artist", "audio-x-generic"),
            ("system", "System", "Resource usage", "dialog-information"),
        ):
            item = toggle(key in items, lambda v, k=key: self.command("rice-widgets", k))
            card.add(line(title, desc, item, image))
        self.body.add(button("Restore default widgets", lambda: self.command("rice-widgets", "reset")))

    def terminal(self):
        defaults, values = data.terminal_values()
        original = values.copy()
        actions = row(8)
        expand(actions, label("Kitty", "subtitle", True))
        actions.add(button("Reset to defaults", lambda: self.action(lambda: data.save_terminal({}))))
        save = button("Apply changes", lambda: self.action(lambda: data.save_terminal(values)), "primary")
        save.set_sensitive(False)
        actions.add(save)
        self.body.add(actions)
        sample = col(10, "terminal")
        sample.add(label("~   dotfiles   main", "prompt"))
        command = label("❯  fastfetch", "command")
        sample.add(command)
        self.body.add(sample)

        def update():
            size = float(values.get("font_size", 12))
            attrs = Pango.AttrList()
            attrs.insert(Pango.attr_size_new(int(size * Pango.SCALE)))
            command.set_attributes(attrs)
            shape = {"beam": "▏", "underline": "_", "block": "█"}
            command.set_text("❯  fastfetch " + shape.get(values.get("cursor_shape"), ""))
            save.set_sensitive(values != original)

        update()
        card = col(2)
        self.body.add(card)
        for key, (title, choices) in data.TERMINAL.items():
            if key not in defaults:
                continue
            def change(value, k=key):
                values[k] = value
                update()
            options = {k: k.title() for k in choices}
            options.setdefault(values[key], values[key])
            card.add(line(title, control=combo(options, values[key], change)))
        self.body.add(label("Kitty reloads on Apply. New windows use all saved preferences.", "hint", True))

    def setting(self, card, key, title, symbol, slider=False):
        holder = col()
        holder.add(line(title, "Checking…", symbol=symbol))
        card.add(holder)
        def update(state, error=None):
            holder.get_children()[0].destroy()
            if error:
                holder.add(line(title, error, symbol=symbol))
                holder.show_all()
                return
            def send(value):
                self.action(lambda: quick.change(key, value))
            if key == "power":
                control = combo({k: quick.PROFILES[k] for k in state.profiles}, state.detail, send)
            elif slider:
                control = row(12)
                scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 1 if key == "brightness" else 0, 100, 1)
                scale.set_size_request(174, -1)
                scale.set_draw_value(False)
                scale.set_value(state.value)
                value = label(str(state.value) + "%", "value")
                value.set_width_chars(5)
                accept = button("Set", lambda: send(int(scale.get_value())))
                accept.set_sensitive(False)
                def change(w):
                    value.set_text(f"{int(w.get_value())}%")
                    accept.set_sensitive(int(w.get_value()) != state.value)
                scale.connect("value-changed", change)
                for w in (scale, value, accept):
                    control.add(w)
                if key in quick.AUDIO:
                    control.add(toggle(state.active, send))
            else:
                control = toggle(state.active, send)
            holder.add(line(title, state.detail, control, symbol))
        self.load(lambda: quick.state(key), update, lambda error: update(None, error))

    def hardware(self):
        screen = self.section("Display")
        self.setting(screen, "brightness", "Brightness", "display-brightness", True)
        self.setting(screen, "night", "Night light", "weather-clear-night")
        for key, title, symbol in (("volume", "Output", "audio-volume-high"), ("mic", "Input", "audio-input-microphone")):
            card = self.section(title)
            self.setting(card, key, "Volume" if key == "volume" else "Microphone", symbol, True)
            def devices(items, area=card):
                for item in items:
                    choose = button("Selected" if item.selected else "Use",
                                    lambda dev=item: self.action(lambda: quick.run(*dev.command)))
                    choose.set_sensitive(not item.selected)
                    area.add(line(item.title, control=choose))
            self.load(lambda k=key: quick.devices(k), devices)
        self.body.add(button("Open audio mixer", lambda: self.launch("pavucontrol")))

    def system(self):
        power = self.section("Power & notifications")
        self.setting(power, "power", "Power profile", "battery-good")
        self.setting(power, "awake", "Stay awake", "video-display")
        self.setting(power, "dnd", "Do not disturb", "notifications-disabled")
        radios = self.section("Connections")
        self.setting(radios, "wifi", "Wi-Fi", "network-wireless")
        self.setting(radios, "bluetooth", "Bluetooth", "bluetooth-active")
        actions = row(10)
        actions.add(button("Manage Wi-Fi", lambda: self.launch("kitty", "-e", "nmtui-connect")))
        actions.add(button("Bluetooth devices", lambda: self.launch("blueman-manager")))
        self.body.add(actions)
        login = self.section("Login & lock screen")
        login.add(line("SDDM", "Preview the installed theme with sample data",
                       button("Preview", lambda: self.launch("sddm-greeter-qt6", "--test-mode",
                                                            "--theme", "/usr/share/sddm/themes/rice"))))
        login.add(line("Hyprlock", "Follows your desktop theme automatically", label("Super + L", "value")))

    def shortcuts(self):
        self.search = Gtk.SearchEntry(placeholder_text="Search by action or shortcut")
        self.body.add(self.search)
        results = col(2)
        self.body.add(results)
        def ready(text):
            def populate(entry):
                for child in results.get_children():
                    child.destroy()
                query = entry.get_text().casefold()
                for item in text.splitlines():
                    if query not in item.casefold():
                        continue
                    parts = re.split(r"\s{2,}", item, maxsplit=1)
                    if len(parts) == 2:
                        results.add(line(parts[1], control=label(parts[0], "value")))
                if not results.get_children():
                    results.add(label("No matching shortcuts", "hint"))
                results.show_all()
            self.search.connect("search-changed", populate)
            populate(self.search)
        self.load(lambda: quick.run(BIN/"rice-keybinds", "--print"), ready)

    def health(self):
        check = button("Run checks", self.refresh)
        self.body.add(line("Desktop health", "Checks installed tools, generated files and running services", check))
        report = label("Checking your desktop…", "report")
        report.set_line_wrap(True)
        report.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        report.set_max_width_chars(55)
        report.set_selectable(True)
        self.body.add(report)
        self.load(data.diagnostics, report.set_text, report.set_text)


def main():
    GLib.set_prgname("io.github.kalactor.RiceCenter")
    GLib.set_application_name("Rice Control Center")
    app = Gtk.Application(application_id="io.github.kalactor.RiceCenter")
    def activate(application):
        if application.get_windows():
            application.get_windows()[0].present()
        else:
            application.center = Center(application)
    app.connect("activate", activate)
    return app.run(sys.argv)
