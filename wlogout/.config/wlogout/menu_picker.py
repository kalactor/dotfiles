"""Choose a power-menu layout without arming the preview."""
from pathlib import Path
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, Gio, GLib, GdkPixbuf, Gtk, GtkLayerShell as Layer

import menu_art


class Picker:
    def __init__(self, layouts, current, default, items, colors, monitor):
        self.layouts, self.items, self.colors = layouts, items, colors
        self.keys = ["auto", *layouts]
        self.default = default
        self.result = None
        css = Gtk.CssProvider()
        css.load_from_path(str(Path(__file__).with_name("picker.css")))
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1
        )
        win = self.window = Gtk.Window(title="Power menu", name="picker", decorated=False)
        if Layer.is_supported():
            Layer.init_for_window(win)
            Layer.set_namespace(win, "rice-logout-picker")
            Layer.set_monitor(win, Gdk.Display.get_default().get_monitor(monitor[0]))
            Layer.set_layer(win, Layer.Layer.OVERLAY)
            Layer.set_exclusive_zone(win, -1)
            for edge in (Layer.Edge.LEFT, Layer.Edge.RIGHT, Layer.Edge.TOP, Layer.Edge.BOTTOM):
                Layer.set_anchor(win, edge, True)
            Layer.set_keyboard_mode(win, Layer.KeyboardMode.EXCLUSIVE)
        win.set_visual(win.get_screen().get_rgba_visual())
        win.connect("destroy", lambda *_: Gtk.main_quit())
        win.connect("key-press-event", self.key)
        win.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        win.connect("button-press-event", self.outside)

        self.panel = Gtk.Box(name="panel", orientation=Gtk.Orientation.VERTICAL,
                             halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER, spacing=18)
        win.add(self.panel)
        heading = Gtk.Box()
        heading.add(Gtk.Label(label="Power menu", name="heading"))
        heading.pack_end(Gtk.Label(label="Super + Shift + Backspace", name="hint"), False, False, 0)
        self.panel.add(heading)
        body = Gtk.Box(spacing=20)
        self.panel.add(body)
        self.list = Gtk.ListBox(activate_on_single_click=False, selection_mode=Gtk.SelectionMode.BROWSE)
        for key in self.keys:
            title = "Follow desktop theme" if key == "auto" else layouts[key]["title"]
            row = Gtk.Box(spacing=16)
            row.add(Gtk.Label(label=title))
            row.pack_end(Gtk.Label(label="✓" if key == current else ""), False, False, 0)
            self.list.add(row)
        self.list.connect("row-selected", self.show_preview)
        self.list.connect("row-activated", self.apply)
        body.add(self.list)

        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.title = Gtk.Label(name="title", xalign=0)
        self.description = Gtk.Label(name="hint", xalign=0)
        self.image = Gtk.Image()
        canvas = Gtk.Box(name="canvas", width_request=606, height_request=269)
        canvas.pack_start(self.image, True, True, 0)
        right.add(self.title)
        right.add(self.description)
        right.pack_start(canvas, True, True, 0)
        body.add(right)

        footer = Gtk.Box()
        footer.add(Gtk.Label(label="↑ ↓   Browse         Enter   Choose         Esc   Cancel", name="hint"))
        apply = Gtk.Button(label="Use and open", name="apply")
        apply.connect("clicked", self.apply)
        footer.pack_end(apply, False, False, 0)
        self.panel.add(footer)
        win.show_all()
        selected = self.list.get_row_at_index(self.keys.index(current))
        self.list.select_row(selected)
        selected.grab_focus()

    def show_preview(self, _, row):
        if row is None:
            return
        choice = self.keys[row.get_index()]
        name = self.default if choice == "auto" else choice
        spec = self.layouts[name]
        self.title.set_text(spec["title"] + ("  ·  Automatic" if choice == "auto" else ""))
        self.description.set_text(spec["description"])
        svg = menu_art.preview(name, spec, self.items[name], self.colors)
        stream = Gio.MemoryInputStream.new_from_bytes(GLib.Bytes.new(svg.encode()))
        self.image.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_stream_at_scale(stream, 566, 244, True))

    def apply(self, _, row=None):
        self.result = self.keys[(row or self.list.get_selected_row()).get_index()]
        self.window.destroy()

    def key(self, _, event):
        if event.keyval == Gdk.KEY_Escape:
            self.window.destroy()
        elif event.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            self.apply(None)
        else:
            return False
        return True

    def outside(self, _, event):
        rect = self.panel.get_allocation()
        # Row events use child-window coordinates. Compare in the toplevel.
        _, left, top = self.window.get_window().get_origin()
        x, y = event.x_root - left, event.y_root - top
        if not (rect.x <= x < rect.x + rect.width and rect.y <= y < rect.y + rect.height):
            self.window.destroy()


def pick(layouts, current, default, items, colors, monitor):
    if not Gtk.init_check()[0] or not Layer.is_supported():
        raise RuntimeError("Wayland layer shell unavailable")
    if monitor[1] < 960 or monitor[2] < 560:
        raise RuntimeError("Display too small for previews")
    try:
        picker = Picker(layouts, current, default, items, colors, monitor)
    except GLib.Error as error:
        raise RuntimeError(str(error)) from error
    Gtk.main()
    return picker.result
