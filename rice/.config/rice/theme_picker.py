"""A read-only comparison of the two wallpaper and palette variants of a theme."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from functools import lru_cache
from math import pi
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
gi.require_version("PangoCairo", "1.0")
gi.require_foreign("cairo")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk, GtkLayerShell as Layer

ROOT = Path(__file__).parent
CACHE = Path.home() / ".cache/rice"
MODES = ("light", "dark")
SWATCHES = ("background", "foreground", "accent", "accent_alt", "success", "warning", "danger", "link")


def wallpaper(directory, conf, mode):
    """Match theme-set's default, remembered, then first-image order."""
    if not conf.get("wallpaper_root"):
        return None
    root = Path(conf["wallpaper_root"]).expanduser() / mode
    default = Path(conf.get(f"default_{mode}", "")).expanduser()
    for candidate in (default, directory / "wallpapers" / mode / default.name):
        if candidate.is_file():
            return candidate
    saved = CACHE / f"wallpaper-{mode}"
    if saved.is_file():
        path = Path(saved.read_text().strip())
        if path.is_relative_to(root) and path.is_file():
            return path
    return next((p for p in sorted(root.glob("*")) if p.is_file()
                 and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".jxl"}), None)


@lru_cache(maxsize=8)
def thumbnail(path, width):
    if path:
        try:
            return GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), width, -1, True)
        except GLib.Error:
            pass
    return None


def matching(rows, query):
    """Prefer theme names over matches buried in wallpaper descriptions."""
    words = query.casefold().split()
    for fields in (2, 4):
        matches = [i for i, row in enumerate(rows)
                   if all(word in " ".join(row[:fields]).casefold() for word in words)]
        if matches:
            return matches
    return []


def color(cr, hex_value):
    rgba = Gdk.RGBA()
    rgba.parse(hex_value)
    Gdk.cairo_set_source_rgba(cr, rgba)


def rounded(cr, x, y, width, height, radius):
    for i, (cx, cy) in enumerate(((width-radius, radius), (width-radius, height-radius),
                                  (radius, height-radius), (radius, radius))):
        cr.arc(x+cx, y+cy, radius, (i-1)*pi/2, i*pi/2)
    cr.close_path()


def swatches(widget, cr, colors):
    width, height = widget.get_allocated_width(), widget.get_allocated_height()
    rounded(cr, 0, 0, width, height, height / 2 if width == height else 6)
    cr.clip()
    for i, value in enumerate(colors):
        color(cr, value)
        cr.rectangle(i * width / len(colors), 0, width / len(colors) + 1, height)
        cr.fill()


def label(text="", name=None):
    field = Gtk.Label(label=text, xalign=0)
    if name:
        field.set_name(name)
    return field


class Picker:
    def __init__(self, rows, active, read_conf, width):
        self.rows = rows
        self.result = None
        self.read_conf = read_conf
        self.split = 0.5
        self.images = []
        self.pending = None
        self.pool = ThreadPoolExecutor(max_workers=2)
        self.jobs = []
        self.palettes = []
        self.window = Gtk.Window(title="Themes", name="picker", decorated=False)
        if Layer.is_supported():
            Layer.init_for_window(self.window)
            Layer.set_namespace(self.window, "rice-theme")
            Layer.set_layer(self.window, Layer.Layer.OVERLAY)
            Layer.set_exclusive_zone(self.window, -1)
            for edge in (Layer.Edge.LEFT, Layer.Edge.RIGHT, Layer.Edge.TOP, Layer.Edge.BOTTOM):
                Layer.set_anchor(self.window, edge, True)
            Layer.set_keyboard_mode(self.window, Layer.KeyboardMode.EXCLUSIVE)
        self.window.set_visual(self.window.get_screen().get_rgba_visual())
        self.window.connect("destroy", self.close)
        self.window.connect("key-press-event", self.key)
        self.window.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.window.connect("button-press-event", self.outside)

        self.panel = Gtk.Box(name="panel", halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        self.window.add(self.panel)
        side = Gtk.Box(name="sidebar", orientation=Gtk.Orientation.VERTICAL, spacing=14)
        self.panel.add(side)
        header = Gtk.Box()
        header.add(label("Themes", "heading"))
        self.count = label(name="count")
        header.pack_end(self.count, False, False, 0)
        side.add(header)
        self.search = Gtk.SearchEntry(placeholder_text="Find a theme", width_chars=20)
        self.search.get_accessible().set_name("Search themes")
        side.add(self.search)
        self.scroll = Gtk.ScrolledWindow(vexpand=True, min_content_width=248)
        self.scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        side.add(self.scroll)
        self.list = Gtk.ListBox(activate_on_single_click=False)
        self.list.set_header_func(self.header)
        self.scroll.add(self.list)
        empty = label("No matching themes", "hint")
        empty.show()
        self.list.set_placeholder(empty)
        selected = 0
        for i, (name, slug, _, group) in enumerate(rows):
            directory = ROOT / "themes" / slug
            pair = [read_conf(directory / f"{mode}.env") for mode in MODES]
            self.palettes.append(pair)
            item = Gtk.Box(spacing=12)
            dot = Gtk.DrawingArea(width_request=22, height_request=22, valign=Gtk.Align.CENTER)
            dot.connect("draw", swatches, [pair[0]["accent"], pair[1]["accent"]])
            item.add(dot)
            item.add(label(name))
            if slug == active:
                selected = i
                item.pack_end(label("✓", "check"), False, False, 0)
            self.list.add(item)

        self.content = content = Gtk.Box(name="content", orientation=Gtk.Orientation.VERTICAL, spacing=18)
        self.panel.add(content)
        titlebar = Gtk.Box(spacing=12)
        self.title = label(name="title")
        titlebar.add(self.title)
        controls = Gtk.Box(name="controls", valign=Gtk.Align.CENTER)
        self.buttons = {}
        for name, fraction in (("Light", 1), ("Split", 0.5), ("Dark", 0)):
            button = Gtk.Button(label=name)
            button.set_focus_on_click(False)
            button.connect("clicked", lambda _, value=fraction: self.compare(value))
            controls.add(button)
            self.buttons[fraction] = button
        titlebar.pack_end(controls, False, False, 0)
        content.add(titlebar)
        self.picture = Gtk.DrawingArea(width_request=width, height_request=width*9//16)
        self.picture.get_accessible().set_name("Wallpaper comparison")
        self.picture.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON1_MOTION_MASK)
        self.picture.connect("draw", self.draw)
        self.picture.connect("button-press-event", self.drag)
        self.picture.connect("motion-notify-event", self.drag)
        self.picture.connect("realize", lambda w: w.get_window().set_cursor(
            Gdk.Cursor.new_from_name(w.get_display(), "ew-resize")))
        content.add(self.picture)
        palette = Gtk.Box(spacing=18, homogeneous=True)
        for mode in MODES:
            group = Gtk.Box(spacing=12)
            group.add(label(mode.title(), "hint"))
            bar = Gtk.DrawingArea(height_request=22, hexpand=True)
            bar.connect("draw", self.draw_bar, mode)
            group.add(bar)
            palette.add(group)
        content.add(palette)
        self.profile = label(name="profile")
        content.add(self.profile)
        footer = Gtk.Box(name="footer")
        footer.add(label("↑ ↓   Browse       ← →   Compare       Esc   Close", "hint"))
        self.apply = Gtk.Button(label="Apply theme  ↵", name="apply")
        self.apply.connect("clicked", self.accept)
        footer.pack_end(self.apply, False, False, 0)
        content.add(footer)
        self.list.connect("row-selected", self.select)
        self.search.connect("changed", self.filter)
        self.window.show_all()
        self.search.grab_focus()
        self.initial = selected
        self.filter(self.search)
        self.compare(0.5)

    def header(self, row, previous):
        group = self.rows[row.get_index()][3]
        if previous and self.rows[previous.get_index()][3] == group:
            row.set_header(None)
        else:
            heading = label(group.upper(), "group")
            heading.show()
            row.set_header(heading)

    def close(self, *_):
        if self.pending:
            GLib.source_remove(self.pending)
        self.pool.shutdown(wait=False, cancel_futures=True)
        Gtk.main_quit()

    def outside(self, _, event):
        if event.window != self.window.get_window():
            return
        rect = self.panel.get_allocation()
        if not (rect.x <= event.x < rect.x + rect.width and rect.y <= event.y < rect.y + rect.height):
            self.window.destroy()

    def filter(self, entry):
        query = entry.get_text().strip()
        self.matches = matching(self.rows, query)
        self.count.set_text(str(len(self.matches)))
        self.list.set_filter_func(lambda row: row.get_index() in self.matches)
        selected = self.matches[0] if query and self.matches else self.initial
        self.list.select_row(self.list.get_row_at_index(selected) if self.matches else None)
        self.content.set_sensitive(bool(self.matches))
        self.content.set_opacity(1.0 if self.matches else 0.35)

    def key(self, _, event):
        key = event.keyval
        if key == Gdk.KEY_Escape:
            self.window.destroy()
        elif key in (Gdk.KEY_Up, Gdk.KEY_Down) and self.matches:
            row = self.list.get_selected_row()
            index = row.get_index() if row else self.matches[0]
            pos = self.matches.index(index) + (1 if key == Gdk.KEY_Down else -1)
            self.list.select_row(self.list.get_row_at_index(self.matches[pos % len(self.matches)]))
        elif key in (Gdk.KEY_Left, Gdk.KEY_Right) and not event.state & Gdk.ModifierType.CONTROL_MASK:
            self.compare(self.split + (0.1 if key == Gdk.KEY_Right else -0.1))
        elif key in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and not isinstance(self.window.get_focus(), Gtk.Button):
            self.accept()
        elif not self.search.has_focus() and self.search.handle_event(event):
            self.search.grab_focus_without_selecting()
        else:
            return False
        return True

    def accept(self, *_):
        row = self.list.get_selected_row()
        if row and row.get_index() in self.matches:
            self.result = row.get_index()
            self.window.destroy()

    def select(self, _, row):
        if not row:
            return
        name, slug, description, group = self.rows[row.get_index()]
        self.slug = slug
        conf = self.read_conf(ROOT / "themes" / slug / "theme.conf")
        self.profile.set_text(
            f"Gaps  {conf.get('look_gaps_in', '4')} / {conf.get('look_gaps_out', '8')} px"
            f"       Corners  {conf.get('look_rounding', '10')} px"
            f"       Duration  {conf.get('look_anim_scale', '1')}×"
            f"       Slide  {conf.get('look_slide', '15')}%"
        )
        self.profile.set_tooltip_text("Inner and outer gaps, corner radius, animation duration and workspace travel")
        self.title.set_text(name)
        self.title.set_tooltip_text(description)
        self.pair = self.palettes[row.get_index()]
        self.images = []
        self.panel.queue_draw()
        for job in self.jobs:
            job.cancel()
        self.jobs.clear()
        if self.pending:
            GLib.source_remove(self.pending)
        self.pending = GLib.timeout_add(35, self.load, row, slug, conf)

    def load(self, row, slug, conf):
        self.pending = None
        rect = row.get_allocation()
        self.scroll.get_vadjustment().clamp_page(rect.y, rect.y + rect.height)
        directory = ROOT / "themes" / slug
        width = self.picture.get_allocated_width()
        # Decode large files off the GTK main loop. Fast navigation must never
        # let an old pair of wallpapers replace the current selection.
        self.jobs = [self.pool.submit(thumbnail, wallpaper(directory, conf, mode), width)
                     for mode in MODES]
        for job in self.jobs:
            job.add_done_callback(lambda future: GLib.idle_add(self.loaded, future))

    def loaded(self, future):
        if future not in self.jobs or not all(job.done() for job in self.jobs):
            return
        self.images = [job.result() for job in self.jobs]
        self.jobs.clear()
        self.picture.queue_draw()

    def compare(self, fraction):
        self.split = min(1.0, max(0.0, round(fraction, 3)))
        for value, button in self.buttons.items():
            button.set_name("chosen" if value == self.split else "variant")
        self.picture.queue_draw()

    def drag(self, widget, event):
        self.compare(event.x / widget.get_allocated_width())
        return True

    def draw_bar(self, widget, cr, mode):
        palette = self.pair[MODES.index(mode)]
        swatches(widget, cr, [palette[key] for key in SWATCHES])

    def draw(self, widget, cr):
        w, h = widget.get_allocated_width(), widget.get_allocated_height()
        cut = round(w * self.split)
        rounded(cr, 0, 0, w, h, 14)
        cr.clip()
        for i, image in enumerate(self.images or (None, None)):
            cr.save()
            cr.rectangle(0 if i == 0 else cut, 0, cut if i == 0 else w-cut, h)
            cr.clip()
            if image:
                Gdk.cairo_set_source_pixbuf(cr, image, 0, (h-image.get_height())/2)
                cr.paint()
                if self.slug == "perilune":
                    # The time is a separate layer on the real desktop.
                    from themes.perilune.orbit import clock
                    cr.scale(w / 1920, h / 1080)
                    clock(cr, datetime.now(), self.pair[i])
            else:
                color(cr, self.pair[i]["surface"])
                cr.paint()
                color(cr, self.pair[i]["surface_fg"])
                message = "Wallpaper unavailable" if self.images else "Loading…"
                cr.set_font_size(14)
                center = (cut / 2) if i == 0 else ((w + cut) / 2)
                cr.move_to(center-cr.text_extents(message).width/2, h/2+4)
                cr.show_text(message)
            cr.restore()
        if 0 < cut < w:
            cr.set_source_rgba(0, 0, 0, 0.24)
            cr.rectangle(cut-2, 0, 4, h)
            cr.fill()
            cr.set_source_rgb(1, 1, 1)
            cr.rectangle(cut-1, 0, 2, h)
            cr.fill()
            cr.arc(cut, h/2, 18, 0, 2*pi)
            cr.fill()
            cr.set_source_rgb(0.08, 0.12, 0.14)
            cr.set_line_width(2)
            for sign in (-1, 1):
                cr.move_to(cut+sign*4, h/2-5)
                cr.rel_line_to(sign*5, 5)
                cr.rel_line_to(-sign*5, 5)
                cr.stroke()


def pick(rows, active, read_conf):
    if not Gtk.init_check()[0] or not Layer.is_supported():
        raise RuntimeError("Wayland layer shell unavailable")
    style = Gtk.CssProvider()
    try:
        style.load_from_path(str(ROOT / "theme_picker.css"))
    except GLib.Error as error:
        raise RuntimeError(str(error)) from error
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), style, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)
    display = Gdk.Display.get_default()
    screens = [display.get_monitor(i).get_geometry() for i in range(display.get_n_monitors())]
    width = min(720, min(s.width-380 for s in screens), min((s.height-330)*16//9 for s in screens))
    if width < 560:
        raise RuntimeError("Display too small for comparison")
    picker = Picker(rows, active, read_conf, width)
    Gtk.main()
    return picker.result
