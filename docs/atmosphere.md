# Atmosphere

[Home](../README.md) · [Theme gallery](themes.md#atmosphere) · [Wallpaper collection](../rice/.config/rice/themes/atmosphere/wallpapers/)

One lighthouse, eight kinds of weather and five times of day. The 40 Cape Meridian prints are bundled at 2560 × 1440. The landscape stays in place as the light changes over the bay.

[![The lighthouse from dawn to night in sunshine, fog, showers, thunderstorms and snow](../assets/features/atmosphere-coast.webp)](../assets/features/atmosphere-coast.webp)

## Set up once

1. Open **Super + Shift + T → Nature → Atmosphere**, or run `theme-set atmosphere`. The first selection opens a location search. Cancel before selecting a result to keep your existing theme.
2. Enter your city, press Enter and choose the correct region. For offline setup, enter decimal coordinates such as `52.52,13.41` and choose **Custom location**.
3. Choose **Auto** in Control Center for the full day cycle. Fixed light and dark modes still follow the weather. Click the Waybar weather reading, press **Super + F8** or choose **Weather & scenes** in Control Center to open the forecast.

The [standard installation](installation.md) includes the user service and solar timer. Existing installations need to link the new files in `bin` and `systemd`, run `systemctl --user daemon-reload` and ensure `rice-sun.timer` is enabled.

## Weather and scenes

![The Atmosphere weather panel with an example five-day forecast and eight weather choices](../assets/features/atmosphere.webp)

**Location** changes the saved city. Select a thumbnail to pin a type of weather through the day. **Follow weather** resumes automatic selection. The forecast always shows the reported conditions, even with a scene pinned. **Motion** toggles the optional rain, snow, stars, cloud and mist layer and the wallpaper crossfade. Motion pauses when a visible workspace is fullscreen or all monitors are asleep.

| Command | Effect |
|---|---|
| `rice-atmosphere panel` | Open the forecast, scene picker and motion control |
| `rice-atmosphere location` | Search again or use coordinates |
| `rice-atmosphere preview snow` | Pin snow while Atmosphere is active |
| `rice-atmosphere auto` | Return to local weather |
| `rice-atmosphere effects off` | Turn off motion. Use `on` to restore it |
| `rice-atmosphere status` | Print settings and cached weather, including location |
| `rice-mode auto` | Follow sunrise and sunset |
| `rice-mode tick` | Check the current scene, respecting the weather cache |

**Super + F6**, **Super + Shift + F6** and **Super + F7** pin the next, previous or a random condition. The available names are `clear`, `fair`, `cloudy`, `fog`, `rain`, `storm`, `snow` and `showers`. To use a personal wallpaper, switch themes first.

## How the desktop follows the sky

- The existing solar timer checks the scene every five minutes and on resume. Dawn and sunset occupy the first and last 75 minutes of daylight. Twilight extends 45 minutes outside daylight. At polar extremes the theme uses the available day or night mode.
- A weather request is due every 15 minutes while active. Cloud cover separates clear, partly cloudy and overcast skies. Dry changes require confirmation on the following sample. Rain, fog, storms, showers and snow apply on the first reading. A failed request preserves the previous scene for the same location. With no cached forecast the sky starts clear.
- The coast determines terminal and interface colors. Rounded temperatures at or below 2°C cool the secondary accent. At or above 32°C the primary accent warms. Fog, rain, showers, snow and storms also change blur, shadow range and animation speed. Personal window overrides take priority.
- Repeated checks of the same scene and temperature band skip theme regeneration. Background weather changes leave GTK settings windows open. Some applications pick up new colors when reopened. An [installed Rice greeter](../system/sddm/README.md) uses the last synchronized scene on its next start.

## Location and privacy

[Open-Meteo city search](https://open-meteo.com/en/docs/geocoding-api) uses GeoNames data. Entering coordinates skips the city search. The [weather service](https://open-meteo.com/en/docs) receives coordinates rounded to two decimal places and the usual network request information. Waybar and the widget reread the local cache within a minute. Weather is model-based and can differ from the view outside. No API key is required for personal use.

The city, rounded coordinates and preferences live in `~/.local/state/rice/atmosphere.json`. The forecast is cached in `~/.cache/rice/atmosphere.json`. Neither file belongs in Git. Use **Location** to update the city when you travel. Switching away stops Atmosphere polling and restores the other themes’ solar and weather location.

## Maintenance

The [art renderer](../scripts/atmosphere_art.py) uses Pillow and NumPy. Run `python3 scripts/atmosphere_art.py` to rebuild the prints or pass a single filename such as `05-rain-day.webp`. This replaces repository artwork. `rice-walls --install-bundled --theme atmosphere` only copies missing files.

If animation is missing, check `systemctl --user status rice-atmosphere.service` in Hyprland. The wallpaper, forecast and palettes work independently of the motion layer.
