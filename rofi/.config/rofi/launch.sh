#!/usr/bin/env bash
# Restore the optional layout after a cache cleanup. A plain Rofi list still
# works if the desktop helper is unavailable.
active="$HOME/.cache/rice/rofi-active.rasi"
if [[ ! -s "$active" ]] && [[ -x "$HOME/.local/bin/rice-rofi" ]]; then
    "$HOME/.local/bin/rice-rofi" --sync
fi
exec rofi -show drun
