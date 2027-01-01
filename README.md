# ![Hyprland dotfiles by Kalactor for Arch Linux and Wayland](assets/banner/hyprland.svg)

<p align="center">
  <a href="docs/installation.md"><strong>Install</strong></a> ·
  <a href="docs/themes.md"><strong>21 themes</strong></a> ·
  <a href="#atmosphere">Atmosphere</a> ·
  <a href="docs/features.md">Desktop tour</a> ·
  <a href="docs/shortcuts.md">Shortcuts</a> ·
  <a href="docs/customization.md">Customize</a> ·
  <a href="docs/troubleshooting.md">Troubleshoot</a>
</p>

A personal **Arch Linux + Hyprland** desktop with 21 themes, each drawn for daylight and after dark. Pick a theme once and let sunrise and sunset change the wallpaper, terminal, bar, menus, widgets and lock screen together.

[![Perilune at night with a lunar clock, a three-part Waybar and a strip of weather, music and system widgets](assets/themes/perilune-dark.webp)](docs/themes.md#perilune)

**Perilune** uses lunar relief from NASA’s [CGI Moon Kit](https://svs.gsfc.nasa.gov/4720/). The clock estimates the current phase. Click the percentage in Waybar to open the lunar calendar. [How the artwork was made →](rice/.config/rice/themes/perilune/README.md)

## Choose a desktop

| [Lamplight](docs/themes.md#lamplight) · alpine mornings | [McLaren F1](docs/themes.md#mclaren-f1) · papaya and carbon |
|:---:|:---:|
| [![Lamplight in daylight with mountains and a lakeside cabin](assets/themes/lamplight-light.webp)](assets/themes/lamplight-light.webp) | [![McLaren F1 at night under a beam of orange light](assets/themes/mclaren-dark.webp)](assets/themes/mclaren-dark.webp) |
| **[Sumi](docs/themes.md#sumi)** · ink and vermilion | **[Blueprint](docs/themes.md#blueprint)** · drafting paper and wireframes |
| [![Sumi in daylight with cranes and an ink wash of Mount Fuji](assets/themes/sumi-light.webp)](assets/themes/sumi-light.webp) | [![Blueprint at night with technical drawings](assets/themes/blueprint-dark.webp)](assets/themes/blueprint-dark.webp) |

**[Shortwave](docs/themes.md#shortwave)** pairs a morning listening room with a rainy night view. Its turntable spins during playback and the stereo meters respond to the sound from your speakers.

**[Browse all 42 light and dark previews →](docs/themes.md)** Each entry includes the palettes, default layouts, window geometry, motion and activation command. The 1920 × 1080 previews use the desktop’s GTK renderers with sample data. [Preview method and artwork credits](docs/credits.md)

## Atmosphere

The Cape Meridian lighthouse stays in place as fog rolls across the bay, showers clear and the lantern comes on at dusk. **Atmosphere** pairs eight weather conditions with five times of day for **40 bundled wallpapers** at 2560 × 1440.

| [The coast from dawn to night](assets/features/atmosphere-coast.webp) | [Five-day forecast and scene controls](assets/features/atmosphere.webp) |
|:---:|:---:|
| [![Eight views of the same lighthouse in sunshine, fog, showers, thunderstorms and snow](assets/features/atmosphere-coast.webp)](assets/features/atmosphere-coast.webp) | [![Atmosphere panel showing a sample forecast, eight weather choices and the motion switch](assets/features/atmosphere.webp)](assets/features/atmosphere.webp) |

**Set it up once.** Press <kbd>Super</kbd> + <kbd>Shift</kbd> + <kbd>T</kbd> and choose **Nature → Atmosphere**, or run `theme-set atmosphere`. Search for your city and select the matching region. You can also enter coordinates. Choose **Auto** in Rice Control Center to follow local sunrise and sunset.

The sky sets the colors of Waybar, Kitty, menus and the lock screen. Temperature shifts the accents. Fog increases background blur and slows window transitions, while storms speed them up. Optional rain, snow, mist and stars pause when a window goes fullscreen.

**Try a different sky.** Click the weather in Waybar or press <kbd>Super</kbd> + <kbd>F8</kbd>. Pick a thumbnail to pin that weather, toggle **Motion** to turn effects on or off, or choose **Follow weather** to return to local conditions.

While Atmosphere is active, it checks Open-Meteo about every 15 minutes using rounded coordinates. If the connection drops, it keeps the last known weather and continues the daylight cycle.

[Light and dark desktop previews](docs/themes.md#atmosphere) · [Commands and setup](docs/atmosphere.md) · [Location and privacy](docs/atmosphere.md#location-and-privacy)

## Make it yours

Open **Rice Control Center** with <kbd>Super</kbd> + <kbd>Shift</kbd> + <kbd>,</kbd>. Preview a theme, import wallpaper, adjust window spacing, choose widgets or switch audio outputs. Window settings are saved per theme.

| [Rice Control Center](docs/features.md#rice-control-center) | [Quick Settings](docs/features.md#quick-settings) |
|:---:|:---:|
| [![Control Center open on the Perilune theme library](assets/features/control-center.webp)](assets/features/control-center.webp) | [![Quick Settings in Yozakura light and dark](assets/features/quick-settings.webp)](assets/features/quick-settings.webp) |

For a quick comparison press <kbd>Super</kbd> + <kbd>Shift</kbd> + <kbd>T</kbd>. Drag the divider to see both wallpapers. Press **Enter** to apply or **Esc** to leave the desktop unchanged.

<p align="center"><img src="assets/animations/compare.gif" width="750" alt="The Perilune theme picker sliding between daylight and earthshine"></p>

[Still image](assets/features/theme-picker.webp) · [Workspace overview](docs/features.md#workspace-overview) · [Terminal](docs/features.md#terminal) · [Lock screen](docs/features.md#lock-screen) · [SDDM login](docs/features.md#sddm)

## Get started

This is a GNU Stow configuration for an existing Arch installation. **Review the monitor names, autostart commands and existing files before linking anything.** The defaults target two stacked displays and use DDC/CI on DP-3. The SDDM theme is a separate system install.

```bash
git clone https://github.com/kalactor/dotfiles.git ~/dotfiles
cd ~/dotfiles
./tests/smoke.sh
```

Follow the **[installation guide](docs/installation.md)** for dependencies, a dry run, backups, first login and removal. Ten themes include both default wallpapers for offline use, including all 40 scenes for Atmosphere. Other themes may require [additional artwork](docs/credits.md).

Once installed, try these commands from Hyprland.

```bash
rice-center              # Open the desktop settings
theme-set lamplight      # Keep the current mode or schedule
rice-mode auto           # Follow local sunrise and sunset
rice-doctor              # Check the running desktop
```

| Shortcut | Action |
|---|---|
| <kbd>Super</kbd> + <kbd>A</kbd> | Launch an application |
| <kbd>Super</kbd> + <kbd>,</kbd> | Open Quick Settings |
| <kbd>Super</kbd> + <kbd>O</kbd> | Preview workspaces and move windows |
| <kbd>Super</kbd> + <kbd>W</kbd> | Show or hide desktop widgets |
| <kbd>Super</kbd> + <kbd>Alt</kbd> + <kbd>B</kbd> | Pick a Waybar style |
| <kbd>Super</kbd> + <kbd>F1</kbd> | Search the current shortcuts |

## Inside the repo

| Guide | What you’ll find |
|---|---|
| [Desktop tour](docs/features.md) | Screenshots, controls and optional integrations |
| [Theme gallery](docs/themes.md) | Six collections, 21 themes, 42 palettes and desktop previews |
| [Atmosphere](docs/atmosphere.md) | Location setup, weather controls, offline behavior and artwork generation |
| [Shortcut reference](docs/shortcuts.md) | Applications, windows, workspaces, media and capture |
| [Customization](docs/customization.md) | Create a theme, change layouts or generate colors from a wallpaper |
| [Architecture](docs/architecture.md) | Stow packages, the theme pipeline and generated files |
| [Troubleshooting](docs/troubleshooting.md) | Diagnostics, recovery and hardware-specific fixes |
| [Contributing](docs/contributing.md) | Tests, screenshot generation and ideas for future work |
| [Credits and licensing](docs/credits.md) | Image sources, restore recipes and component attribution |
