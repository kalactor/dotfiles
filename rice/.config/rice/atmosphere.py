"""Weather selection, forecast cache and command line for the Cape Meridian theme."""

import argparse
import json
import random
import runpy
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from atmosphere_data import (
    CACHE,
    CONDITIONS,
    ICONS,
    LABELS,
    PHASES,
    REPORT,
    STATE,
    WALLS,
    condition,
    phase_at,
    scenes,
)
from widget_data import load, lock, read, write

BIN = Path.home() / ".local/bin"
MODE = BIN / "rice-mode"
FORECAST = "https://api.open-meteo.com/v1/forecast"
SEARCH = "https://geocoding-api.open-meteo.com/v1/search"
TTL = 900


def active():
    return read(CACHE / "theme-name") == "atmosphere" and read(CACHE / "theme-engine") == "static"


def coordinates(lat, lon):
    lat, lon = float(lat), float(lon)
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Enter latitude from −90 to 90 and longitude from −180 to 180.")
    return f"{lat:.2f},{lon:.2f}"


def request(endpoint, **params):
    with urlopen(endpoint + "?" + urlencode(params), timeout=6) as response:
        result = json.load(response)
    if not isinstance(result, dict) or result.get("error"):
        raise ValueError("No data from Open-Meteo")
    return result


def places(query):
    query = query.strip()
    if "," in query:
        parts = query.split(",")
        if len(parts) == 2:
            try:
                lat, lon = map(float, parts)
            except ValueError:
                pass
            else:
                return [("Custom location", coordinates(lat, lon))]
    if len(query) < 2:
        raise ValueError("Enter a city or latitude,longitude.")
    matches = request(SEARCH, name=query, count=6, language="en")
    rows = []
    for city in matches.get("results", []):
        label = ", ".join(
            dict.fromkeys(str(city[k]) for k in ("name", "admin1", "country") if city.get(k))
        )
        rows.append((label, coordinates(city["latitude"], city["longitude"])))
    if not rows:
        raise ValueError("City not found. Try the city name alone or use coordinates.")
    return rows


def configure(**changes):
    with lock(STATE):
        settings = load(STATE)
        settings.update(changes)
        write(STATE, settings)


def fetch(location):
    lat, lon = location.split(",")
    raw = request(
        FORECAST,
        latitude=lat,
        longitude=lon,
        timezone="auto",
        forecast_days=5,
        current="temperature_2m,apparent_temperature,weather_code,cloud_cover",
        daily="weather_code,temperature_2m_min,temperature_2m_max",
    )
    cur, daily = raw["current"], raw["daily"]
    days = []
    for i in range(5):
        date = datetime.fromisoformat(daily["time"][i])
        days.append(
            [
                date.strftime("%a"),
                condition(daily["weather_code"][i]),
                round(daily["temperature_2m_min"][i]),
                round(daily["temperature_2m_max"][i]),
            ]
        )
    cloud = round(cur["cloud_cover"])
    if not 0 <= cloud <= 100:
        raise ValueError("Invalid cloud cover")
    return dict(
        sky=condition(cur["weather_code"], cloud),
        temp=round(cur["temperature_2m"]),
        feels=round(cur["apparent_temperature"]),
        cloud=cloud,
        days=days,
    )


def update(location, previous, now):
    """Keep good readings through outages. Confirm dry changes across two samples."""
    old = previous if previous.get("location") == location else {}
    age = now - old.get("checked", -TTL)
    if 0 <= age < TTL:
        return old
    result = dict(old, location=location, checked=now)
    try:
        fresh = fetch(location)
    except (OSError, ValueError, TypeError, IndexError, KeyError, OverflowError):
        return dict(result, offline=True)
    sky = fresh["sky"]
    stable = old.get("stable")
    if (
        sky in ("clear", "fair", "cloudy")
        and stable
        and sky != stable
        and old.get("sky") != sky
        and now - old.get("observed", 0) < 3600
    ):
        sky = stable
    return dict(result, **fresh, stable=sky, offline=False, observed=now)


def reading():
    settings, report = load(STATE), load(REPORT)
    if report.get("location") != settings.get("location"):
        report = {}
    return settings, report


def payload():
    _, report = reading()
    if not report.get("sky"):
        return None, True
    i = CONDITIONS.index(report["sky"])
    icon = "󰖔" if i == 0 and read(CACHE / "effective-mode") == "dark" else ICONS[i]
    stale = report.get("offline") or time.time() - report["observed"] > TTL * 2
    tooltip = (
        f"{LABELS[i]} {report['temp']}°C\nFeels like: {report['feels']}°C"
        f"\nCloud cover {report['cloud']}%\nOpen-Meteo · Click for forecast"
    )
    return {"text": f"{icon} {report['temp']}", "tooltip": tooltip}, stale


def resolve(mode, now=None):
    # Called under wall.lock. This is the only path which polls the forecast.
    now = now or datetime.now().astimezone()
    settings, old = reading()
    location = settings["location"]
    lat, lon = map(float, location.split(","))
    solar = runpy.run_path(str(MODE))
    rise, setting, _ = solar["solar_events"](now.date(), lat, lon, solar["local_timezone"]())
    phase = phase_at(mode, now, rise, setting)
    report = update(location, old, now.timestamp())
    if report != old:
        write(REPORT, report)
    sky = settings.get("preview") or report.get("stable", "clear")
    temp = report.get("temp", 20)
    heat = "cold" if temp <= 2 else "hot" if temp >= 32 else "mild"
    filename = next(name for name, s, p in scenes(mode) if s == sky and p == phase)
    path = WALLS / mode / filename
    if not path.is_file():
        subprocess.run(
            [BIN / "rice-walls", "--install-bundled", "--theme", "atmosphere"],
            check=True,
            stdout=subprocess.DEVNULL,
        )
    if not path.is_file():
        raise ValueError("Missing Atmosphere artwork")
    # Hyprland reads these before the user’s personal overrides.
    blur, shadow, speed = {
        "fog": (9, 18, 1.22),
        "storm": (5, 24, 0.84),
        "snow": (7, 10, 1.18),
        "rain": (7, 17, 1.09),
        "showers": (6, 14, 0.96),
    }.get(sky, (5, 13, 1.03))
    look = CACHE / "atmosphere-look.env"
    text = f"blur_size={blur}\nshadow_range={shadow}\nanim_scale={speed}\n"
    if read(look) != text.strip():
        solar["write_text"](look, text)
    return path, heat


def refresh():
    if active():
        subprocess.run([MODE, "tick"], check=True)


def preview(sky):
    if not active():
        raise ValueError("Select Atmosphere first")
    configure(preview=None if sky == "auto" else sky)
    refresh()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("setup", "panel", "status", "auto", "next", "prev", "random"):
        sub.add_parser(action)
    sub.add_parser("resolve").add_argument("mode", choices=PHASES)
    sub.add_parser("preview").add_argument("sky", choices=CONDITIONS)
    sub.add_parser("effects").add_argument("switch", choices=("on", "off"))
    sub.add_parser("location").add_argument("query", nargs="?")
    args = parser.parse_args()
    prefs, report = reading()
    if args.action == "resolve":
        path, heat = resolve(args.mode)
        print(f"{path}\t{heat}")
    elif args.action == "status":
        print(json.dumps({"active": active(), "settings": prefs, "report": report}, indent=2))
    elif args.action in ("setup", "location"):
        if args.action == "setup" and prefs.get("location"):
            return
        if getattr(args, "query", None):
            matches = places(args.query)
            if len(matches) != 1:
                raise ValueError("Multiple matches. Open rice-atmosphere location to choose a city.")
            selected = matches[0]
        else:
            from atmosphere_ui import choose

            selected = choose()
            if not selected:
                sys.exit(2)
        configure(city=selected[0], location=selected[1], preview=None)
        if args.action == "location":
            refresh()
    elif args.action == "effects":
        configure(effects=args.switch == "on")
    elif args.action == "panel":
        if not active():
            raise ValueError("Select Atmosphere first")
        from atmosphere_ui import panel

        panel()
    elif args.action in ("next", "prev", "random"):
        sky = prefs.get("preview") or report.get("stable", "clear")
        idx = CONDITIONS.index(sky)
        preview(
            random.choice(CONDITIONS)
            if args.action == "random"
            else CONDITIONS[(idx + (1 if args.action == "next" else -1)) % len(CONDITIONS)]
        )
    else:
        preview(getattr(args, "sky", "auto"))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as error:
        sys.exit(f"Atmosphere: {error}")
