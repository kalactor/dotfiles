# Customize the desktop

[Home](../README.md) · [Gallery](themes.md) · [Desktop tour](features.md) · [How colors work](architecture.md)

## Choose a theme

Press **`Super+Shift+T`** to compare themes. Type to search, use ↑ and ↓ to
browse, and drag the divider or press ← and → to compare the two wallpapers.
The strips below show each palette. **Light**, **Split** and **Dark** only
change the preview. Enter or **Apply theme** keeps your current light/dark
schedule. Escape closes the picker without applying anything.

The picker groups the 21 themes using `~/.config/rice/theme-groups.json`.
Search by group, theme name or description. Personal themes outside the
group list appear under **Other**. Below the two palettes, the preview
shows the selected theme’s gaps, corner radius, animation duration and
workspace travel.

The visual picker uses `gtk3`, `gtk-layer-shell`, `python-gobject` and
`python-cairo`. On smaller displays or when these are unavailable, it falls
back to the text picker. Run `rice-theme --rofi` to open that picker directly.

Apply a theme from the terminal with `theme-set`.

```bash
rice-theme --list
theme-set --list                 # tab-separated names, slugs and descriptions
theme-set gruvbox                # use the current mode
theme-set sumi dark              # explicitly choose dark
```

Static palettes are pre-validated with `rice-contrast --check`. Switching a
theme runs `rice-contrast --trusted`, which renders every template without
re-adjusting the colours. The active theme is recorded in
`~/.cache/rice/theme-name`, and the engine marker is `static`.

[Atmosphere](atmosphere.md) uses a separate location and weather-driven scene picker.

## Build a static theme

Static themes keep their palette when you change wallpaper. The [Lamplight folder](../rice/.config/rice/themes/lamplight/) is a small working example. Each folder under `~/.config/rice/themes/` needs three files.

```text
themes/<name>/
├── theme.conf     # name, description, wallpaper_root, default_light/dark,
│                  # optional look_* values and waybar_workspace_prefix
├── light.env      # full palette, contrast-checked once
└── dark.env
```

`theme.conf` points at a wallpaper root with `light/` and `dark/`
subdirectories. When a static theme is active, `wall next|prev|random|pick`
chooses from that theme's wallpaper tree instead of
`~/Pictures/walls/{light,dark}`.

Each palette also carries bar-safe status colours (`bar_danger`,
`bar_success`, `bar_warning`, `bar_info`, `bar_accent`, `bar_accent_alt`)
derived against `bar_bg`, so recorder, VPN, DND and power-profile icons stay
readable. The standard bar blends `bar_bg` with `surface` for a softer tint.
Its active workspace uses the palette’s selection colors, with an underline
on the Ink profile. The secondary monitor’s visible workspace has a subtle
background so it stays distinct from the focused workspace.

1. Create a folder with a unique slug such as `example`. Copy `theme.conf`, `light.env` and `dark.env` from an existing theme.
2. Edit the display name, description, wallpaper root and default filenames. Put the corresponding artwork in `~/Pictures/walls/example/light/` and `~/Pictures/walls/example/dark/`.
3. Adjust the palette roles and window settings. For a shared theme, update [picker order](../rice/.config/rice/theme-groups.json), the [wallpaper manifest](../rice/.config/rice/walls.manifest) and [artwork credits](credits.md). Check the Waybar, Rofi, lock and logout defaults in the [desktop tour](features.md).
4. Run `rice-theme-audit --theme example` with the artwork installed. The audit checks the composited terminal background against every wallpaper. It also flags images smaller than 2560 × 1440 or outside 16∶9. Back up edits before using `--fix`, which rewrites failing colors in the palette files.
5. Run `theme-set example` inside Hyprland. Try both modes, then [regenerate the previews](contributing.md#regenerate-the-gallery).

## Window geometry and motion

Each theme has its own geometry and motion settings in `theme.conf`.
`theme-set` writes them to `~/.cache/rice/look.env` for Hyprland to read
on reload. Returning to wallpaper-derived colours clears the overrides.

- `look_gaps_in`, `look_gaps_out` and `look_single_window_gaps_out` set
  spacing. `look_border_size` and `look_rounding` control window edges.
- `look_active_opacity`, `look_inactive_opacity`, `look_shadow_range` and
  `look_blur_size` control transparency and depth. `rice-theme-audit`
  uses the lower opacity for each theme unless given `--opacity`.
- `look_anim_scale` multiplies animation duration. `look_popin` sets
  the opening size as a percentage and `look_slide` sets workspace travel.
  Blueprint uses short, subtle transitions and square corners. The three
  motorsport profiles move farther in less time.

A theme can also set
`waybar_workspace_prefix=P` to relabel workspaces (Night Riviera uses
`P1`–`P10`). `theme-set` writes the override to
`~/.cache/rice/waybar-overrides.json` and restarts Waybar without changing
the labels for any other theme.

The [Control Center](features.md#rice-control-center) stores personal adjustments in `~/.local/state/rice/looks/<theme>.env`. Reset that theme’s window settings there to see the defaults again.

## Waybar styles and layouts

Press **Super+Alt+B** or run `rice-bar pick` to preview all eight styles in
your current colors. Use ↑ and ↓ to choose, then press Enter or click
**Apply style**. Esc cancels.

Your choice stays in effect across theme changes. Perilune keeps its own
bar choice so its lunar controls can appear without overwriting your usual
style. Colors still follow your desktop. Choose **Follow desktop theme** to restore automatic styling,
including the saved layout for Night Riviera. You can also select a style
with `rice-bar style warm` and reset it with `rice-bar style auto`.

In automatic mode, the active theme selects a profile in `waybar/.config/waybar/layouts.json`.
Each stylesheet imports the same controls and generated palette. Unknown
themes and wallpaper-derived palettes use Warm.

| Profile | Themes |
|---|---|
| Perilune | Perilune |
| Warm | Lamplight, Gruvbox, Marginalia |
| Receiver | Shortwave |
| Technical | Blueprint, Phosphor |
| Nature | Atmosphere, Alpenglow, Dune, Provence, Abyssal |
| Ink | Karesansui, Sumi, Yozakura |
| Gallery | Bauhaus, Vermeer |
| Racing | Gulf 917, McLaren F1, Red Bull Racing |

`rice-bar sync` keeps the current bar running for palette-only changes and
restores it if the layout, profile, or generated configuration changes.
`rice-bar status` checks the running process and layer on DP-3.

Night Riviera has three switchable layouts.

| Layout | Shape |
|---|---|
| `board` | dark enamel departure board with a station wordmark, platform tiles, split-flap clock and a compact status cluster |
| `island` | floating bottom panel with station identity, split-flap clock, platform tiles and a compact service strip |
| `minimal` | a single hairline along the bottom, with the expandable tray |

All three layouts share the same compact tray expander (`«`). Click it to
reveal the tray icons. These layouts belong to Night Riviera. Switching to
another theme restores the standard single top bar, and the layout keybind is
inactive there. Night Riviera remembers its last layout when you return.
`rice-bar next` cycles them, `rice-bar set <layout>` selects one, and
`rice-bar restore` reapplies the saved layout at login.
**`Super+Shift+B`** cycles layouts and returns Waybar to automatic styling.
Clicking the split-flap clock cycles too, and
right-clicking it toggles between the top board and the bottom island. The selection is stored in
`~/.cache/rice/bar-layout`. The generated Waybar config for each layout is in
`~/.cache/rice/waybar/`. A layout may carry a `module-overrides` object in
`layouts.json`. `rice-bar` deep-merges it into that layout's generated module
config. The island uses this to give VOLUME, NETWORK, VPN and the other
status modules a shared compact label column.

## Wallpaper controls

While a static theme is active, `wall next`, `wall prev`, `wall random` and `wall pick` work within that theme and mode. The first switch uses the configured default. The wallpaper picker cycles in filename order. See [all wallpaper shortcuts](shortcuts.md) and [artwork restore methods](credits.md).

The chosen wallpaper is also symlinked to `~/.cache/rice/wallpaper`.
`rice-resume` reapplies it after login and sleep, so the selection survives a
reboot without storing a user-specific absolute path in `hyprpaper.conf`.

Add a hook by dropping an executable in `~/.config/rice/hooks/theme-set.d/`.
It receives the image path as `$1` and the palette mode as `$RICE_MODE`.

## Generate colors from a wallpaper

Place images in `~/Pictures/walls/light/` and `~/Pictures/walls/dark/`. Use an explicit engine override to return from a static theme to wallpaper-derived colors. Choosing a wallpaper from the opposite mode forces that mode. Choosing one from the current mode preserves automatic switching. Replace `example.jpg` with the name of your own image.

```bash
RICE_THEME_ENGINE=hellwal wall set ~/Pictures/walls/light/example.jpg
RICE_THEME_ENGINE=hellwal wall next
RICE_THEME_ENGINE=matugen wall next
RICE_THEME_ENGINE=wallust wall next
RICE_THEME_ENGINE=matugen RICE_MATUGEN_TYPE=scheme-vibrant wall next
```

Hellwal derives the 16 terminal colors from the image. Matugen provides Material color roles for surfaces and status indicators. The engines share the [rendering and contrast pass](architecture.md).

## Automatic light/dark mode

`rice-mode` computes sunrise/sunset locally with the NOAA solar algorithm. No
network access or extra package is needed for solar calculations after the
location is known. Waybar reads the same local setting for weather every
15 minutes. The fallback is the Delhi region. Set a location with
`rice-mode location LAT,LON` or `rice-mode location auto`.

Use manual coordinates to keep solar calculations local. Automatic location lookup contacts `ipinfo.io`. Weather requests use the configured location through `wttrbar`.

| Command | Effect |
|---|---|
| `rice-mode status` | mode, effective and applied mode, sunrise/sunset, next transition, wallpaper |
| `rice-mode auto` | follow sunrise/sunset again |
| `rice-mode light` | force light mode and stop auto switching |
| `rice-mode dark` | force dark mode and stop auto switching |
| `rice-mode toggle` | switch to the opposite forced mode |
| `rice-mode location [LAT,LON\|auto]` | show or change the sun location |
| `rice-mode tick` | apply the current mode (timer entry point) |
| `rice-mode resume` | re-apply at login after hyprpaper starts |

`rice-sun.timer` runs `rice-mode tick` on a calendar schedule every five
minutes and replays a missed run after suspend or a late login.
`hypridle` also runs `rice-mode tick` on unlock, so a transition that happened
while the screen was locked is repaired as soon as the desktop is visible.
A manual `light`/`dark`/`toggle` override is persistent until `rice-mode auto`
is used again. The Waybar sun/moon indicator follows the palette that is
actually applied and names a pending transition in its tooltip instead of
claiming it already happened. Left-click toggles, right-click returns to auto.
`rice-resume` runs after login and sleep. It reapplies the palette, restores
the wallpaper, and verifies that Waybar has a layer on `DP-3` only,
recreating it if necessary.

Mode state lives in `~/.cache/rice/` across `mode`, `effective-mode`, `location`,
`wallpaper-light`, `wallpaper-dark`, and `theme-mode` (the last palette
`theme-apply` completed).
