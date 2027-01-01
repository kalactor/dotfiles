"""Choose a Waybar stylesheet with local GTK previews of the current palette."""

from datetime import datetime
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GLib, Gtk, GtkLayerShell as Layer

ROOT = Path(__file__).parent


def stylesheet(name):
    css = Gtk.CssProvider()
    css.load_from_path(str(ROOT / name))
    return css


def preview(profile, icon, now):
    """Use the same widget names, classes and CSS as Waybar, with sample data."""
    # Keep previews passive. The entire strip belongs to its list row.
    cover = Gtk.EventBox(above_child=True, visible_window=False)
    bar = Gtk.Box(name="waybar", valign=Gtk.Align.CENTER)
    cover.add(bar)
    content = Gtk.Box(hexpand=True)
    bar.add(content)

    def section(side):
        box = Gtk.Box()
        box.get_style_context().add_class("modules-" + side)
        return box

    def module(parent, name, text, *classes):
        label = Gtk.Label(name=name, label=text)
        for cls in ("module", *classes):
            label.get_style_context().add_class(cls)
        parent.add(label)

    left = section("left")
    content.pack_start(left, False, False, 0)
    module(left, "custom-theme", icon)
    workspaces = Gtk.Box(name="workspaces")
    left.add(workspaces)
    for number in ("1", "2", "3"):
        button = Gtk.Button(label=number.zfill(2) if profile in ("perilune", "receiver") else number, can_focus=False)
        if number == "2":
            button.get_style_context().add_class("active")
        workspaces.add(button)
    module(left, "custom-mpris", "", "empty")

    center = section("center")
    content.set_center_widget(center)
    module(center, "clock", now.strftime("%a, %d %b"), "date")
    module(center, "clock", now.strftime("%H:%M"))
    if profile == "perilune":
        module(center, "custom-luna", "◐  50%")
    module(center, "custom-weather", "󰖕 18°")

    right = section("right")
    content.pack_end(right, False, False, 0)
    module(right, "custom-notification", "󰂜", "none")
    module(right, "pulseaudio", "\u200250%")
    module(right, "network", "󰤨")
    module(right, "custom-mode", "")
    tools = Gtk.Box(name="tools")
    right.add(tools)
    module(tools, "custom-memory", "", "tools", "normal")
    module(right, "custom-quick", "")
    module(right, "custom-power", "")

    # A provider on the screen would make the last profile style every row.
    css = stylesheet(f"style-{profile}.css")

    def style(widget):
        widget.get_style_context().add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_USER + 2)
        if isinstance(widget, Gtk.Container):
            widget.foreach(style)

    style(bar)
    return cover


class Picker:
    def __init__(self, choices, current, default, icon, height):
        self.result = None
        self.choices = choices
        self.window = Gtk.Window(title="Waybar style", name="style-picker", decorated=False)
        if Layer.is_supported():
            Layer.init_for_window(self.window)
            Layer.set_namespace(self.window, "rice-bar-picker")
            Layer.set_layer(self.window, Layer.Layer.OVERLAY)
            Layer.set_exclusive_zone(self.window, -1)
            for edge in (Layer.Edge.LEFT, Layer.Edge.RIGHT, Layer.Edge.TOP, Layer.Edge.BOTTOM):
                Layer.set_anchor(self.window, edge, True)
            Layer.set_keyboard_mode(self.window, Layer.KeyboardMode.EXCLUSIVE)
        self.window.set_visual(self.window.get_screen().get_rgba_visual())
        self.window.connect("destroy", lambda *_: Gtk.main_quit())
        self.window.connect("key-press-event", self.key)
        self.window.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.window.connect("button-press-event", self.outside)

        self.panel = Gtk.Box(name="style-panel", orientation=Gtk.Orientation.VERTICAL,
                             halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        self.window.add(self.panel)
        header = Gtk.Box(name="style-header")
        header.add(Gtk.Label(label="Waybar style", name="style-title"))
        header.pack_end(Gtk.Label(label="Super + Alt + B", name="shortcut"), False, False, 0)
        self.panel.add(header)

        self.list = Gtk.ListBox(activate_on_single_click=False)
        self.list.set_selection_mode(Gtk.SelectionMode.BROWSE)
        self.list.connect("row-activated", self.apply)
        now = datetime.now()
        for key in choices:
            name = "Follow desktop theme" if key == "auto" else key.title()
            row = Gtk.ListBoxRow()
            row.get_accessible().set_name(name)
            box = Gtk.Box(spacing=10)
            box.add(Gtk.Label(label="✓" if key == current else "", name="active-mark"))
            title = Gtk.Label(label=name, name="style-name", xalign=0)
            if key == "auto":
                box.add(title)
                box.pack_end(Gtk.Label(label=default.title(), name="default-style"), False, False, 0)
            else:
                title.set_size_request(92, -1)
                box.add(title)
                box.pack_start(preview(key, icon, now), True, False, 0)
            row.add(box)
            self.list.add(row)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_min_content_width(854)
        scroll.set_max_content_height(height - 196)
        scroll.set_propagate_natural_height(True)
        scroll.add(self.list)
        self.panel.add(scroll)

        footer = Gtk.Box(name="style-footer", spacing=10)
        footer.add(Gtk.Label(label="↑ ↓   Select     ·     Enter   Apply     ·     Esc   Cancel", name="style-hint"))
        apply = Gtk.Button(label="Apply style", name="style-apply")
        apply.connect("clicked", self.apply)
        footer.pack_end(apply, False, False, 0)
        cancel = Gtk.Button(label="Cancel")
        cancel.connect("clicked", lambda *_: self.window.destroy())
        footer.pack_end(cancel, False, False, 0)
        self.panel.add(footer)
        self.window.show_all()
        self.select(choices.index(current))

    def select(self, index):
        row = self.list.get_row_at_index(index)
        self.list.select_row(row)
        row.grab_focus()

    def key(self, _, event):
        key = event.keyval
        if key == Gdk.KEY_Escape:
            self.window.destroy()
        elif key in (Gdk.KEY_Up, Gdk.KEY_Down):
            index = self.list.get_selected_row().get_index()
            self.select((index + (1 if key == Gdk.KEY_Down else -1)) % len(self.choices))
        elif key in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and not isinstance(self.window.get_focus(), Gtk.Button):
            self.apply()
        else:
            return False
        return True

    def apply(self, *_):
        self.result = self.choices[self.list.get_selected_row().get_index()]
        self.window.destroy()

    def outside(self, _, event):
        rect = self.panel.get_allocation()
        if event.window == self.window.get_window() and not (
            rect.x <= event.x < rect.x + rect.width and rect.y <= event.y < rect.y + rect.height
        ):
            self.window.destroy()


def pick(choices, current, default, icon):
    if not Gtk.init_check()[0] or not Layer.is_supported():
        raise RuntimeError("Wayland layer shell unavailable")
    display = Gdk.Display.get_default()
    screens = [display.get_monitor(i).get_geometry() for i in range(display.get_n_monitors())]
    if any(s.width < 940 or s.height < 480 for s in screens):
        raise RuntimeError("Display too small for a full bar preview")
    try:
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), stylesheet("bar_picker.css"), Gtk.STYLE_PROVIDER_PRIORITY_USER + 1
        )
        picker = Picker(choices, current, default, icon, min(s.height for s in screens))
    except GLib.Error as error:
        raise RuntimeError(str(error)) from error
    Gtk.main()
    return picker.result
