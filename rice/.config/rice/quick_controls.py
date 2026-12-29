"""Bounded desktop queries and explicit actions for Quick Settings."""
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

BIN = Path.home() / ".local/bin"
PROFILES = {"power-saver": "Power saver", "balanced": "Balanced", "performance": "Performance"}
AUDIO = {"volume": ("sink", "@DEFAULT_AUDIO_SINK@"), "mic": ("source", "@DEFAULT_AUDIO_SOURCE@")}


@dataclass(frozen=True)
class State:
    active: bool
    detail: str
    value: int | None = None
    profiles: tuple = ()


@dataclass(frozen=True)
class Device:
    title: str
    selected: bool
    command: tuple


def run(*args, timeout=3, allowed=(0,)):
    result = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                            timeout=timeout, env={**os.environ, "LC_ALL": "C.UTF-8"})
    if result.returncode not in allowed:
        raise RuntimeError(result.stderr.strip() or f"{Path(args[0]).name} failed")
    return result.stdout.strip()


def audio_state(key):
    text = run("wpctl", "get-volume", AUDIO[key][1])
    volume = round(float(text.split()[1])*100)
    muted = "[MUTED]" in text
    return State(not muted, "Muted" if muted else "On", volume)


def state(key):
    if key in AUDIO:
        return audio_state(key)
    if key == "brightness":
        value = int(run(BIN / "rice-brightness", "get", timeout=7))
        return State(True, "DP-3", value)
    if key == "wifi":
        radio = run("nmcli", "-t", "-f", "WIFI-HW,WIFI", "radio")
        if not radio.startswith("enabled:"):
            raise RuntimeError("Wi-Fi hardware unavailable")
        if radio != "enabled:enabled":
            return State(False, "Off")
        rows = run("nmcli", "-t", "-e", "no", "-f", "TYPE,STATE,CONNECTION", "device", "status")
        for row in rows.splitlines():
            if row.startswith("wifi:connected:"):
                return State(True, row.split(":", 2)[2])
        return State(True, "Not connected")
    if key == "bluetooth":
        info = run("bluetoothctl", "show")
        power = re.search(r"Powered:\s+(yes|no)", info)
        if not power:
            raise RuntimeError("No Bluetooth adapter")
        if power[1] == "no":
            return State(False, "Off")
        devices = paired("Connected")
        detail = devices[0][1] if len(devices) == 1 else f"{len(devices)} connected"
        return State(True, detail if devices else "On")
    if key == "night":
        if not shutil.which("hyprsunset"):
            raise RuntimeError("Night light unavailable")
        on = bool(run("pgrep", "-u", str(os.getuid()), "-x", "hyprsunset", allowed=(0, 1)))
    elif key == "dnd":
        status = run("swaync-client", "-D")
        if status not in ("true", "false"):
            raise RuntimeError("Notification service unavailable")
        on = status == "true"
    elif key == "awake":
        status = run("systemctl", "--user", "is-active", "rice-awake.service", allowed=(0, 3))
        on = status == "active"
    elif key == "power":
        names = re.findall(r"^\s*\*?\s*([a-z-]+):", run("powerprofilesctl", "list"), re.M)
        available = tuple(p for p in PROFILES if p in names)
        current = run("powerprofilesctl", "get")
        if current not in available:
            raise RuntimeError("No supported power profile")
        return State(True, current, profiles=available)
    else:
        raise ValueError(key)
    return State(on, "On" if on else "Off")


def change(key, value):
    if key == "power" and value in PROFILES:
        run("powerprofilesctl", "set", value)
    elif key == "brightness":
        run(BIN / "rice-brightness", "set", str(max(1, min(100, int(value)))), timeout=8)
    elif key in AUDIO:
        target = AUDIO[key][1]
        if isinstance(value, bool):
            run("wpctl", "set-mute", target, "0" if value else "1")
        else:
            run("wpctl", "set-volume", target, f"{max(0, min(100, int(value)))}%")
    elif key in ("wifi", "bluetooth"):
        tool = ("nmcli", "radio", "wifi") if key == "wifi" else ("bluetoothctl", "power")
        run(*tool, "on" if value else "off", timeout=8)
    elif key == "dnd":
        run("swaync-client", "-dn" if value else "-df")
    elif key == "awake":
        run("systemctl", "--user", "start" if value else "stop", "rice-awake.service")
    elif key == "night":
        if state("night").active != value:
            run(BIN / "rice-nightlight")
    else:
        raise ValueError(key)


def paired(kind):
    lines = run("bluetoothctl", "devices", kind)
    return re.findall(r"^Device ([0-9A-Fa-f:]{17}) (.+)$", lines, re.M)


def display_outputs():
    """Map unique monitor models to connectors for the GPU's Pro Audio sinks."""
    try:
        monitors = json.loads(run("hyprctl", "-j", "monitors", timeout=1))
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
        return {}
    models = [m.get("model") for m in monitors]
    return {m["model"]: m["name"] for m in monitors
            if m.get("model") and m.get("name") and models.count(m["model"]) == 1}


def devices(key):
    """List existing connections only. Pairing and credentials stay with the system tools."""
    if key == "wifi":
        lines = run("nmcli", "-t", "-e", "no", "-f", "TYPE,UUID,ACTIVE,NAME", "connection", "show")
        return [Device(name, active == "yes", ("nmcli", "-w", "12", "connection", "up", "uuid", uid))
                for kind, uid, active, name in (row.split(":", 3) for row in lines.splitlines())
                if kind == "802-11-wireless"]
    if key == "bluetooth":
        connected = dict(paired("Connected"))
        return [Device(name, addr in connected,
                       ("bluetoothctl", "disconnect" if addr in connected else "connect", addr))
                for addr, name in paired("Paired")]
    kind = AUDIO[key][0]
    current = run("pactl", "get-default-" + kind)
    rows = json.loads(run("pactl", "-f", "json", "list", kind + "s"))
    displays = display_outputs() if kind == "sink" else {}
    result = []
    for row in rows:
        if row["name"].endswith(".monitor"):
            continue
        title = row["description"]
        model = row.get("properties", {}).get("alsa.name")
        if model in displays:
            title = f"{model}  ·  {displays[model]}"
        result.append(Device(title, row["name"] == current,
                             ("pactl", "set-default-" + kind, row["name"])))
    return result
