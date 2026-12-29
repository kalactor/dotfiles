#!/usr/bin/env bash
# Verify all stow packages install into an isolated HOME without touching it.
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
TMP_BASE="${TMPDIR:-/tmp/opencode}"
mkdir -p "$TMP_BASE"
target=$(mktemp -d "$TMP_BASE/rice-stow.XXXXXXXX")
trap 'rm -rf "$target"' EXIT

packages=(
    bash bin btop cava chrome dolphin fastfetch gtk hellwal hypr kitty matugen mpv rice rofi
    swayimg swaync telegram vim wallust waybar wlogout zsh
)

for package in "${packages[@]}"; do
    stow --dir="$ROOT" --target="$target" --restow "$package"
done
mkdir -p "$target/.config/systemd/user"
stow --dir="$ROOT" --target="$target" --no-folding --restow systemd

for path in \
    .config/hypr \
    .config/waybar \
    .config/waybar/base.css \
    .config/waybar/bar_picker.py \
    .config/waybar/bar_picker.css \
    .config/waybar/awake.sh \
    .config/waybar/notifications.py \
    .config/swaync/config.json \
    .config/swaync/style.css \
    .config/waybar/updates.sh \
    .config/waybar/style-technical.css \
    .config/waybar/style-perilune.css \
    .config/rice/themes/perilune/orbit.py \
    .config/rice/themes/perilune/horizon/light.jpg \
    .config/rice/themes/perilune/horizon/dark.jpg \
    .config/rofi/base.rasi \
    .config/rofi/menus.rasi \
    .config/rofi/picker.rasi \
    .config/rofi/launch.sh \
    .config/systemd/user/rice-atmosphere.service \
    .local/bin/rice-atmosphere \
    .config/rice/atmosphere.py \
    .config/rice/atmosphere_ui.py \
    .config/rice/atmosphere_motion.py \
    .config/rice/atmosphere_data.py \
    .config/systemd/user/rice-perilune.service \
    .config/systemd/user/rice-widgets.service \
    .config/rice/widget_data.py \
    .config/rice/widget_view.py \
    .config/waybar/layouts.json \
    .config/waybar/style-island.css \
    .config/kitty \
    .config/fastfetch/config.jsonc \
    .config/fastfetch/terminal-startup-config.jsonc \
    .config/wallust/templates/fastfetch-startup.jsonc \
    .config/matugen/config.toml \
    .config/matugen/templates/palette.env \
    .config/hellwal/templates/palette.env \
    .config/rofi \
    .config/rofi/emoji.tsv \
    .local/bin \
    .local/bin/rice-resume \
    .local/bin/rice-keybinds \
    .local/bin/rice-calculator \
    .local/bin/rice-emoji \
    .local/bin/rice-screenshot \
    .local/bin/rice-open-clipboard \
    .local/bin/rice-contrast \
    .local/bin/rice-bar \
    .local/bin/rice-board-clock \
    .local/bin/rice-nr-sign \
    .local/bin/rice-download-host \
    .local/bin/rice-downloads-status \
    .local/bin/rice-downloads-open \
    .local/bin/rice-downloads-install \
    .local/bin/rice-memory \
    .config/rice/download-extension/background.js \
    .config/rice/download-extension/manifest.chrome.json \
    .config/rice/download-extension/manifest.firefox.json \
    .local/bin/theme-set \
    .local/bin/rice-center \
    .local/share/applications/io.github.kalactor.RiceCenter.desktop \
    .config/rice/control_center.py \
    .config/rice/control_center.css \
    .config/rice/control_data.py \
    .local/bin/rice-theme \
    .config/rice/theme_picker.py \
    .config/rice/theme_picker.css \
    .config/rice/theme-groups.json \
    .local/bin/passgen-waybar \
    .local/share/rice/telegram-base.tdesktop-palette \
    .config/systemd/user/rice-sun.timer \
    .config/systemd/user/rice-awake.service \
    .zshrc \
    .zshenv \
    .vimrc; do
    if [ ! -e "$target/$path" ]; then
        printf 'stow-smoke: missing %s\n' "$path" >&2
        exit 1
    fi
done

for module in monitors env look input autostart binds rules workspaces; do
    if [ ! -f "$target/.config/hypr/$module.lua" ]; then
        printf 'stow-smoke: missing Hyprland module %s\n' "$module" >&2
        exit 1
    fi
done

# Workspaces must stay numeric on both monitors and in Waybar.
grep -q 'workspace = tostring(workspace)' "$target/.config/hypr/monitors.lua"
for workspace in $(seq 1 10); do
    grep -q "\"$workspace\": \"$workspace\"" "$target/.config/waybar/config.jsonc"
done
grep -q 'rice-screenshot' "$target/.config/hypr/binds.lua"
grep -q 'rice-open-clipboard' "$target/.config/hypr/binds.lua"
grep -q '"custom/notification"' "$target/.config/waybar/config.jsonc"
grep -q '"custom/password"' "$target/.config/waybar/config.jsonc"
grep -q '"custom/memory"' "$target/.config/waybar/config.jsonc"
grep -q '"custom/memory"' "$target/.config/waybar/layouts.json"

# Satty must float, and OCR must stay off the workspace-number row.
grep -Fq 'com\\.gabm\\.satty' "$target/.config/hypr/rules.lua"
grep -q 'SHIFT + X' "$target/.config/hypr/binds.lua"

[ -x "$target/.local/bin/rice-osd" ]
[ -s "$target/.config/rice/osd.py" ]
[ -s "$target/.config/rice/osd_controls.py" ]
grep -Fq 'rice-osd serve' "$target/.config/hypr/autostart.lua"
for action in volume-up volume-down volume-mute mic-mute brightness-up brightness-down; do
    grep -Fq "rice-osd $action" "$target/.config/hypr/binds.lua"
done
grep -Fq 'rice-osd volume-up' "$target/.config/waybar/config.jsonc"

[ -x "$target/.local/bin/rice-widgets" ]
grep -Fq 'rice-widgets toggle' "$target/.config/hypr/binds.lua"
grep -Fq 'rice-widgets pick' "$target/.config/hypr/binds.lua"
grep -Fq 'rice-widgets waybar-weather' "$target/.config/waybar/config.jsonc"

[ -x "$target/.local/bin/rice-overview" ]
[ -s "$target/.config/rice/overview.py" ]
grep -Fq 'rice-overview' "$target/.config/hypr/binds.lua"

# The same panel is reachable through the compositor and the bar.
[ -x "$target/.local/bin/rice-center" ]
grep -Fq 'rice-center' "$target/.config/hypr/binds.lua"
grep -Fq 'rice-center' "$target/.local/bin/rice-quick"
if command -v desktop-file-validate >/dev/null; then
    desktop-file-validate "$target/.local/share/applications/io.github.kalactor.RiceCenter.desktop"
fi
[ -x "$target/.local/bin/rice-quick" ]
[ -s "$target/.config/rice/quick_controls.py" ]
[ -s "$target/.config/rice/quick.css" ]
grep -Fq 'rice-quick' "$target/.config/hypr/binds.lua"
grep -Fq 'rice-quick' "$target/.config/waybar/config.jsonc"

# Rofi carries a complete launcher and a fallback for a missing wallpaper.
[ -x "$target/.local/bin/rice-rofi" ]
grep -Fq 'rice-rofi --pick' "$target/.config/hypr/binds.lua"
HOME="$target" "$target/.local/bin/rice-rofi" --sync
grep -q '/styles/vista.rasi' "$target/.cache/rice/rofi-active.rasi"

# Hyprlock resolves the profile at lock time, including on a fresh install.
for file in almanac folio frame gallery ink instrument perilune racing; do
    [ -s "$target/.config/hypr/lock/$file.conf" ]
done
grep -Fq 'source = ~/.config/hypr/lock/$lockStyle.conf' "$target/.config/hypr/hyprlock.conf"
grep -Fq 'fade_on_empty = false' "$target/.config/hypr/hyprlock.conf"

# Animation coverage: window movement, special workspaces, and wlogout.
grep -q 'windowsMove' "$target/.config/hypr/look.lua"
grep -q 'specialWorkspace' "$target/.config/hypr/look.lua"
grep -q 'logout_dialog' "$target/.config/hypr/rules.lua"
for file in layout layouts.json style.css menu_art.py menu_picker.py picker.css; do
    [ -s "$target/.config/wlogout/$file" ]
done
grep -q '@keyframes appear' "$target/.config/wlogout/style.css"
grep -q 'button:hover' "$target/.config/wlogout/style.css"
grep -q 'button:focus' "$target/.config/wlogout/style.css"
grep -q 'selection_bg' "$target/.config/wallust/templates/wlogout-colors.css"
grep -q 'rice-logout' "$target/.config/hypr/binds.lua"
grep -q 'SHIFT + Backspace' "$target/.config/hypr/binds.lua"
grep -q 'rice-logout --pick' "$target/.config/waybar/config.jsonc"
[ -x "$target/.local/bin/rice-logout" ]
HOME="$target" "$target/.local/bin/rice-logout" --list | grep -q 'Follow desktop theme'

# hellwal is the default palette engine; an explicit RICE_THEME_ENGINE or the
# recorded engine marker overrides it.  Matugen and wallust remain available.
grep -Fq 'RICE_THEME_ENGINE:-$(cat' "$target/.local/bin/theme-apply"
grep -Fq 'engine=hellwal' "$target/.local/bin/theme-apply"
grep -q 'colors.surface_container_low' "$target/.config/matugen/templates/palette.env"
grep -q 'hellwal)' "$target/.local/bin/theme-apply"
grep -q '%%background.hex%%' "$target/.config/hellwal/templates/palette.env"

# Static themes ship with pre-validated light/dark palettes and theme wallpapers.
for theme_dir in "$target/.config/rice/themes"/*/; do
    grep -q '^name=' "$theme_dir/theme.conf"
    grep -q '^description=' "$theme_dir/theme.conf"
    grep -q '^wallpaper_root=' "$theme_dir/theme.conf"
    grep -q '^default_light=' "$theme_dir/theme.conf"
    grep -q '^default_dark=' "$theme_dir/theme.conf"
    grep -q '^selection_fg=' "$theme_dir/light.env"
    grep -q '^selection_fg=' "$theme_dir/dark.env"
    grep -q '^bar_danger=' "$theme_dir/light.env"
done
grep -q 'theme-set' "$target/.local/bin/rice-theme"

printf 'stow-smoke: all %d packages restored into an isolated HOME; numeric workspaces intact\n' "${#packages[@]}"
