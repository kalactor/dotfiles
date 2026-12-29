#!/usr/bin/env bash
set -uo pipefail

refresh() {
    # Match custom/updates.signal, including a bar started during the upgrade.
    pkill -RTMIN+12 -H -u "$UID" -x waybar || true
}

case ${1:-status} in
    refresh) refresh; exit 0 ;;
    status|upgrade) ;;
    *) echo "usage: updates.sh [status|upgrade|refresh]" >&2; exit 2 ;;
esac

runtime=${XDG_RUNTIME_DIR:-"$HOME/.cache"}/rice
mkdir -p "$runtime" || exit 1
exec 9>"$runtime/waybar-upgrade.lock" || exit 1
if [[ ${1:-} == upgrade ]]; then
    flock -n 9 || exit 0
    # Wait for Kitty, even when pacman is cancelled or fails. Release the lock
    # before waking Waybar so the new check sees the actual package state.
    trap 'exec 9>&-; refresh' EXIT
    refresh
    kitty -e sudo pacman -Syu 9>&-
    exit $?
fi

if ! flock -sn 9; then
    printf '%s\n' '{"text":"…","class":"updating","tooltip":"Update terminal open. Checking again when it closes."}'
    exit 0
fi
exec 9>&-

# checkupdates returns 2 when there are no upgrades. Never infer success
# from the terminal exit status, since packages can be skipped or held back.
if packages=$(timeout 45s checkupdates); then
    jq -Rsc '
        split("\n") | map(select(length > 0)) | length as $n |
        if $n == 0 then {text: ""}
        else {
            text: ($n | tostring),
            class: "has-updates",
            tooltip: ([
                (if $n == 1 then "1 package update" else "\($n) package updates" end),
                "",
                (.[:10][] | gsub(" -> "; " → ") | @html),
                (if $n > 10 then "… and \($n - 10) more" else empty end),
                "",
                "Click to upgrade · Right-click to recheck"
            ] | join("\n"))
        } end
    ' <<< "$packages"
elif [[ $? == 2 ]]; then
    printf '{"text":""}\n'
else
    printf '%s\n' '{"text":"!","class":"error","tooltip":"Could not check for package updates. Right-click to retry."}'
fi
