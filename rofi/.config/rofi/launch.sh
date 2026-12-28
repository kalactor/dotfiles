#!/usr/bin/env bash
if [[ -f $HOME/.cache/rice/theme-name && $(<"$HOME/.cache/rice/theme-name") == perilune ]]; then
    exec rofi -show drun -theme "$HOME/.config/rofi/perilune.rasi" -display-drun '◉' -show-icons
fi
exec rofi -show drun
