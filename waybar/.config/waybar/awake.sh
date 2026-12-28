#!/usr/bin/env bash
# Only control our own session's inhibitor. Other apps may also hold idle locks.
set -uo pipefail

if [[ ${1:-} == toggle ]]; then
    if systemctl --user is-active --quiet rice-awake.service; then
        action=stop
    else
        action=start
    fi
    if ! systemctl --user "$action" rice-awake.service; then
        notify-send -a Waybar "Stay Awake" "Could not $action rice-awake.service"
        exit 1
    fi
    exit 0
fi

if ! systemd-inhibit --list --json=short | jq -ce --argjson uid "$UID" '
    if any(.[]; .uid == $uid and .who == "rice-awake" and .what == "idle" and .mode == "block")
    then {text:"󰛨", class:"activated", tooltip:"Stay Awake: ON"}
    else {text:"󰛩", class:"deactivated", tooltip:"Stay Awake: OFF"}
    end'; then
    printf '%s\n' '{"text":"!","class":"error","tooltip":"Could not check Stay Awake"}'
fi
