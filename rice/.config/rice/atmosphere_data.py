"""Shared scene names, weather data and color direction for Atmosphere."""

from pathlib import Path

ROOT = Path.home() / ".config/rice"
STATE = Path.home() / ".local/state/rice/atmosphere.json"
CACHE = Path.home() / ".cache/rice"
REPORT = CACHE / "atmosphere.json"
WALLS = Path.home() / "Pictures/walls/atmosphere"
CONDITIONS = ("clear", "fair", "cloudy", "fog", "rain", "storm", "snow", "showers")
LABELS = ("Clear", "Partly cloudy", "Overcast", "Fog", "Rain", "Thunderstorm", "Snow", "Showers")
ICONS = ("󰖙", "󰖕", "󰖐", "󰖑", "󰖗", "󰙾", "󰖘", "󰖖")
PHASES = {"light": ("day", "dawn", "sunset"), "dark": ("night", "twilight")}


def scenes(mode):
    for i, phase in enumerate(PHASES[mode]):
        for j, sky in enumerate(CONDITIONS):
            yield f"{i * len(CONDITIONS) + j + 1:02}-{sky}-{phase}.webp", sky, phase


def condition(code, cloud=None):
    if code in (95, 96, 99):
        return "storm"
    if code in (71, 73, 75, 77, 85, 86):
        return "snow"
    if code in (80, 81, 82):
        return "showers"
    if code in (51, 53, 55, 56, 57, 61, 63, 65, 66, 67):
        return "rain"
    if code in (45, 48):
        return "fog"
    if code not in (0, 1, 2, 3):
        raise ValueError("Unknown weather code")
    if cloud is not None:
        return "cloudy" if cloud >= 85 else "fair" if cloud >= 26 else "clear"
    return ("clear", "fair", "fair", "cloudy")[code]


def phase_at(mode, now, rise, setting):
    if rise and setting:
        morning = (now - rise).total_seconds() / 60
        evening = (setting - now).total_seconds() / 60
        if mode == "light":
            if 0 <= morning < 75:
                return "dawn"
            if 0 <= evening < 75:
                return "sunset"
        elif -45 <= morning < 0 or -45 <= evening < 0:
            return "twilight"
    return PHASES[mode][0]


# Top sky, low sky, horizon light, distant mountain, close ridge, sea, ink, illuminated face.
SKY = {
    "day": "237ab1 93d8e1 fff0c3 73a1ad 275879 369bb1 112f42 ffc86a",
    "dawn": "637db3 f9af98 ffe9af cd8983 644d75 b87a86 261f44 ffc481",
    "sunset": "47488c f58667 ffca71 c45155 632f56 ae5264 211935 ffa236",
    "twilight": "22204e 8069ae f3968b 83558a 393567 564c8a 100f2b f38174",
    "night": "060e28 173e71 50a0b0 255179 152f55 15416b 070f23 69a5be",
}
WEATHER = {
    "clear": (0, ""),
    "fair": (0.13, "4b6393 989ec1 e4c598 9084a0 374573 516893 151b3c d89265"),
    "cloudy": (0.73, "4c6077 aeb9bd f0dfbd 81939a 475868 637b8a 1e2939 f4ba83"),
    "fog": (0.89, "94a8a2 ced1bd ffeaca 99aaa3 597879 83a3a0 203a46 e1b67a"),
    "rain": (0.84, "132d49 466981 8ac5bf 43657d 254958 25516a 0a2332 82ada6"),
    "storm": (0.88, "211b3b 514170 bb94bc 5d4d75 2f274b 433b69 100e24 b291dd"),
    "snow": (0.89, "607da0 c2d8e3 ffe8db a1afc4 556780 718fa4 1b2943 ffc09e"),
    "showers": (0.59, "1f5868 529997 f3d69c 668e8a 245357 30787b 102f37 e9bd5c"),
}


def tint(base, mode, filename, heat, mix):
    """Choose inks from the print, then let rice-contrast enforce readability."""
    sky, phase = next(
        ((sky, p) for name, sky, p in scenes(mode) if name == filename), ("clear", PHASES[mode][0])
    )
    alpha, weather = WEATHER[sky]
    hues = ["#" + c for c in SKY[phase].split()]
    if alpha:
        hues = [mix(a, "#" + b, alpha) for a, b in zip(hues, weather.split())]
    high, low, horizon, far, ridge, sea, ink, gold = hues
    light = mode == "light"
    accent = mix(ridge, sea, 0.44) if light else mix(low, horizon, 0.66)
    second = mix("#a63224", ink, 0.30) if light else mix(gold, "#ffbc72", 0.62)
    if heat == "cold":
        second = mix(second, "#21539a" if light else "#9adbff", 0.67)
    elif heat == "hot":
        accent = mix(accent, "#b83c1e" if light else "#ff9960", 0.62)
    bg = mix("#fffdfa", low, 0.11) if light else mix("#050b17", ink, 0.60)
    fg = mix("#061220", ink, 0.61) if light else mix("#fffaf0", horizon, 0.14)
    # Leave headroom for tinted notification buttons and the inset Rofi search field.
    accent = mix(
        accent, "#03162f" if light else "#e3faff", (0.31 if sky == "fog" else 0.24) if light else 0.49
    )
    second = mix(second, "#260d20" if light else "#ffedcf", 0.19 if light else 0.31)
    # Start from the ANSI slots only. Derive surfaces and status colors together.
    result = {f"color{i}": base[f"color{i}"] for i in range(16)}
    result.update(
        background=bg,
        foreground=fg,
        cursor=second,
        accent=accent,
        accent_alt=second,
        bar_bg=mix(bg, sea, 0.085),
        color4=accent,
        color5=second,
        color6=mix(accent, sea, 0.40),
    )
    return result
