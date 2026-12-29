#!/usr/bin/env python3
"""Stream SwayNC status to Waybar without leaving a client behind on reload."""

import json

from gi.repository import Gio, GLib

BUS = "org.erikreider.swaync.cc"


def status(count, dnd, inhibited):
    state = ("dnd-" if dnd else "") + ("inhibited-" if inhibited else "")
    state += "notification" if count else "none"
    label = "DND" if dnd else "Paused" if inhibited else ""
    lines = [f"{count} notification{'s' if count != 1 else ''}"]
    if dnd:
        lines.append("Do Not Disturb is on. Right-click to turn it off.")
    if inhibited:
        lines.append("An app has paused popups. Check the notification center.")
    lines.append("Click to open · Right-click for DND · Middle-click to clear")
    text = " ".join(filter(None, (label, str(count) if count else "")))
    return {"text": text, "alt": state, "class": state, "tooltip": "\n".join(lines)}


def emit(data):
    # Only reserve space after the bell when there is a count or status.
    if data["text"]:
        data = {**data, "text": "\u2002" + data["text"]}
    print(json.dumps(data), flush=True)


def refresh(proxy, *_):
    if not proxy.get_name_owner():
        emit({"text": "Offline", "alt": "none", "class": "offline",
              "tooltip": "SwayNC is unavailable"})
        return
    try:
        # GetSubscribeData and SubscribeV2 use different field orders.
        dnd, _, count, inhibited = proxy.call_sync(
            "GetSubscribeData", None, Gio.DBusCallFlags.NONE, 2000, None
        ).unpack()[0]
    except GLib.Error as error:
        raise SystemExit(error)
    emit(status(count, dnd, inhibited))


def on_signal(proxy, sender, name, params):
    if name == "SubscribeV2":
        count, dnd, _, inhibited = params.unpack()
        emit(status(count, dnd, inhibited))


def main():
    proxy = Gio.DBusProxy.new_for_bus_sync(
        Gio.BusType.SESSION, Gio.DBusProxyFlags.NONE, None, BUS,
        "/org/erikreider/swaync/cc", BUS, None
    )
    proxy.connect("g-signal", on_signal)
    proxy.connect("notify::g-name-owner", refresh)
    refresh(proxy)
    GLib.MainLoop().run()


if __name__ == "__main__":
    main()
