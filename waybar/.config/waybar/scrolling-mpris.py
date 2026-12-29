#!/usr/bin/env python3
"""Listen for player changes, animating only long, actively playing titles."""
from __future__ import annotations

import html
import json

GLYPHS = {"paused": "", "playing": "", "stopped": ""}
EMPTY_GLYPH = ""
EMPTY_TOOLTIP = "Nothing playing"
SCROLL_TEXT_LENGTH = 23


def empty_output():
    return {"text": EMPTY_GLYPH, "tooltip": EMPTY_TOOLTIP, "class": "empty"}


def frame(status: str, title: str, offset: int = 0) -> dict:
    if not title:
        return empty_output()
    visible = title
    if len(title) > SCROLL_TEXT_LENGTH:
        if status == "playing":
            loop = title + "   "
            start = offset % len(loop)
            visible = (loop + loop)[start:start + SCROLL_TEXT_LENGTH]
        else:
            visible = title[:SCROLL_TEXT_LENGTH - 1] + "…"
    return {
        "text": f"{GLYPHS.get(status, EMPTY_GLYPH)}\u2002{html.escape(visible)}",
        "tooltip": f"{status.title()}: {html.escape(title)}",
        "class": status,
    }


def main():
    import gi
    gi.require_version("Playerctl", "2.0")
    from gi.repository import GLib, Playerctl

    manager = Playerctl.PlayerManager()
    timer = None
    current = None

    def refresh(*_):
        nonlocal timer, current
        players = manager.props.players
        player = next((p for p in players if p.props.playback_status ==
                       Playerctl.PlaybackStatus.PLAYING), players[0] if players else None)
        status, title = "stopped", ""
        if player:
            try:
                status = player.props.playback_status.value_nick.lower()
                title = " ".join((player.get_title() or "").split())
            except GLib.Error:
                pass
        if current == (status, title):
            return
        current = status, title
        if timer is not None:
            GLib.source_remove(timer)
            timer = None
        offset = 0

        def emit():
            nonlocal offset
            print(json.dumps(frame(status, title, offset)), flush=True)
            offset += 1
            return True

        emit()
        if status == "playing" and len(title) > SCROLL_TEXT_LENGTH:
            timer = GLib.timeout_add(400, emit)

    def attach(manager, name):
        try:
            player = Playerctl.Player.new_from_name(name)
        except GLib.Error:
            return
        player.connect("metadata", refresh)
        player.connect("playback-status", refresh)
        manager.manage_player(player)
        refresh()

    manager.connect("name-appeared", attach)
    manager.connect("player-vanished", refresh)
    for name in manager.props.player_names:
        attach(manager, name)
    refresh()
    GLib.MainLoop().run()


if __name__ == "__main__":
    main()
