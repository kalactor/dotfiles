# ![Hyprland dotfiles by Kalactor for Arch Linux and Wayland](assets/banner/hyprland.svg)

<p align="center">
  <a href="docs/installation.md"><strong>Install</strong></a> ·
  <a href="docs/themes.md"><strong>20 themes</strong></a> ·
  <a href="docs/features.md">Desktop tour</a> ·
  <a href="docs/shortcuts.md">Shortcuts</a> ·
  <a href="docs/customization.md">Customize</a> ·
  <a href="docs/troubleshooting.md">Troubleshoot</a>
</p>

A personal **Arch Linux + Hyprland** desktop with 20 themes, each drawn for daylight and after dark. Pick a theme once and let sunrise and sunset change the wallpaper, terminal, bar, menus, widgets and lock screen together.

[![Perilune at night with a lunar clock, a three-part Waybar and a strip of weather, music and system widgets](assets/themes/perilune-dark.webp)](docs/themes.md#perilune)

**Perilune** uses lunar relief from NASA’s [CGI Moon Kit](https://svs.gsfc.nasa.gov/4720/). The clock estimates the current phase. Click the percentage in Waybar to open the lunar calendar. [How the artwork was made →](rice/.config/rice/themes/perilune/README.md)

## Choose a desktop

| [Lamplight](docs/themes.md#lamplight) · alpine mornings | [McLaren F1](docs/themes.md#mclaren-f1) · papaya and carbon |
|:---:|:---:|
| [![Lamplight in daylight with mountains and a lakeside cabin](assets/themes/lamplight-light.webp)](assets/themes/lamplight-light.webp) | [![McLaren F1 at night under a beam of orange light](assets/themes/mclaren-dark.webp)](assets/themes/mclaren-dark.webp) |
| **[Sumi](docs/themes.md#sumi)** · woodblock landscapes | **[Blueprint](docs/themes.md#blueprint)** · drafting paper and wireframes |
| [![Sumi in daylight with a Japanese woodblock print](assets/themes/sumi-light.webp)](assets/themes/sumi-light.webp) | [![Blueprint at night with technical drawings](assets/themes/blueprint-dark.webp)](assets/themes/blueprint-dark.webp) |

**[Browse all 40 light and dark previews →](docs/themes.md)** Each entry includes the palettes, default layouts, window geometry, motion and activation command. The 1920 × 1080 previews use the desktop’s GTK renderers with sample data. [Preview method and artwork credits](docs/credits.md)

**[Atmosphere](docs/atmosphere.md)** follows your local weather. Choose a city once to see the lighthouse change through 40 scenes, from dawn mist to a midnight snowstorm.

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

Follow the **[installation guide](docs/installation.md)** for dependencies, a dry run, backups, first login and removal. Perilune and Lamplight include both default wallpapers. Other themes may require [additional artwork](docs/credits.md).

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
| [Theme gallery](docs/themes.md) | Six collections, 20 themes, 40 palettes and desktop previews |
| [Shortcut reference](docs/shortcuts.md) | Applications, windows, workspaces, media and capture |
| [Customization](docs/customization.md) | Create a theme, change layouts or generate colors from a wallpaper |
| [Architecture](docs/architecture.md) | Stow packages, the theme pipeline and generated files |
| [Troubleshooting](docs/troubleshooting.md) | Diagnostics, recovery and hardware-specific fixes |
| [Contributing](docs/contributing.md) | Tests, screenshot generation and ideas for future work |
| [Credits and licensing](docs/credits.md) | Image sources, restore recipes and component attribution |
