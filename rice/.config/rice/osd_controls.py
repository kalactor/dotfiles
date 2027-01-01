"""Ordered hardware changes and lightweight theme data for the desktop OSD."""
from dataclasses import dataclass
import os
from pathlib import Path
import re

from quick_controls import AUDIO, BIN, State, audio_state, run

CACHE = Path.home() / ".cache/rice"
ACTIONS = {"volume", "volume-up", "volume-down", "volume-mute", "mic", "mic-mute",
           "brightness", "brightness-up", "brightness-down"}
DEFAULTS = dict(surface="142019", surface_alt="1a2820", surface_fg="ede3ce",
                accent="8fd6b8", info="8fc4d9", warning="e8a36b", danger="e0707c")


@dataclass(frozen=True)
class Theme:
    colors: dict
    radius: float
    speed: float
    receiver: bool = False


def theme(cache=CACHE):
    def read(name):
        try:
            return (cache / name).read_text()
        except OSError:
            return ""

    values = dict(re.findall(r"^(\w+)=#([0-9a-fA-F]{6})$", read("colors.env"), re.M))
    colors = {k: tuple(v/255 for v in bytes.fromhex(values.get(k, default)))
              for k, default in DEFAULTS.items()}
    look = dict(re.findall(r"^(\w+)=([0-9]+(?:\.[0-9]+)?)$", read("look.env"), re.M))
    radius = min(30, float(look.get("rounding", 12))*1.8)
    speed = max(.5, min(1.5, float(look.get("anim_scale", 1))))
    return Theme(colors, radius, speed, read("theme-name").strip() == "shortwave")


def last_brightness():
    # Only used for immediate visual feedback. The actual adjustment always
    # starts from a fresh hardware reading, including after a monitor swap.
    try:
        value = int((Path(os.environ["XDG_RUNTIME_DIR"]) / "rice-brightness.percent").read_text())
        if 0 <= value <= 100:
            return value
    except (OSError, KeyError, ValueError):
        pass
    return None


def predict(value, steps):
    if value is not None:
        for step in steps:
            value = min(100, max(1, value + (5 if step == "+" else -5)))
    return value


def change(kind, steps):
    if kind == "brightness":
        args = ("adjust", steps) if steps else ("get",)
        level = int(run(BIN / "rice-brightness", *args, timeout=10))
        return State(True, "DP-3", level)
    target = AUDIO[kind][1]
    if steps == "mute":
        run("wpctl", "set-mute", target, "toggle")
    elif steps:
        run("wpctl", "set-volume", "-l", "1.0", target, f"{len(steps)*5}%{steps[0]}")
    return audio_state(kind)


def enqueue(queue, action):
    """Combine queued key repeats without reordering mute or direction changes."""
    kind, _, op = action.partition("-")
    step = {"up": "+", "down": "-", "mute": "mute", "": ""}[op]
    if queue and step in ("+", "-"):
        previous, steps = queue[-1]
        if previous == kind and (kind == "brightness" or steps.startswith(step)):
            queue[-1] = kind, steps + step
            return
    queue.append((kind, step))
