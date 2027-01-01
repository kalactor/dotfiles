# Desktop tour

[Home](../README.md) · [Theme gallery](themes.md) · [Shortcuts](shortcuts.md) · [Customize](customization.md)

| I want to… | Start here |
|---|---|
| Adjust the desktop | [Control Center](#rice-control-center) · [Quick Settings](#quick-settings) · [Widgets](#desktop-widgets) |
| Manage windows | [Overview](#workspace-overview) · [Rofi](#rofi-launcher) · [Animations](#animations) · [Android emulator](#android-emulator) |
| Check status | [Waybar](#waybar-controls) · [Downloads](#browser-downloads-in-the-bar) · [Notifications](#notifications) · [Volume and brightness](#volume-and-brightness-overlays) |
| Work with files | [Terminal](#terminal) · [Capture and OCR](#screenshots-and-ocr) · [Clipboard](#open-a-file-from-the-clipboard) · [Telegram](#telegram-desktop) |
| Leave the session | [Power menu](#power-menu-layouts) · [Lock screen](#lock-screen) · [SDDM](#sddm) |

The images use staged examples. See [how the previews were made](contributing.md#regenerate-the-gallery) for the differences between the renderings and a live session.

## Rice Control Center

![Rice Control Center in daylight with the theme library open](../assets/features/control-center-light.webp)

Press **Super + Shift + comma**, search for **Rice Control Center** in Rofi,
or use the settings button in the Quick Settings header. Run `rice-center`
from a terminal to open or raise the same window.

- **Themes** previews the selected wallpaper and colors. Choose **Apply theme**
  to switch. Light, Dark and Auto in the top bar change the desktop immediately.
  Auto follows the existing sunrise and sunset schedule.
- **Wallpapers** shows the current theme’s light or dark collection. Import
  copies a local image into that folder and applies it. Existing files keep
  their names. An installed Rice SDDM theme can also show the image at login.
- **Bar & menus** sets the Waybar, Rofi and power menu layouts independently.
  Follow theme restores automatic selection. Perilune remembers its own bar.
- **Windows** adjusts gaps, corners, opacity, blur, shadows and motion. Apply
  saves differences in `~/.local/state/rice/looks/<theme>.env` and reloads
  Hyprland. Reset to theme removes only that theme’s window overrides.
- **Widgets** previews the clock, weather, music and system widgets.
  Visibility is global and the individual choices are saved per theme.
- **Terminal** sets Kitty font size, padding, cursor and tabs. Apply writes
  `~/.config/kitty/rice-local.conf` and reloads Kitty. Reset removes that
  local file. The theme engine still manages terminal colors.
- **Sound & display** selects audio devices and controls volume, brightness
  and night light. **System** manages radios, power, Stay awake and Do not
  disturb. SDDM preview uses test mode and leaves the session running.
- **Shortcuts** searches live Hyprland bindings. **Diagnostics** runs
  `rice-doctor` and displays the local report.

Use **Ctrl + F** to search themes or shortcuts, **Ctrl + R** to refresh and
**Escape** to close. Apply window and terminal edits before changing pages.

## Quick Settings

![Quick Settings in light and dark modes](../assets/features/quick-settings.webp)

Click the **gear** beside the power button on any Waybar layout or press
**Super + comma**. The panel opens on the focused display and follows the
current wallpaper and palette. Press the shortcut again or click outside to
close it. Escape goes back one page or closes the panel.

- Click Wi-Fi or Bluetooth to switch the radio on or off. The arrows open
  saved networks or paired devices. For a new connection, use the network
  or Bluetooth manager at the bottom of the list.
- Click the speaker to mute and the volume arrow to pick the default output.
  The Microphone tile toggles mute. Its arrow selects the input.
- The brightness slider controls DP-3 over DDC/CI. It stays disabled when
  that monitor is unavailable. The brightness keys use the same helper.
- Night light, Do not disturb and Stay awake use the existing desktop controls.
  Stay awake keeps its state when you dismiss the panel or change themes.
- Select any power profile offered by the system. Click the moon for
  automatic, light or dark mode, or click the title to choose a desktop theme.

`rice-quick` runs only while needed. Its GTK layout reads the palette in
`~/.config/waybar/colors.css` and the styling in `~/.config/rice/quick.css`.

## Desktop widgets

[Atmosphere](atmosphere.md) shares its forecast with Waybar and the weather widget. Click the bar reading for five days of weather and the scene controls.

![Clock, weather, system and player widget arrangements](../assets/features/widgets.webp)

**Super + W** shows or hides all widgets on the primary display. Use
**Super + Shift + W** or **Quick Settings → Appearance → Desktop widgets**
to choose the clock, weather, music and system meters individually.

Each desktop theme remembers its own selection across light and dark modes.
The master visibility setting applies across themes and survives login and
sleep. **Restore all four** enables the complete set for the current theme.
Preferences live in `~/.local/state/rice/widgets.json`.

- The clock and date follow the theme. Perilune keeps its lunar clock and
  places the other widgets below it. Other themes use a compact panel placed
  for the default wallpaper.
- Weather shares Waybar’s `wttrbar` reading and the location from
  `rice-mode location`. A cached reading is marked when offline and expires
  after two hours.
- Music follows an active MPRIS player. Click previous, play/pause or next
  when a track is available. The ring shows progress for tracks with a duration.
- CPU, memory and root filesystem usage refresh every three seconds.

The desktop layer sits behind applications, takes no keyboard focus and
only accepts clicks on the playback controls. Use `rice-widgets status` to
inspect the selection, `rice-widgets off` or `rice-widgets on` to hide or
show it, and `rice-widgets sync` to rebuild the layers.

## Workspace overview

![A window being dragged between workspace previews](../assets/features/overview.webp)

Press **Super + O** to see all ten workspaces on the focused display.
The upper row mirrors HDMI-A-1 (6–10) and the lower row mirrors DP-3 (1–5).
Filled numbers mark the workspaces currently on screen. The outline shows
the keyboard selection.

- Click a preview to focus a window or click a workspace number to switch.
- Drag a window or its app icon onto another card. Both displays stay on
  their current workspaces. **Ctrl + Z** undoes the last move while open.
- Use the arrows to select a card and **Tab** or **Shift + Tab** to cycle
  through its windows. Press **Enter** to focus the selection.
- **1–0** switches directly. **Shift + 1–0** moves the selected window.
  Use **0** for workspace 10.
- **Esc** cancels a drag or dismisses the overview.

`rice-overview` uses GTK layer shell and the current theme. It reads Hyprland
window geometry and refreshes individual previews with `grim -T` while open.
Previews stay in memory. Windows without a capture show an app icon.
Hidden windows and special workspaces are excluded. Pinned windows stay put.

## Volume and brightness overlays

![Animated volume and display brightness overlays](../assets/animations/osd.gif)

Use the media keys or scroll over Waybar’s speaker to change volume.
Right-click the speaker to mute. The microphone mute key controls the default
input. Audio appears on the focused monitor. Brightness keys adjust DP-3 over
DDC/CI and show the result there. The Quick Settings sliders provide their
own feedback.

The overlay slides in above the bottom edge, follows the active palette,
rounding and animation speed, then fades out. It accepts no mouse or keyboard
input. Repeated presses update one meter in five-point steps. A slow monitor
can briefly show an estimated value before the hardware adjustment completes.

Hyprland starts `rice-osd serve` at login. The next media key relaunches it
if needed. Run `rice-osd volume`, `rice-osd mic` or `rice-osd brightness`
to preview the current level without changing it.

[View still examples](../assets/features/osd.webp)

## Waybar controls

The centered bar keeps workspaces and media on the left, the date, clock and
weather in the middle, and system controls on the right. The icon on the far
left follows the active theme. Click it to open the theme picker or right-click
for that theme’s wallpapers. Click the clock to show or hide seconds.

Click the **sliders** beside the settings gear for CPU and RAM meters, temporary mail,
passwords, Bluetooth, updates, stay-awake mode, power profiles and the system
tray. Right-click the sliders to open btop. Hover for memory, swap and the
three largest processes.

Click the light bulb to toggle **Stay Awake**. The setting survives theme
changes, layout switches and Waybar restarts. The user service
`rice-awake.service` holds an idle lock until you turn it off or log out.
Manual lock and suspend still work. Night Riviera shows the bulb directly
on all three layouts.

The sliders show a warning even when the drawer is closed. CPU thresholds are
50% and 80%, and RAM thresholds are 70% and 90%. The helper samples every two
seconds and refreshes the process list every 15 seconds. Night Riviera's Board
and Island keep separate meters.

Click the media button to play or pause, right-click for next, or middle-click
for previous. The media and download helpers use `python-gobject` with
Playerctl and Gio to follow changes. Only long playing titles scroll.
Hover over Wi-Fi for the network name and traffic. Right-click the clock to
switch calendar views.

See [Waybar styles and layouts](customization.md#waybar-styles-and-layouts) for profile selection. The optional Seed4 module needs the external personal scripts `seed4` and `seed4-toggle`.

### Package updates

The package icon shows pending Arch repository upgrades. Hover to see up to ten packages and their version changes. Left-click to run `sudo pacman -Syu` in Kitty. While the terminal is open, the count changes to an ellipsis and additional clicks are ignored. Closing the terminal triggers a fresh check, including after a cancellation.

Waybar hides the icon when no upgrades remain. If the check fails, it shows **!**. Right-click to retry or recheck the count between hourly checks.

### Temporary mail and passwords

- The [temporary mail module](../bin/.local/bin/tempmail-waybar) polls temp-mail.org every 30 seconds. Left-click to copy the address, middle-click to create a new one and right-click to open the inbox. A red icon signals an error. The address and API token live in `~/.local/state/tempmail-waybar`. Remove `custom/tempmail` from `group/tools` and `group/island-status` to disable it.
- Left-click the [password generator](../bin/.local/bin/passgen-waybar) to copy a password. Right-click to choose character sets and a length from 4 to 64. The default is 12 with all sets enabled. Options live in `~/.local/state/passgen-waybar/options.json`. Clipboard managers can retain copied passwords. The command `passgen-waybar print` writes a password to the terminal instead.

## Browser downloads in the bar

The optional `custom/downloads` module shows active Chrome and Firefox downloads. Hover for filenames, speed and progress. Click to open the browser with the newest download. A small browser extension sends updates to the `com.rice.downloads` native host. It writes snapshots to `~/.cache/rice/downloads/` that `rice-downloads-status` merges for Waybar.

Run `rice-downloads-install` to install the native host manifests and the unpacked extension in your home directory.

- In **Chrome**, open `chrome://extensions` → *Developer mode* → *Load unpacked* → `~/.local/share/rice/download-extension/chrome`.
- In **Firefox**, open `about:debugging#/runtime/this-firefox` → *Load Temporary Add-on* → `~/.local/share/rice/download-extension/firefox/manifest.json`. Repeat after a restart or sign the extension for permanent use.

Use `rice-downloads-install --check` to check the paths or `rice-downloads-install --uninstall` to remove the host and files. The default bar, Night Riviera board and island include downloads. Minimal hides them. Private downloads require explicit browser permission. Opening the downloads view uses `wtype` to send Ctrl + J, with the browser downloads URL as a fallback.

## Notifications

![SwayNC stylesheet preview with two sample notifications](../assets/features/notify.webp)

Press **Super+N** to open SwayNC on DP-3. **Super+Shift+N** or a right-click
on the Waybar bell toggles Do Not Disturb. **Super+Ctrl+N** clears the list.
Theme changes reload the colors in place, keeping the list and mute setting.

If popups are missing, check the bell. **DND** means Do Not Disturb is on.
**Paused** means an app has requested silence. Open the center to resume
popups when appropriate. **Offline** means the notification service is
unavailable. Run `rice-doctor` to check notification delivery.

## Screenshots and OCR

`rice-screenshot` saves to `~/Pictures/Screenshots` (override with
`RICE_SCREENSHOT_DIR`) and copies the image to the clipboard. The preview
offers **Annotate** to open Satty and **Show in folder** to select the
saved image in Dolphin. The OCR
mode uses Tesseract with English and Hindi when available, copies the
recognized text, and keeps the source image. It can also be run directly.

```bash
rice-screenshot region
rice-screenshot output
rice-screenshot window
rice-screenshot full
rice-screenshot ocr
```

## Open a file from the clipboard

`Super+Shift+A` runs `rice-open-clipboard`, which decodes the newest `cliphist`
entry. Copied image or PDF bytes open in `swayimg` or `zathura`. Text is treated
as a path (`~`, quotes and `file://` URIs work). When the entry is not an
existing file, a rofi prompt asks for a path and opens it with the same rules.

On first use, `theme-apply` seeds Dolphin’s global Icons view with previews using an extended attribute. Existing view preferences are preserved.

## Rofi launcher

![Rofi layout selector](../assets/features/rofi.webp)

Press **Super+A** to search apps. Click the tabs or use **Ctrl+Tab** to
switch between Apps, Run and Windows. Press **Super+Alt+A** to browse
miniature previews in your current colours. Use the arrow keys or type a
name. Enter applies the choice and opens the launcher. Escape cancels.

| Layout | Design | Automatic for |
|---|---|---|
| `receiver` | Tuner dial with two banks of presets | Shortwave |
| `vista` | Wallpaper panorama and two columns | Atmosphere, Provence, Lamplight, Alpenglow, Dune |
| `orbit` | Rounded launcher on the left | Perilune, Abyssal |
| `folio` | Numbered serif index | Marginalia, Vermeer, Night Riviera |
| `ink` | Vertical print alongside the list | Karesansui, Sumi, Yozakura |
| `gallery` | Five-column icon grid | Bauhaus, Gruvbox |
| `console` | Compact monospaced rows with result counts | Blueprint, Phosphor |
| `paddock` | Six shortcuts along the bottom | McLaren, Gulf, Red Bull |

Auto follows the desktop theme, with Vista as the fallback. Choosing a layout
pins its shape across theme switches. Colours always follow the active palette.
The clipboard, calculator, emoji picker, shortcut reference and file prompt
share the launcher styling. Long results use full-width rows, while the emoji
picker keeps aliases searchable and displays just the emoji and name.

```sh
rice-rofi --list          # display the current choice
rice-rofi --set gallery   # pin the grid without opening it
rice-rofi --set auto      # follow the desktop theme
rice-rofi --sync          # refresh the active layout and wallpaper crop
```

Edit layouts under `rofi/.config/rofi/styles/`. The launcher loads the active
style from `~/.cache/rice/rofi-active.rasi`. The theme pipeline refreshes it
and caches small wallpaper crops for Vista and Ink. Both work without an image.

Install `libqalculate` for the calculator.

## Terminal

![Kitty with the themed Starship prompt and Fastfetch summary](../assets/features/terminal.webp)

Open Kitty with **Super + T**. Each new terminal pane prints one short
Fastfetch summary. At 76 columns by 18 rows or larger it includes a pixel
landscape drawn in the active desktop colors. Smaller panes and fresh
installs use a three-line summary. Nested shells stay quiet. Run
`fastfetch` for the full hardware and software report.

Starship keeps the command line on its own row. The row above shows the
working directory, Git branch and changes, detected project tools, elapsed
time for commands over 1.5 seconds and a clock. A failed command turns
the prompt arrow red.

| Kitty shortcut | Action |
|---|---|
| `Ctrl+Shift+T` | New tab in the current directory |
| `Ctrl+Shift+Enter` | New pane in the current directory |
| `Ctrl+Shift+F9` | Open btop in a Resources tab |
| `Ctrl+Shift+F10` | Open Cava in a Spectrum tab |

The tab strip appears with the second tab. Kitty colors the focused split
and the selected tab with the same accent. btop uses the two accent colors
to separate its panels. Cava mirrors its spectrum across the center line
and blends both accents into the peaks. Press `q` in either tool to close it.

The interactive shell is **zsh**. `zsh-autosuggestions`,
`zsh-syntax-highlighting`, `zsh-history-substring-search` and
`zsh-completions` come from the official Arch packages. Suggestion and
highlight colours are generated from the hellwal palette into
`~/.cache/rice/zsh-colors.zsh`. The prompt is still Starship. Editing uses
emacs keybindings (forced with `bindkey -e` because `EDITOR=vim` would
otherwise make zsh start in vi mode). `Delete` deletes a character,
`Ctrl+Delete` deletes the next word, `Ctrl+Backspace` deletes the previous
word, and `Ctrl+Left`/`Ctrl+Right` move by word.

![Cava displaying mirrored frequency bars in the Perilune palette](../assets/features/cava.webp)

## Telegram Desktop

Telegram has no public “apply theme” command, so the generated package is
installed into its local profile once. Back up Telegram’s local profile and quit the app before running the installer.

```bash
# quit Telegram first
telegram-theme --install
telegram-theme --status
```

`--install` writes the theme into `~/.local/share/TelegramDesktop/tdata` and
points both Telegram theme keys (day and night) at the same file, so toggling
Telegram’s own night mode cannot escape the rice palette. `theme-apply` then
rewrites `~/.cache/rice/telegram.tdesktop-theme` on every wallpaper change.
Telegram watches that file and reloads it live. The package also includes a
soft, palette-tinted crop of the active wallpaper as `background.jpg`, so the
chat surface follows the rice instead of Telegram’s default doodle pattern.
`ffmpeg` is used for that background when available. Without it the theme
still loads and Telegram keeps its own chat background. The installer needs
`python-cryptography`. Day-to-day generation does not. The upstream palette
snapshot is tracked at
`telegram/.local/share/rice/telegram-base.tdesktop-palette`.

## Android emulator

The Android emulator is matched by its `Emulator` window class. The phone
window and its transient settings/toolbar panel stay floating above the tiled
app, and opening them does not take focus from the main window. The phone
parks against the right edge with a 60px strip for the panel. The emulator
keeps the panel attached when the phone is moved or resized.

## Animations

Hyprland uses a Material 3-inspired preset with spring-based window movement,
crisp pop-in/out for windows, slide-fade workspace changes, slide-fade special
workspaces, and fading layers. wlogout is matched on its real `logout_dialog`
layer namespace, so its backdrop is blurred and the overlay fades in. The
buttons fade in successively. Keyboard focus has an accent outline and hover
uses the current theme's selection colours.

## Power menu layouts

| Orbit | Pitlane |
|:---:|:---:|
| ![Orbit power controls](../assets/features/orbit.svg) | ![Pitlane power controls](../assets/features/pitlane.svg) |

Press `Super+Backspace` or click Waybar's power icon to toggle the menu on the
focused monitor. Right-click the icon or press `Super+Shift+Backspace` for
live previews. Browse with ↑ and ↓, then press Enter to save and open the menu.
Escape cancels. Small displays use a rofi list. `Super+Ctrl+Backspace` cycles
through the eight layouts and pins the next one.

**Follow desktop theme** is the default. A pinned layout keeps its shape
across theme changes and still updates its colours. The launcher remembers
the choice in `~/.cache/rice/wlogout-layout`. Removed layouts revert to automatic.

| Layout | Design | Automatic for |
|---|---|---|
| `switches` | Five switches with indicator lights | Shortwave |
| `orbit` | Five circular dials | Perilune, Abyssal |
| `ledger` | Vertical list | Night Riviera, Marginalia, Vermeer |
| `bloom` | Three pairs of petals | Karesansui, Sumi, Yozakura, Provence |
| `pitlane` | Five numbered switches | McLaren, Gulf, Red Bull |
| `cards` | Portrait medallions | Atmosphere, Lamplight, Alpenglow, Dune, unknown themes |
| `grid` | Six instrument keys | Blueprint, Phosphor |
| `attached` | Four joined tiles | Bauhaus, Gruvbox |

```sh
rice-logout --list           # show the saved choice and current theme default
rice-logout --preview orbit  # open with all actions disabled, without saving
rice-logout --set ledger     # pin a layout without opening it
rice-logout --set auto       # follow the desktop theme again
```

In a live menu, L locks, E logs out of Hyprland via `hyprshutdown`, R restarts
and S shuts down. U suspends in every layout except Attached. Bloom and Grid
show Hibernate (H) when logind supports it or Cancel (C) otherwise. Escape
dismisses any menu.

Under `~/.config/wlogout`, `layouts.json` maps themes to geometry and
`menu_art.py` draws both the picker previews and the SVG buttons. The launcher
stages them in a temporary directory per invocation. The base `layout` and
`style.css` also work as a text-only fallback for direct `wlogout` calls.
Attached and Grid take inspiration from [HyDE](https://github.com/prasanthrangan/hyprdots),
and Cards from [HyprNova](https://github.com/zDyant/HyprNova).

## Lock screen

![Light and dark Hyprlock layouts](../assets/features/hyprlock.webp)

`Super+L`, the power menu and idle locking all open Hyprlock through
hypridle. The next lock uses the selected theme's wallpaper, clock, accent
colours and password field. The field stays visible when empty. Its outline
changes for Caps Lock, authentication and failed attempts.

| Layout | Themes | Design |
|---|---|---|
| Perilune | Perilune | Open clock beside the moon, live lunar phase and a separate horizon on HDMI-A-1 |
| Almanac | Atmosphere, Lamplight, Alpenglow, Abyssal, Dune, Provence | Round dial and sunrise |
| Ink | Karesansui, Sumi, Yozakura | Paper scroll with a rising sun |
| Folio | Marginalia, Vermeer, Night Riviera | Double border, serif clock and italic date |
| Receiver | Shortwave | Split clock on the left and an illuminated tuning scale at login |
| Racing | McLaren, Gulf, Red Bull | Split racing stripe and slanted numerals |
| Instrument | Blueprint, Phosphor | Monospaced clock and registration marks |
| Gallery | Bauhaus, Gruvbox | Geometric shapes and bold numerals |

Wallpaper-derived palettes and unknown themes use Almanac. `rice-contrast`
writes the profile and palette together to `~/.config/hypr/hyprlock-colors.conf`.
Edit `hypr/.config/hypr/lock/` for individual layouts and `hyprlock.conf`
for shared widgets. Perilune uses the same local phase estimate as Waybar,
refreshed every 15 minutes. No lock screen captures the active workspace
for its wallpaper.

## SDDM

![McLaren SDDM login in the Qt test greeter](../assets/features/login.webp)

The Qt 6 login screen follows the desktop wallpaper, palette, corner radius
and lock screen style. Each light and dark wallpaper has its own framing.
On narrow screens the login form takes the full width.

See [SDDM setup and rollback](../system/sddm/README.md) to install or upgrade.
Preview the installed theme without ending the current session.

```bash
sddm-greeter-qt6 --test-mode --theme /usr/share/sddm/themes/rice
```
