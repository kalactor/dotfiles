"""Hyprland geometry and commands for the two rows in monitors.lua."""
from dataclasses import dataclass
import json
import re
import subprocess


ROWS = ((6, 7, 8, 9, 10), (1, 2, 3, 4, 5))
SPACES = range(1, 11)


@dataclass(frozen=True)
class Rect:
    x: float
    y: float
    w: float
    h: float

    def contains(self, x, y):
        return self.x <= x < self.x + self.w and self.y <= y < self.y + self.h

    def inset(self, d):
        return Rect(self.x + d, self.y + d, self.w - 2*d, self.h - 2*d)

    def project(self, relative):
        return Rect(self.x + relative.x*self.w, self.y + relative.y*self.h,
                    relative.w*self.w, relative.h*self.h)

    def blend(self, other, t):
        return Rect(self.x + (other.x-self.x)*t, self.y + (other.y-self.y)*t,
                    self.w + (other.w-self.w)*t, self.h + (other.h-self.h)*t)


@dataclass(frozen=True)
class Window:
    address: str
    token: str
    workspace: int
    name: str
    area: Rect
    pinned: bool

    @property
    def key(self):
        return self.address, self.token


@dataclass
class Desktop:
    focused: dict
    active: dict
    windows: list[Window]

    def on(self, workspace):
        return [win for win in self.windows if win.workspace == workspace]

    def find(self, key):
        return next((win for win in self.windows if win.key == key), None)


def parse(monitors, clients):
    outputs = {m["id"]: m for m in monitors if not m.get("disabled")}
    if not outputs:
        raise ValueError("No display available")
    focused = next((m for m in outputs.values() if m["focused"]), next(iter(outputs.values())))
    active = {m["activeWorkspace"]["id"]: m["name"] for m in outputs.values()}
    windows = []
    # Paint floating windows last, with the most recently focused one on top.
    for c in sorted(clients, key=lambda c: (c.get("floating", False), -c.get("focusHistoryID", 0))):
        ws = c["workspace"]["id"]
        m = outputs.get(c["monitor"])
        if not m or ws not in SPACES or c["hidden"] or not c["mapped"]:
            continue
        width, height = m["width"], m["height"]
        if m.get("transform", 0) % 2:
            width, height = height, width
        sx, sy = m["scale"]/width, m["scale"]/height
        x, y = c["at"]
        w, h = c["size"]
        if w <= 0 or h <= 0:
            continue
        area = Rect((x-m["x"])*sx, (y-m["y"])*sy, w*sx, h*sy)
        name = c.get("class") or c.get("initialClass") or "Window"
        windows.append(Window(c["address"], c.get("stableId") or "", ws, name, area, c.get("pinned", False)))
    return Desktop(focused, active, windows)


def hypr(*args):
    result = subprocess.run(["hyprctl", *args], capture_output=True, text=True, timeout=1.5, check=True)
    return result.stdout.strip()


def read():
    return parse(json.loads(hypr("-j", "monitors")), json.loads(hypr("-j", "clients")))


def capture(win):
    # -T requests just this toplevel, even on an inactive workspace. Never fall
    # back to output capture or write the user's window contents to a file.
    if not re.fullmatch("[0-9a-fA-F]+", win.token):
        return None
    image = subprocess.run(["grim", "-T", win.token, "-s", "0.2", "-t", "png", "-l", "1", "-"],
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=1.5)
    return image.stdout if image.returncode == 0 else None


def dispatch(workspace, win=None):
    """Focus a card/window, or silently move a window to a different card."""
    if type(workspace) is not int or workspace not in SPACES:
        raise ValueError("Unknown workspace")
    if win is None:
        reply = hypr("dispatch", f"hl.dsp.focus({{workspace={workspace}}})")
    else:
        if (not re.fullmatch("0x[0-9a-fA-F]+", win.address)
                or not re.fullmatch("[0-9a-fA-F]+", win.token)
                or type(win.workspace) is not int or win.workspace not in SPACES):
            raise ValueError("Window identity unavailable")
        moving = workspace != win.workspace
        if moving and win.pinned:
            raise ValueError("Pinned window")
        action = (f"window.move({{window=w,workspace={workspace},follow=false}})"
                  if moving else "focus({window=w})")
        # Validate and act in one compositor call. A closed window's address
        # may have been reused by the time the pointer is released.
        movable = " and not w.pinned" if moving else ""
        verify = f" assert(w.workspace.id=={workspace})" if moving else ""
        reply = hypr("eval", "(function() "
                     f"local w=hl.get_window('address:{win.address}') "
                     f"assert(w and w.mapped and not w.hidden and tostring(w.stable_id)=='{win.token}' "
                     f"and w.workspace.id=={win.workspace}{movable}) "
                     f"hl.dispatch(hl.dsp.{action}){verify} end)()")
    if reply != "ok":
        raise RuntimeError("Window or workspace unavailable")


# Shared logical coordinates for painting and pointer hit testing.
WIDTH, HEIGHT = 1720, 824
CARD_W, PREVIEW_H, CARD_H = 320, 180, 232
CLOSE = Rect(1648, 28, 40, 40)
CARDS = {ws: Rect(28 + col*336, 156 + row*306, CARD_W, CARD_H)
         for row, spaces in enumerate(ROWS) for col, ws in enumerate(spaces)}


def viewport(width, height):
    scale = min(width/1780, height/880, 1.3)
    return scale, (width - WIDTH*scale)/2, (height - HEIGHT*scale)/2


def preview(ws):
    card = CARDS[ws]
    return Rect(card.x, card.y, CARD_W, PREVIEW_H)


def handles(ws, windows):
    card = CARDS[ws]
    size = min(32, 178/max(1, len(windows)))
    for i, win in enumerate(windows):
        yield win, Rect(card.x + CARD_W - 12 - size*(len(windows)-i),
                        card.y + PREVIEW_H + (52-size)/2, size, size)


def hit(desktop, x, y):
    for ws, card in CARDS.items():
        if not card.contains(x, y):
            continue
        windows = desktop.on(ws)
        for win, box in handles(ws, windows):
            if box.contains(x, y):
                return ws, win
        screen = preview(ws)
        if screen.contains(x, y):
            for win in reversed(windows):
                if screen.project(win.area).contains(x, y):
                    return ws, win
        return ws, None
    return None, None


def navigate(ws, key):
    row = ROWS[0] if ws in ROWS[0] else ROWS[1]
    if key in ("Up", "Down"):
        return (ROWS[0] if key == "Up" else ROWS[1])[row.index(ws)]
    return row[(row.index(ws) + (1 if key == "Right" else -1)) % len(row)]
