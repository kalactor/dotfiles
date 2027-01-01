# How the desktop fits together

[Home](../README.md) · [Installation](installation.md) · [Customization](customization.md) · [Recovery](troubleshooting.md)

## From a selection to a desktop

```mermaid
flowchart TD
    UI["Control Center, picker or CLI"] --> Theme["theme-set"]
    Sun["rice-mode and rice-sun.timer"] --> Wall["wall + hyprpaper"]
    Theme --> Wall
    Theme --> Look["Window geometry and motion"]
    Look --> Hypr["Hyprland"]
    Wall --> Apply["theme-apply"]
    Apply --> Static["Static light.env or dark.env"]
    Apply --> Dynamic["hellwal, matugen or wallust"]
    Static --> Render["rice-contrast + application templates"]
    Dynamic --> Render
    Render --> Hypr
    Render --> Apps["Bar, terminal, widgets and menus"]
    Render --> Session["Lock screen and optional SDDM data"]
```

A static theme combines a pair of palettes with wallpaper defaults and layout choices. The desktop can also derive colors from an image. The dynamic path uses Hellwal by default, writing a 16-color base palette to `~/.cache/rice/hellwal/palette.env`. The contrast pass estimates the composited background and adjusts colors in OKLCH. Static palettes are validated in advance and rendered in trusted mode.

## Generated files

Edit the [source palettes](../rice/.config/rice/themes/) and [shared templates](../wallust/.config/wallust/templates/) to make persistent changes. Generated files are overwritten on the next refresh. The names `wallust.vim` and `WallustFlat` are kept for compatibility across engines.

| Target | File |
|---|---|
| Hyprland borders | `~/.config/hypr/colors.lua` |
| Waybar | `~/.config/waybar/colors.css` |
| swayimg | `~/.config/swayimg/colors.lua` |
| SwayNC | `~/.config/swaync/colors.css` |
| rofi | `~/.config/rofi/colors.rasi` |
| kitty | `~/.config/kitty/colors.conf` |
| machine-readable palette | `~/.cache/rice/colors.env` |
| Material You base palette | `~/.cache/rice/matugen.env` |
| hellwal base palette | `~/.cache/rice/hellwal/palette.env` |
| ANSI source (wallust fallback) | `~/.cache/rice/ansi-scheme` |
| hyprlock | `~/.config/hypr/hyprlock-colors.conf` |
| GTK 3/4 | `~/.config/gtk-{3,4}.0/gtk.css` |
| vim | `~/.vim/colors/wallust.vim` |
| wlogout | `~/.config/wlogout/colors.css` |
| starship | `~/.config/starship.toml` |
| Fastfetch startup | `~/.cache/rice/fastfetch.jsonc` |
| zsh suggestions/highlighting | `~/.cache/rice/zsh-colors.zsh` |
| btop | `~/.config/btop/themes/wallust.theme` |
| cava | `~/.config/cava/themes/wallust` |
| KDE / Dolphin | `~/.config/kdeglobals` |
| Kvantum | `~/.config/Kvantum/WallustFlat/` |
| Telegram Desktop | `~/.cache/rice/telegram.tdesktop-theme` |
| SDDM | `~/.cache/rice/sddm.conf` and wallpaper → installed theme’s `data/` |
| mode marker | `~/.cache/rice/theme-mode` |
| engine marker | `~/.cache/rice/theme-engine` |
| static theme marker | `~/.cache/rice/theme-name` |

## What reloads automatically

| App | Behaviour |
|---|---|
| Hyprland, Waybar, SwayNC, kitty | live reload |
| btop | live reload via `SIGUSR2` |
| Cava | live color reload via `SIGUSR2` |
| vim | live reload within 2 s (timer + focus) |
| starship | next prompt |
| Fastfetch startup | next Kitty pane |
| rofi, wlogout, hyprlock, swayimg | next time they open |
| Telegram Desktop | live reload via its theme-file watcher |
| SDDM | next greeter start (after install) |
| GTK apps | gsettings theme/icon switch. Common settings apps restart automatically, others on next open |
| Qt apps | next open (qt6ct + Kvantum) |
| Chrome | uses Chrome’s own browser theme |

## Contrast and transparency

Terminal transparency stays on, but text must remain readable over whatever
the blurred wallpaper contributes. `rice-contrast` evaluates the
**composited** background (`kitty background_opacity × the minimum Hyprland
active/inactive opacity`, blended with the centre half of the wallpaper). The policy varies by role.

| Role | Minimum |
|---|---|
| foreground text | 7:1 |
| ANSI 1–6 and 9–14 | 4.5:1 |
| muted text | 4.5:1 |
| borders and dividers | 3:1 |
| ANSI 0/7/15 black/white pair | 7:1 |

With matugen, ANSI hues are derived from the Material primary. Red, green,
yellow, blue, magenta and cyan are fixed semantic hue rotations of the primary,
so they keep their terminal roles while inheriting the wallpaper's saturation
and lightness. With hellwal, the engine's own 16-colour palette is used. If it
maps ANSI black to the light background, `rice-contrast` swaps the black/white
pair back to the terminal convention. Lightness is adjusted in OKLCH. Hue is
preserved and chroma is reduced only when a colour would leave sRGB. The stage
also preserves the Material 3 semantic roles (`surface`, `surface_alt`,
`bar_bg`, `muted`, `border`, `accent`, `accent_alt`, `danger`, `success`,
`warning`, `info`, `link`) when matugen supplies them, so cards, menus and bars
follow the Material elevation system instead of reusing ANSI black as a
surface. `rice-contrast --check` prints the measured ratios and exits nonzero
if the palette regresses.

`theme-apply` signals btop and Cava with `SIGUSR2`. Cava updates its colors
without reopening the audio input. An open Vim reloads its colorscheme
within two seconds. GTK apps cannot reload `gtk.css` in place, so
`theme-apply` restarts the common settings apps (`pavucontrol`,
`nm-connection-editor`, `blueman-manager`, `nwg-look`) automatically. Set
`RICE_GTK_RESTART=0` to disable that. GTK theme, icon theme and colour scheme
are switched through `gsettings`. Light mode uses `Papirus-Light`, whose panel
glyphs are dark, and dark mode uses `Papirus-Dark`, whose panel glyphs are
light, so tray icons stay legible against either bar. Qt uses `qt6ct` + a
generated Kvantum theme (`WallustFlat`, based on `KvFlat` for dark and `KvArc`
for light, with the active palette baked into the SVG), and vim's `background`
is set to match. `kde-theme` also writes `~/.config/kdeglobals`, so Dolphin's
tooltips, icons, selection and view surfaces follow the same palette.

## Layout

| Path | Contents |
|---|---|
| `hypr/.config/hypr/` | modular Lua config (`hyprland.lua` + `monitors`, `env`, `look`, `input`, `autostart`, `binds`, `rules`, `workspaces`), `hyprlock.conf`, `hyprpaper.conf` |
| `waybar/.config/waybar/` | eight theme profiles, three Night Riviera layouts and shared Waybar styles |
| `swaync/.config/swaync/` | notification daemon + CSS |
| `rofi/.config/rofi/` | eight Rofi layouts, a visual picker and shared utility menus |
| `wlogout/.config/wlogout/` | Eight theme-aware power-menu layouts (`rice-logout`, imports generated `colors.css`) |
| `kitty/.config/kitty/` | terminal (includes generated `colors.conf`) |
| `btop/.config/btop/` | resource monitor (generated `themes/wallust.theme`) |
| `cava/.config/cava/` | audio visualizer (generated `themes/wallust`) |
| `mpv/.config/mpv/` | mpv playback config |
| `chrome/.config/chrome-flags.conf` | Chrome Wayland/keyring flags |
| `vim/.vimrc` | vim + vim-plug + coc.nvim (generated colorscheme) |
| `fastfetch/.config/fastfetch/` | full terminal report and compact startup summary |
| `dolphin/.config/dolphinrc` | minimal Dolphin (Icons view, previews on, no status bar) |
| `telegram/.local/share/rice/` | upstream Telegram palette snapshot for theme generation |
| `matugen/.config/matugen/` | Material You engine config + base palette template |
| `hellwal/.config/hellwal/` | default engine config + base palette template |
| `wallust/.config/wallust/` | legacy engine config + shared application templates |
| `bin/.local/bin/` | `wall`, `theme-apply`, `rice-contrast`, `rice-theme-audit`, `rice-walls`, `rice-mode`, `kde-theme`, `telegram-theme`, `rice-*` helpers |
| `gtk/.config/gtk-{3,4}.0/` | GTK settings + generated `gtk.css` |
| `rice/.config/rice/hooks/` | optional `theme-set.d/` hooks |
| `systemd/.config/systemd/user/` | Sunrise and sunset timer, Stay Awake, Perilune and desktop widgets |
| `tests/` | unit fixtures plus failure-path, syntax and isolated-Stow smoke tests |
| `system/` | **copies only** — system config and SDDM theme |
| `rice/.config/rice/` | Control Center, widgets, previews, theme definitions, wallpaper manifest and group order |
| `bash/`, `zsh/` | Shell startup and interactive settings |
| `swayimg/` | Wayland image viewer |
| `pkglists/` | Package snapshots |
| `assets/`, `docs/`, `scripts/` | Showcase images, user guides and the preview generator |
