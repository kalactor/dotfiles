# Contributing and maintaining the showcase

[Home](../README.md) · [Architecture](architecture.md) · [Create a theme](customization.md#build-a-static-theme) · [Artwork](credits.md)

## Check a change

Work from the repository root. Keep machine-specific changes, generated palettes and private settings separate from shared defaults. Include the affected theme, light or dark mode, monitor arrangement and reproduction steps when reporting a problem.

```bash
./tests/smoke.sh
git diff --check
```

The smoke suite checks syntax, unit fixtures, failure handling, an isolated Stow install and repository hygiene. It reads live binding metadata when a Hyprland session is available. For a configured desktop, include the full health check with `RICE_LIVE_CHECKS=1 ./tests/smoke.sh`.

For changes to colors or artwork, run `rice-theme-audit --theme perilune` with the affected slug and both modes installed. Check text over the brightest and darkest parts of the image. Try the theme picker, Waybar, notifications and a transparent terminal in each mode. Update the [gallery](themes.md) and [credits](credits.md) alongside the change.

## Regenerate the gallery

[showcase.py](../scripts/showcase.py) draws each default wallpaper at 1920 × 1080 with the repository’s GTK widget artwork, Waybar preview and Perilune clock. It renders in an offscreen window with fixed weather, time, player and activity data. No personal windows are captured. The bar is a preview of the profile, so module placement and live readings can differ from a running Waybar.

Use Python 3, PyGObject, Pycairo, GTK 3, gtk-layer-shell, Playerctl, ImageMagick, Xvfb and xauth. Install the [desktop fonts](installation.md#check-the-software) first. Run the following from the checkout. Perilune includes both wallpapers.

```bash
xvfb-run -a env GDK_BACKEND=x11 NO_AT_BRIDGE=1 TZ=UTC \
  python3 scripts/showcase.py --theme perilune --output /tmp/rice-preview
```

Inspect `/tmp/rice-preview/themes/` and `/tmp/rice-preview/palettes/`. Repeat `--theme` to select several themes. Omit `--output` to replace the matching repository images. Each SVG carries the exact hex values of six palette roles. Bundled wallpapers take priority. Other themes require the default images at the paths in their `theme.conf` files. The script checks for missing artwork before writing previews.

Once [all default artwork](credits.md) is available, refresh the full gallery.

```bash
xvfb-run -a env GDK_BACKEND=x11 NO_AT_BRIDGE=1 TZ=UTC \
  python3 scripts/showcase.py
```

## Feature images

The [desktop tour](features.md) uses separate application previews and staged captures. The power menus come from the menu artwork renderer, the notification example uses the SwayNC stylesheet with sample messages, and the login screen uses SDDM test mode. The theme comparison and overlay recordings have still alternatives. The gallery script only updates theme images and palette strips.

Use a clean profile and sample data for future captures. Check window titles, usernames, network names, clipboard contents, device identifiers, notifications and metadata before including images. Link each preview to the matching instructions and record artwork sources and usage terms.

## Ideas for future work

- Make monitor roles configurable in one place for laptop and single-display setups.
- Add side-by-side previews of the same theme at different screen sizes.
- Expand offline artwork coverage where the original creators permit redistribution.
