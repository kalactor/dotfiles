#!/usr/bin/env bash
# checkupdates returns 2 when there are no upgrades.
if packages=$(checkupdates); then
    count=$(grep -c . <<< "$packages")
    printf '{"text":"%s","class":"has-updates","tooltip":"%s available updates"}\n' "$count" "$count"
elif [[ $? == 2 ]]; then
    printf '{"text":""}\n'
else
    printf '{"text":"!","class":"error","tooltip":"Could not check for updates"}\n'
fi
