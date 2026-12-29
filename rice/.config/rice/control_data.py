"""Control Center settings. Existing desktop tools own their respective state."""
from pathlib import Path
import json
import os
import re
import shutil
import subprocess
import tempfile

import quick_controls as quick

HOME = Path.home()
ROOT = HOME / ".config/rice"
CACHE = HOME / ".cache/rice"
LOOKS = HOME / ".local/state/rice/looks"
BIN = quick.BIN
IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".jxl"}
# Label, lower bound, upper bound, increment. Match the units in look.lua.
FIELDS = {
    "rounding": ("Corner radius", 0, 32, 1),
    "border_size": ("Border width", 0, 8, 1),
    "gaps_in": ("Inner gaps", 0, 30, 1),
    "gaps_out": ("Outer gaps", 0, 50, 1),
    "single_window_gaps_out": ("Single window gaps", 0, 50, 1),
    "active_opacity": ("Focused opacity", .65, 1, .005),
    "inactive_opacity": ("Unfocused opacity", .6, 1, .005),
    "blur_size": ("Blur size", 1, 12, 1),
    "shadow_range": ("Shadow range", 0, 30, 1),
    "anim_scale": ("Animation duration", .4, 2, .05),
    "popin": ("Opening scale", 50, 98, 1),
    "slide": ("Workspace slide", 1, 60, 1),
}


def read(path, default=""):
    try:
        return path.read_text().strip() or default
    except OSError:
        return default


def pairs(path):
    return dict(line.split("=", 1) for line in read(path).splitlines()
                if "=" in line and not line.startswith("#"))


def current():
    return read(CACHE/"theme-name")


def wallpaper_root(slug, mode):
    base = pairs(ROOT/"themes"/slug/"theme.conf").get("wallpaper_root")
    return (Path(base).expanduser() if base else HOME/"Pictures/walls") / mode


def wallpapers(folder):
    return sorted(p for p in folder.glob("*") if p.is_file() and p.suffix.lower() in IMAGES)


def import_image(source, folder):
    """Copy a chosen local image without replacing an existing wallpaper."""
    if source.suffix.lower() not in IMAGES or not source.is_file():
        raise ValueError("Choose an image file")
    folder.mkdir(parents=True, exist_ok=True)
    if source.parent.resolve() == folder.resolve():
        return source
    # Stage before publishing. The image stays inside the correct light/dark directory.
    with tempfile.NamedTemporaryFile(dir=folder) as temp:
        with source.open("rb") as original:
            shutil.copyfileobj(original, temp)
        temp.flush()
        for n in range(1000):
            dest = folder / (source.name if n == 0 else f"{source.stem}-{n}{source.suffix}")
            try:
                os.link(temp.name, dest)
                return dest
            except FileExistsError:
                continue
    raise FileExistsError("Too many images with this name")


def look_path(slug):
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", slug):
        raise ValueError("Choose a named theme to customize window settings")
    return LOOKS / (slug + ".env")


def look_values(slug):
    conf = pairs(ROOT/"themes"/slug/"theme.conf")
    if slug == "atmosphere" and current() == slug:
        conf.update({"look_"+k: v for k,v in pairs(CACHE/"atmosphere-look.env").items()})
    original = {k: float(conf["look_"+k]) for k in FIELDS if "look_"+k in conf}
    overrides = pairs(look_path(slug))
    values = original.copy()
    for k in original.keys() & overrides.keys():
        _, low, high, _ = FIELDS[k]
        try:
            v = float(overrides[k])
            if low <= v <= high:
                values[k] = v
        except ValueError:
            pass
    return original, values


def save_look(slug, values):
    path = look_path(slug)
    if current() != slug:
        raise RuntimeError("The theme changed. Refresh before editing window settings.")
    defaults, _ = look_values(slug)
    lines = []
    for key, val in values.items():
        _, low, high, step = FIELDS[key]
        if key not in defaults or not low <= val <= high or (step == 1 and int(val) != val):
            raise ValueError("Invalid window setting " + key)
        if abs(defaults[key] - val) > .00001:
            lines.append(f"{key}={val:g}\n")
    old = path.read_text() if path.exists() else ""

    def publish(content):
        if not content:
            path.unlink(missing_ok=True)
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as temp:
            temp.write(content)
        os.replace(temp.name, path)

    publish("".join(lines))
    try:
        quick.run("hyprctl", "reload", timeout=10)
    except (OSError, RuntimeError, subprocess.SubprocessError):
        publish(old)
        raise


def menus():
    bar = json.loads((HOME/".config/waybar/layouts.json").read_text())
    power = json.loads((HOME/".config/wlogout/layouts.json").read_text())
    launcher = sorted(p.stem for p in (HOME/".config/rofi/styles").glob("*.rasi"))
    style = "bar-style-perilune" if current() == "perilune" else "bar-style"
    return [
        ("Waybar", style, ("rice-bar", "style"), {k: k.title() for k in bar["profiles"]}),
        ("Rofi launcher", "rofi-style", ("rice-rofi", "--set"), {k: k.title() for k in launcher}),
        ("Power menu", "wlogout-layout", ("rice-logout", "--set"), {k: v["title"] for k, v in power.items()}),
    ]


def diagnostics():
    result = subprocess.run([BIN/"rice-doctor"], capture_output=True, text=True, timeout=60)
    return re.sub(r"\x1b\[[0-9;]*m", "", result.stdout + result.stderr).strip()


# Local overrides stay separate from both the shipped file and generated colors.
KITTY = HOME / ".config/kitty"
TERMINAL = {
    "font_size": ("Font size", tuple(str(i) for i in range(8, 25))),
    "window_padding_width": ("Window padding", ("0", "6", "10", "15 20", "20", "24", "32")),
    "cursor_shape": ("Cursor shape", ("beam", "block", "underline")),
    "cursor_trail": ("Cursor trail", ("0", "1", "2", "3", "4", "5")),
    "tab_bar_edge": ("Tab position", ("top", "bottom")),
    "tab_bar_style": ("Tab style", ("separator", "fade", "powerline", "slant", "hidden")),
}


def terminal_values():
    def options(path):
        pairs = {}
        for line in read(path).splitlines():
            parts = line.split(maxsplit=1)
            if len(parts) == 2 and parts[0] in TERMINAL:
                pairs[parts[0]] = parts[1].removesuffix(".0")
        return pairs
    default = options(KITTY/"kitty.conf")
    return default, default | options(KITTY/"rice-local.conf")


def save_terminal(values):
    defaults, _ = terminal_values()
    path = KITTY/"rice-local.conf"
    lines = []
    for key, value in values.items():
        if defaults.get(key) == value:
            continue
        if value not in TERMINAL[key][1]:
            raise ValueError("Unsupported terminal setting")
        lines.append(f"{key} {value}\n")
    if lines:
        with tempfile.NamedTemporaryFile("w", dir=KITTY, delete=False) as temp:
            temp.writelines(lines)
        os.replace(temp.name, path)
    else:
        path.unlink(missing_ok=True)
    quick.run("pkill", "-USR1", "-u", str(os.getuid()), "-x", "kitty", allowed=(0, 1))
