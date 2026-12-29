# Rice login screen

SDDM loads this Qt 6 theme before login. The theme has a built-in wallpaper
and palette, so it can start without access to a home directory. It uses
Qt Quick Controls Basic and SDDM’s own user, session and keyboard models.

## Preview

Run either command from the repository root. Test mode uses sample data
and may hide power actions. Close the preview with your window manager.
Use dummy text only.

```bash
sddm-greeter-qt6 --test-mode --theme "$PWD/system/sddm/themes/rice"
sddm-greeter-qt6 --test-mode --theme /usr/share/sddm/themes/rice
```

Tab moves between controls. Enter in the password field signs in. Escape
clears the password. The keyboard switch appears when multiple layouts
are available. Reboot and shutdown require a second click within four seconds.

## Install or upgrade

The system theme is separate from Stow. Upgrading from the old `Colors.qml`
theme requires installing the new QML files and metadata once. Back up any
existing theme and SDDM configuration you want to keep. Run from the repo root.

```bash
theme=/usr/share/sddm/themes/rice
sudo install -d -m 0755 "$theme" "$theme/data" /etc/sddm.conf.d
sudo install -m 0644 system/sddm/themes/rice/{*.qml,metadata.desktop,background.jpg} "$theme/"
sudo install -m 0644 system/sddm/themes/rice/data/theme.conf "$theme/data/"
sudo chown root:root "$theme"
sudo chown "$USER:$(id -gn)" "$theme/data"
sudo install -m 0644 system/etc/sddm.conf.d/10-theme.conf /etc/sddm.conf.d/
```

For automatic updates, select a theme with `rice-theme` or change the
wallpaper with `wall`. The next greeter start picks up the changes. Restarting
SDDM ends the desktop session, so use test mode for previews.

## How matching works

`rice-contrast` renders `~/.cache/rice/sddm.conf` from the selected palette,
lock screen profile, window rounding and wallpaper focus point. `theme-apply`
stages the settings and image before replacing each file in `data/`.
Qt detects the image format from the file contents. If the image cannot load,
the bundled `background.jpg` takes its place.

The wallpaper and settings in `data/` are readable before login and shared
by all users. Only that directory needs to be writable for updates. For a
fixed theme, keep it root-owned and install the two files manually after
choosing a wallpaper.

```bash
sudo install -m 0644 ~/.cache/rice/sddm.conf /usr/share/sddm/themes/rice/data/theme.conf
sudo install -m 0644 ~/.cache/rice/wallpaper /usr/share/sddm/themes/rice/data/wallpaper
```

## Rollback

Switch to a TTY with Ctrl+Alt+F3 if needed. Restore the previous SDDM
configuration or disable the Rice override and reboot when ready.

```bash
sudo mv /etc/sddm.conf.d/10-theme.conf /etc/sddm.conf.d/10-theme.conf.disabled
```
