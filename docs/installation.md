# Install the desktop

[Home](../README.md) · [Hardware notes](#adapt-the-hardware-settings) · [Remove the links](#remove-the-links)

These dotfiles assume **Arch Linux, a working Hyprland session with Lua configuration, and systemd user services**. Start with a spare user account if you already have a customized session. The repo contains personal machine settings, including two monitors.

## Check the software

The [native package list](../pkglists/native.txt) and [AUR list](../pkglists/aur.txt) are snapshots of a complete PC. Install the pieces you use. The lists also contain unrelated applications.

| Purpose | Tools and packages |
|---|---|
| Link and test | Git, GNU Stow, Bash, Python 3, jq, Lua, Zsh |
| Compositor | Hyprland, hyprpaper, hypridle, hyprlock, hyprsunset, hyprpolkitagent, xdg-desktop-portal-hyprland |
| Desktop | Waybar, Rofi, SwayNotificationCenter, wlogout, libnotify, cliphist, wl-clipboard |
| Graphical controls | GTK 3, gtk-layer-shell, python-gobject, python-cairo, playerctl, grim with `-T` support |
| Colors and artwork | Python with Pillow, ImageMagick, hellwal, optional matugen and wallust engines |
| Type and icons | Inter, Noto Serif, JetBrainsMono Nerd Font, Papirus |
| Terminal | Kitty, Zsh, Starship, Fastfetch, btop, Cava, [Zsh plugins](features.md#terminal) |
| Audio and displays | PipeWire, WirePlumber, pactl, pavucontrol, ddcutil, power-profiles-daemon |
| Utilities | NetworkManager, Blueman, grim, slurp, Satty, Tesseract, hyprpicker, libqalculate, wttrbar |
| Optional login | SDDM with the Qt 6 greeter and Qt Quick Controls |

Use [rice-doctor](../bin/.local/bin/rice-doctor) as a checklist. It also checks optional integrations and the expected monitor layout, so a smaller installation can report missing items.

## Clone and back up

```bash
git clone https://github.com/kalactor/dotfiles.git ~/dotfiles
cd ~/dotfiles
./tests/smoke.sh
```

Save a copy of files you plan to replace, including dotfiles directly under your home directory. For example, back up an existing Hyprland directory before moving it out of Stow’s way.

```bash
backup=$(mktemp -d "$HOME/dotfiles-backup.XXXXXXXX")
printf 'Backup directory %s\n' "$backup"
if [ -e "$HOME/.config/hypr" ]; then
    cp -a "$HOME/.config/hypr" "$backup/"
fi
```

A copied symlink still points to its original target. Keep that target available. Stow reports conflicts and leaves regular files in place. Resolve each conflict before running the real install. Avoid `--adopt` unless you intend to import local files into this checkout.

## Adapt the hardware settings

- [monitors.lua](../hypr/.config/hypr/monitors.lua) places a 1920 × 1080 primary display on **DP-3** at 165 Hz. **HDMI-A-1** sits above it. Run `hyprctl monitors` to find your connector names. For one screen, remove the second output declaration and assign workspaces 6–10 to the primary too.
- [Waybar](../waybar/.config/waybar/config.jsonc), [wallpaper handling](../bin/.local/bin/wall), [resume checks](../bin/.local/bin/rice-resume), [widgets](../rice/.config/rice/widget_view.py) and [diagnostics](../bin/.local/bin/rice-doctor) also refer to these outputs. Search with `git grep -nE 'DP-3|HDMI-A-1' -- hypr bin waybar rice`.
- [Brightness](../bin/.local/bin/rice-brightness) targets DP-3 over DDC/CI. Check `ddcutil detect` and the monitor’s DDC/CI setting before using it. Laptop backlights need their own control.
- Review [autostart.lua](../hypr/.config/hypr/autostart.lua), [vars.lua](../hypr/.config/hypr/vars.lua), [environment](../hypr/.config/hypr/env.lua) and [bindings](../hypr/.config/hypr/binds.lua). Adjust the default browser, input, GPU settings, background applications and any remote desktop commands for your machine.
- The current startup file launches Telegram. The two `wl-paste` watchers also store clipboard and primary selection history.
- Leave [system/](../system/README.md) outside Stow. Files such as `fstab` describe the original machine.

## Link the packages

Run these commands from the repository root in the same shell. Remove any packages you want to manage yourself. Keep `bin`, `rice`, `wallust` and the application templates together for the full theme pipeline.

```bash
packages=(bash bin btop cava chrome dolphin fastfetch gtk hellwal hypr kitty
          matugen mpv rice rofi swayimg swaync telegram vim wallust waybar wlogout zsh)
stow --simulate --verbose --target="$HOME" "${packages[@]}"
stow --simulate --verbose --no-folding --target="$HOME" systemd
```

Once the dry run looks right, link the files as your regular user.

```bash
stow --target="$HOME" "${packages[@]}"
mkdir -p ~/.config/systemd/user
stow --no-folding --target="$HOME" systemd
export PATH="$HOME/.local/bin:$PATH"
systemctl --user daemon-reload
```

## First launch

Install the bundled artwork. The defaults for Perilune, Shortwave, Lamplight, Gulf 917, Vermeer, Bauhaus, Karesansui, Sumi and Yozakura work offline, as do all [Atmosphere](atmosphere.md) scenes. See [wallpaper sources](credits.md) for the rest.

```bash
rice-walls --install-bundled
rice-walls --check --theme perilune --theme lamplight
```

If the generated color includes are missing **before your first graphical login**, render them from a virtual console using the bundled palette. This command only runs the template renderer. It does not start a wallpaper daemon or apply the desktop theme.

```bash
mkdir -p ~/.cache/rice
cp ~/.config/rice/themes/perilune/dark.env ~/.cache/rice/colors.env
rice-contrast --trusted --theme perilune --mode dark
```

Inside Hyprland, start with the following. The first command applies the whole theme and records the wallpaper. The timer checks for sunrise and sunset every five minutes.

```bash
theme-set perilune
rice-mode auto
systemctl --user enable --now rice-sun.timer
rice-mode status
rice-doctor
rice-center
```

To use your local solar times, run `rice-mode location LAT,LON` with decimal coordinates. Review the [weather and location notes](customization.md#automatic-lightdark-mode) first. For a fixed appearance, use `rice-mode dark` or `rice-mode light`.

**Optional setup** · [SDDM login](../system/sddm/README.md) · [Telegram](features.md#telegram-desktop) · [Browser downloads](features.md#browser-downloads-in-the-bar)

## Update

Check local edits with `git status --short` and save any work you want to keep. From the checkout run `git pull --ff-only`. Redefine the package array above if this is a new shell, then run the dry runs again.

```bash
stow --restow --target="$HOME" "${packages[@]}"
stow --restow --no-folding --target="$HOME" systemd
systemctl --user daemon-reload
./tests/smoke.sh
hyprctl reload
rice-resume
rice-doctor
```

Install updated SDDM QML separately when it changes. Rebuilding the palette refreshes the greeter data only.

## Remove the links

Keep the checkout until you have unlinked the packages. Save local settings and use your original package selection. Switch to another session or a TTY before removing the running desktop’s configuration.

```bash
cd ~/dotfiles
systemctl --user disable --now rice-sun.timer
systemctl --user stop rice-atmosphere.service rice-widgets.service rice-perilune.service rice-awake.service
stow --delete --simulate --target="$HOME" "${packages[@]}"
stow --delete --target="$HOME" "${packages[@]}"
stow --delete --no-folding --target="$HOME" systemd
systemctl --user daemon-reload
```

Restore your backups before logging in. Removing links leaves installed packages, downloaded artwork, generated files, application preferences and SDDM in place. See [SDDM rollback](../system/sddm/README.md#rollback) and [recovery](troubleshooting.md) if needed.
