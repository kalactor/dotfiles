"""Desktop widget preferences, theme placement and shared Waybar weather."""
from contextlib import contextmanager
from dataclasses import dataclass
import fcntl
import html
import json
import os
from pathlib import Path
import re
import subprocess
import time

ROOT = Path.home() / ".config/rice"
CACHE = Path.home() / ".cache/rice"
STATE = Path.home() / ".local/state/rice/widgets.json"
ITEMS = ("clock", "weather", "music", "system")
# One position per default wallpaper, dark then light. The lunar clock has
# a reserved column, and its companion strip sits beneath it.
POSITIONS = {
    "shortwave": ("tl", "tl"),
    "atmosphere": ("tl", "tl"),
    "perilune": ("lunar", "lunar"), "night-riviera": ("bl", "tl"),
    "lamplight": ("tr", "br"), "marginalia": ("tl", "tr"), "gruvbox": ("tl", "br"),
    "phosphor": ("tl", "tr"), "blueprint": ("tr", "bl"),
    "alpenglow": ("bl", "tl"), "abyssal": ("tr", "br"),
    "provence": ("br", "tl"), "dune": ("bl", "bl"),
    "sumi": ("tl", "bl"), "karesansui": ("bl", "bl"), "yozakura": ("tl", "tl"),
    "bauhaus": ("tl", "tl"), "vermeer": ("tl", "tr"),
    "gulf": ("tl", "tl"), "redbull": ("tr", "tl"), "mclaren": ("tl", "tr"),
}


def read(path):
    try:
        return path.read_text().strip()
    except OSError:
        return ""


def load(path):
    try:
        value = json.loads(read(path))
        return value if isinstance(value, dict) else {}
    except ValueError:
        return {}


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    with tmp.open("w") as out:
        os.fchmod(out.fileno(), 0o600)
        json.dump(value, out, ensure_ascii=False)
        out.write("\n")
    tmp.replace(path)


@contextmanager
def lock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix(".lock").open("a") as file:
        fcntl.flock(file, fcntl.LOCK_EX)
        yield


def theme():
    slug = read(CACHE / "theme-name")
    return slug if slug in POSITIONS else "desktop"


def title(slug):
    conf = read(ROOT/"themes"/slug/"theme.conf")
    return next((line[5:] for line in conf.splitlines() if line.startswith("name=")), "Desktop")


def preferences(slug, state):
    items = state.get(slug, list(ITEMS))
    if not isinstance(items, list):
        items = ITEMS
    return state.get("visible", True) is not False, [k for k in ITEMS if k in items]


def change(slug, state, action):
    visible, items = preferences(slug, state)
    if action in ITEMS:
        if action in items:
            items.remove(action)
        else:
            items.append(action)
        state[slug] = items
    elif action == "reset":
        state.pop(slug, None)
        state["visible"] = True
    elif action in ("toggle", "on", "off"):
        state["visible"] = (not visible or not items) if action == "toggle" else action == "on"
        if state["visible"] and not items:
            state.pop(slug, None)
    else:
        raise ValueError(action)


def layers(slug, state):
    visible, items = preferences(slug, state)
    if not visible:
        return False, []
    lunar = slug == "perilune" and "clock" in items
    if lunar:
        items.remove("clock")
    return lunar, items


@dataclass(frozen=True)
class Weather:
    icon: str
    temp: str
    condition: str
    detail: str


def parse_weather(payload):
    if not isinstance(payload, dict) or not all(isinstance(payload.get(k), str) for k in ("text", "tooltip")):
        raise ValueError("Invalid weather response")
    icon, temp = payload["text"].strip().rsplit(maxsplit=1)
    if not re.fullmatch(r"[+-]?\d{1,3}", temp):
        raise ValueError("Invalid temperature")
    lines = payload["tooltip"].splitlines()
    if not lines:
        raise ValueError("Empty weather tooltip")
    condition = html.unescape(re.sub(r"<[^>]*>|\s+[+-]?\d+°.*$", "", lines[0])).strip()
    detail = next((line.replace("Feels Like:", "Feels like") for line in lines if line.startswith("Feels Like:")), "")
    return Weather(icon, temp + "°", condition, detail)


def weather():
    """Use the same sample for Waybar and widgets, including after a mode switch."""
    if theme() == "atmosphere":
        from atmosphere import payload
        return payload()
    path = CACHE / "widget-weather.json"
    with lock(path):
        location = subprocess.check_output([Path.home()/".local/bin/rice-mode", "location"],
                                           timeout=3, text=True).strip()
        saved = load(path)
        age = time.time() - path.stat().st_mtime if path.exists() else float("inf")
        previous = saved.get("payload") if saved.get("location") == location and 0 <= age < 7200 else None
        if previous:
            try:
                parse_weather(previous)
            except ValueError:
                previous = None
            else:
                if age < 840:
                    return previous, False
        try:
            raw = subprocess.check_output(["wttrbar", "--location", location, "--nerd"],
                                          timeout=12, stderr=subprocess.DEVNULL, text=True)
            payload = json.loads(raw)
            parse_weather(payload)
        except (OSError, ValueError, subprocess.SubprocessError):
            return previous, True
        write(path, {"location": location, "payload": payload})
        return payload, False
