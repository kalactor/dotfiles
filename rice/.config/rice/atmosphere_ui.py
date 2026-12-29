"""One-time place search and the Atmosphere forecast and scene picker."""

import threading
from datetime import datetime

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
import atmosphere as weather
from atmosphere_data import CACHE, CONDITIONS, ICONS, LABELS, PHASES, ROOT, scenes
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk, Pango
from widget_data import read


def box(vertical=False, gap=10):
    return Gtk.Box(
        orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL, spacing=gap
    )


def label(text, name="body", align=0):
    item = Gtk.Label(label=text, xalign=align)
    item.set_name(name)
    item.set_ellipsize(Pango.EllipsizeMode.END)
    return item


def button(title, action, name="plain"):
    item = Gtk.Button(label=title)
    item.set_name(name)
    item.connect("clicked", lambda *_: action())
    return item


def art(path, width, height):
    pix = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), width, -1, True)
    top = max(0, (pix.get_height() - height) // 2)
    return Gtk.Image.new_from_pixbuf(pix.new_subpixbuf(0, top, width, min(height, pix.get_height())))


def window(title, width, parent=None):
    win = Gtk.Window(title=title, resizable=False, transient_for=parent, modal=bool(parent))
    win.set_name("atmosphere")
    win.set_wmclass("rice-atmosphere", "RiceAtmosphere")
    win.set_position(Gtk.WindowPosition.CENTER)
    win.connect("key-press-event", lambda w, e: w.close() if e.keyval == Gdk.KEY_Escape else False)
    win.connect("destroy", lambda *_: Gtk.main_quit())
    colors = dict(
        row.split("=", 1)
        for row in read(CACHE / "colors.env").splitlines()
        if "=" in row and not row.startswith("#")
    )
    if "accent" not in colors:
        colors = dict(
            row.split("=", 1)
            for row in read(ROOT / "themes/atmosphere/dark.env").splitlines()
            if "=" in row and not row.startswith("#")
        )
    bg, fg, alt, muted, accent, ink = (
        colors[k] for k in ("background", "foreground", "surface_alt", "muted", "accent", "accent_fg")
    )
    css = Gtk.CssProvider()
    css.load_from_data(
        f"""
    #atmosphere {{background:{bg};}}
    #atmosphere * {{font-family:Inter, sans-serif; color:{fg}; font-size:14px; text-shadow:none;}}
    #atmosphere button, #atmosphere entry {{background:{alt}; border:1px solid transparent;
        border-radius:11px; box-shadow:none; padding:8px 14px; min-height:18px;}}
    #atmosphere button:hover, #atmosphere button:focus, #atmosphere entry:focus {{
        border-color:{accent}; background:alpha({accent},.13);}}
    #atmosphere button#chosen {{border-color:{accent}; background:alpha({accent},.18);}}
    #atmosphere button#primary {{background:{accent};}}
    #atmosphere #primary label {{color:{ink}; font-weight:bold;}}
    #atmosphere #heading {{font-size:23px; font-weight:800;}}
    #atmosphere #degree {{font-size:36px; font-weight:300;}}
    #atmosphere #small {{color:{muted}; font-size:12px;}}
    #atmosphere #smallcaps {{font-size:11px; font-weight:800; letter-spacing:1.5px; color:{accent};}}
    #atmosphere #icon {{font-family:"JetBrainsMono Nerd Font"; font-size:23px; color:{accent};}}
    #atmosphere #days {{background:{alt}; border-radius:13px; padding:12px 4px;}}
    #atmosphere #thumb, #atmosphere #chosen {{padding:5px;}}
    #atmosphere #thumb label, #atmosphere #chosen label {{font-size:12px; font-weight:600;}}
    #atmosphere #close {{border-radius:22px; min-width:18px; padding:6px;}}
    #atmosphere switch:checked {{ background:{accent}; border-color:{accent}; }}
    #atmosphere #close label {{font-size:19px;}}
    """.encode()
    )
    screen = win.get_screen()
    Gtk.StyleContext.add_provider_for_screen(screen, css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 40)
    win.connect("destroy", lambda *_: Gtk.StyleContext.remove_provider_for_screen(screen, css))
    root = box(True, 0)
    win.add(root)
    mode = read(CACHE / "effective-mode") or "dark"
    file = (
        CACHE / "wallpaper"
        if weather.active()
        else ROOT / "themes/atmosphere/wallpapers" / mode / next(scenes(mode))[0]
    )
    cover = Gtk.Overlay()
    cover.add(art(file, width, 148 if width < 560 else 125))
    close = button("×", win.close, "close")
    close.set_halign(Gtk.Align.END)
    close.set_valign(Gtk.Align.START)
    close.set_margin_top(13)
    close.set_margin_end(13)
    cover.add_overlay(close)
    root.add(cover)
    body = box(True, 13)
    body.set_margin_start(22)
    body.set_margin_end(22)
    body.set_margin_top(18)
    body.set_margin_bottom(20)
    root.add(body)
    return win, body


def background(work, done):
    def run():
        try:
            result = work()
        except Exception as exc:
            GLib.idle_add(done, None, str(exc))
        else:
            GLib.idle_add(done, result, "")

    threading.Thread(target=run, daemon=True).start()


def choose(parent=None):
    win, body = window("Atmosphere · Location", 516, parent)
    body.add(label("ATMOSPHERE    /    LOCAL WEATHER", "smallcaps"))
    body.add(label("Where is your sky?", "heading"))
    body.add(label("Choose a city once to follow its weather and sunlight."))
    row = box()
    entry = Gtk.Entry(placeholder_text="City or latitude,longitude")
    row.pack_start(entry, True, True, 0)
    matches = box(True, 5)
    selected = []

    def select(place):
        selected.append(place)
        win.destroy()

    def show(rows, error):
        if not win.get_visible():
            return
        row.set_sensitive(True)
        for w in matches.get_children():
            w.destroy()
        if error:
            matches.add(
                label(
                    "Search unavailable. Check the city or enter coordinates."
                    if len(error) > 65
                    else error,
                    "small",
                )
            )
        for place in rows or []:
            item = button(place[0], lambda p=place: select(p))
            item.get_child().set_ellipsize(Pango.EllipsizeMode.END)
            item.get_child().set_max_width_chars(42)
            matches.add(item)
        matches.show_all()
        if rows:
            matches.get_children()[0].grab_focus()

    def search():
        query = entry.get_text()
        row.set_sensitive(False)
        for w in matches.get_children():
            w.destroy()
        matches.add(label("Looking up places…", "small"))
        matches.show_all()
        background(lambda: weather.places(query), show)

    entry.connect("activate", lambda *_: search())
    row.add(button("Search", search, "primary"))
    body.add(row)
    body.add(matches)
    body.add(
        label(
            "City searches use Open-Meteo and GeoNames. Only rounded\ncoordinates are sent for weather updates every 15 minutes.",
            "small",
        )
    )
    win.show_all()
    entry.grab_focus()
    Gtk.main()
    return selected[0] if selected else None


def panel():
    prefs, report = weather.reading()
    win, body = window("Atmosphere · Weather & scenes", 612)

    def apply(fn):
        body.set_sensitive(False)
        status.set_text("Updating the coast…")

        def finished(_, error):
            if win.get_visible():
                if error:
                    status.set_text(error)
                    body.set_sensitive(True)
                else:
                    win.destroy()

        background(fn, finished)

    def change():
        place = choose(win)
        if place:
            weather.configure(city=place[0], location=place[1], preview=None)
            apply(weather.refresh)

    header = box()
    info = box(True, 3)
    info.add(
        label(
            "ATMOSPHERE    /    " + ("OFFLINE" if report.get("offline") else "LOCAL WEATHER"),
            "smallcaps",
        )
    )
    city = label(prefs.get("city", "Weather"), "heading")
    city.set_max_width_chars(23)
    info.add(city)
    header.pack_start(info, True, True, 0)
    if "temp" in report:
        header.add(label(f"{report['temp']}°", "degree"))
    header.add(button("Location", change))
    body.add(header)
    if report.get("days"):
        idx = CONDITIONS.index(report["sky"])
        when = datetime.fromtimestamp(report["observed"]).strftime("%d %b · %H:%M")
        body.add(
            label(
                f"{LABELS[idx]}   ·   Feels like {report['feels']}°C   ·   {report['cloud']}% cloud   ·   {when}",
                "small",
            )
        )
        days = box()
        days.set_homogeneous(True)
        days.set_name("days")
        for i, (day, sky, low, high) in enumerate(report["days"]):
            item = box(True, 4)
            item.add(label("Today" if i == 0 and not report.get("offline") else day, "small", 0.5))
            item.add(label(ICONS[CONDITIONS.index(sky)], "icon", 0.5))
            item.add(label(f"{low}°  /  {high}°", "body", 0.5))
            item.set_tooltip_text(LABELS[CONDITIONS.index(sky)])
            days.add(item)
        body.add(days)
    else:
        body.add(label("No forecast yet. Sunlight still follows your location.", "small"))
    actions = box()
    pinned = prefs.get("preview")
    mode = read(CACHE / "effective-mode")
    name = (CACHE / "wallpaper").resolve().name
    phase = next((p for f, s, p in scenes(mode) if f == name), PHASES[mode][0])
    actions.pack_start(
        label(("MANUAL" if pinned else "AUTO") + "   /   " + phase.upper(), "smallcaps"), True, True, 0
    )
    actions.add(
        button(
            "Follow weather",
            lambda: apply(lambda: weather.preview("auto")),
            "primary" if pinned else "plain",
        )
    )
    body.add(actions)
    grid = Gtk.Grid(column_spacing=7, row_spacing=7, column_homogeneous=True)
    for i, (file, sky, _) in enumerate(s for s in scenes(mode) if s[2] == phase):
        tile = Gtk.Button()
        tile.set_name("chosen" if file == name else "thumb")
        content = box(True, 5)
        content.add(art(ROOT / "themes/atmosphere/wallpapers" / mode / file, 120, 53))
        content.add(label(LABELS[i], "body", 0.5))
        tile.add(content)
        tile.connect("clicked", lambda _, key=sky: apply(lambda: weather.preview(key)))
        grid.attach(tile, i % 4, i // 4, 1, 1)
    body.add(grid)
    settings = box()
    status = label("Choose a sky to pin it. Data by Open-Meteo.", "small")
    settings.pack_start(status, True, True, 0)
    settings.add(label("Motion"))
    toggle = Gtk.Switch(active=prefs.get("effects", True))
    toggle.connect("notify::active", lambda w, _: weather.configure(effects=w.get_active()))
    settings.add(toggle)
    body.add(settings)
    win.show_all()
    Gtk.main()
