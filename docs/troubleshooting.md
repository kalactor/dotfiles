# Troubleshooting and recovery

[Home](../README.md) · [Installation](installation.md) · [Generated files](architecture.md#generated-files) · [TTY recovery](#recover-from-a-tty)

## Start with diagnostics

Inside Hyprland, open **Rice Control Center → Diagnostics** or run the following commands from a terminal. The default checks assume DP-3 and HDMI-A-1. On other machines, compare failures with the [hardware settings](installation.md#adapt-the-hardware-settings).

```bash
rice-doctor
hyprctl configerrors
rice-mode status
systemctl --user list-timers rice-sun.timer
rice-bar status
rice-contrast --check
```

`rice-doctor` returns a nonzero status on required failures. Check the first failure before restarting anything. Reports may contain device names, locations and local paths. Redact those details before sharing logs.

## Common issues

| Symptom | What to check |
|---|---|
| A helper is missing | Check `command -v rice-center`, the `bin` Stow package and `~/.local/bin` in your PATH. Reopen the session after adding new paths. |
| Hyprland reports a missing colors file | Follow the [first-launch instructions](installation.md#first-launch) to generate the initial includes. Check the Stow links and the `wallust` template package. |
| A theme has no wallpaper | Run `rice-walls --check --theme perilune` with your theme slug. Restore bundled files with `rice-walls --install-bundled`. See the [source table](credits.md) for manual artwork and downloads. |
| The desktop stays in one mode | Check the location and forced mode in `rice-mode status`. Run `rice-mode auto` to follow sunrise and sunset. Inspect `journalctl --user -u rice-sun.service -b` if transitions fail. |
| Waybar is missing or on the wrong output | Compare `hyprctl monitors` with the outputs in the bar configuration. Run `rice-bar sync` after correcting them. |
| The bar keeps the previous layout | Select **Follow desktop theme** or run `rice-bar style auto`. Perilune remembers its own choice. The board, island and minimal layouts belong to Night Riviera. |
| Stay Awake appears stuck | Check `systemctl --user status rice-awake.service`. Use the light bulb in Waybar or the Quick Settings toggle to change its state. |
| Screenshots save without a popup | Open SwayNC with **Super + N**. Check Do Not Disturb, paused notifications and the offline indicator. Run `notify-send "Desktop check" "Notifications are working"` to test delivery separately. |
| Widgets are missing | Run `rice-widgets status`. Check the active theme’s visible items in Control Center, then try `rice-widgets sync`. |
| The wrong monitor plays audio | Use the speaker arrow in Quick Settings to select the HDMI or DisplayPort output. Check `wpctl status`, the active card profile and the app’s playback route in `pavucontrol`. |
| Brightness stays disabled | Check `ddcutil detect` and the monitor’s DDC/CI setting. The helper expects DP-3. |
| Login still shows old styling | Preview the installed greeter in [test mode](features.md#sddm). Update the [system theme files](../system/sddm/README.md) if the QML changed. |

## Refresh a running session

Run only the command that fits the problem. Save work in any settings applications before restarting them.

```bash
hyprctl reload         # Reload the Lua configuration
rice-resume            # Restore the wallpaper, palette and Waybar
rice-gtk-reload        # Restart running GTK settings applications
rice-restart           # Restart Waybar, SwayNC and hyprpaper
```

If generation fails, `wall` and `theme-apply` return an error. The mode marker updates only after required generation succeeds. Fix the missing input and run `rice-mode tick` to retry.

## Recover from a TTY

Switch to **Ctrl + Alt + F3** and sign in as the desktop owner. Inspect `git -C ~/dotfiles status --short` and `git -C ~/dotfiles diff`. Save local changes before restoring individual files from a backup or a known working revision. If the compositor is running, use `hyprctl instances` to find your session and run `hyprctl --instance 0 reload` with its actual instance number.

If your own session is stranded after a lock screen crash, Hyprland provides a recovery command. Use it only after confirming the crash and identifying your own instance.

```bash
hyprctl --instance 0 eval 'hl.clear_crashed_lockscreen()'
```

For a full rollback, [remove Stow links](installation.md#remove-the-links) and restore the previous dotfiles. The [SDDM rollback](../system/sddm/README.md#rollback) is separate.
