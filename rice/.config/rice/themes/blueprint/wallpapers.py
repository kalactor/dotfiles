#!/usr/bin/env python3
"""Generate original drafting-sheet wallpapers for the Blueprint theme."""

from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path

W, H = 3840, 2160
M = 110

PAPER = "#eef4f8"
INK = "#16405f"
GRID = "#9fc0d6"
RED = "#b23a48"
WHITE = "#ffffff"

CYAN_PAPER = "#071a2b"
CYAN_INK = "#d3ecf7"
CYAN_GRID = "#2f5f7d"
CYAN_RED = "#ff8f7f"
CYAN_ACCENT = "#58c8f0"

FONT = "JetBrains Mono, Noto Sans Mono, monospace"


def esc(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def line(x1, y1, x2, y2, color, width=2.2, dash=None, opacity=1.0):
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
        f'stroke="{color}" stroke-width="{width}" opacity="{opacity}"{extra}/>'
    )


def circle(cx, cy, r, color, width=2.2, fill="none", dash=None, opacity=1.0):
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{fill}" '
        f'stroke="{color}" stroke-width="{width}" opacity="{opacity}"{extra}/>'
    )


def ellipse(cx, cy, rx, ry, rot, color, width=2.2, dash=None, opacity=1.0):
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<ellipse cx="{cx:.2f}" cy="{cy:.2f}" rx="{rx:.2f}" ry="{ry:.2f}" '
        f'transform="rotate({rot} {cx:.2f} {cy:.2f})" fill="none" '
        f'stroke="{color}" stroke-width="{width}" opacity="{opacity}"{extra}/>'
    )


def poly(points, color, width=2.2, fill="none", closed=True, opacity=1.0):
    d = "M " + " L ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    if closed:
        d += " Z"
    return (
        f'<path d="{d}" fill="{fill}" stroke="{color}" '
        f'stroke-width="{width}" opacity="{opacity}"/>'
    )


def path(d, color, width=2.2, fill="none", opacity=1.0, dash=None):
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<path d="{d}" fill="{fill}" stroke="{color}" '
        f'stroke-width="{width}" opacity="{opacity}"{extra}/>'
    )


def text(x, y, s, size=28, color=INK, anchor="start", spacing=2.0,
         weight="normal", opacity=1.0):
    return (
        f'<text x="{x:.2f}" y="{y:.2f}" font-family="{FONT}" '
        f'font-size="{size}" fill="{color}" text-anchor="{anchor}" '
        f'letter-spacing="{spacing}" font-weight="{weight}" '
        f'opacity="{opacity}">{esc(s)}</text>'
    )


def polar(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.cos(a), cy + r * math.sin(a)


def arrow(x, y, dx, dy, color, size=22):
    """Filled triangular arrow head pointing along (dx, dy)."""
    length = math.hypot(dx, dy) or 1
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    p1 = (x, y)
    p2 = (x - ux * size + px * size * 0.30, y - uy * size + py * size * 0.30)
    p3 = (x - ux * size - px * size * 0.30, y - uy * size - py * size * 0.30)
    return f'<polygon points="{p1[0]:.2f},{p1[1]:.2f} {p2[0]:.2f},{p2[1]:.2f} {p3[0]:.2f},{p3[1]:.2f}" fill="{color}"/>'


def dim_h(x1, x2, y, label, color, paper, size=26):
    out = []
    out.append(line(x1, y, x2, y, color, 1.6, opacity=0.9))
    out.append(arrow(x1, y, -1, 0, color))
    out.append(arrow(x2, y, 1, 0, color))
    mid = (x1 + x2) / 2
    half = len(label) * size * 0.34 + 12
    out.append(f'<rect x="{mid-half:.2f}" y="{y-size*0.72:.2f}" width="{2*half:.2f}" '
               f'height="{size*1.2:.2f}" fill="{paper}"/>')
    out.append(
        f'<text x="{mid:.2f}" y="{y + 6:.2f}" font-family="{FONT}" font-size="{size}" '
        f'fill="{color}" text-anchor="middle" letter-spacing="2">{esc(label)}</text>'
    )
    return "".join(out)


def dim_v(x, y1, y2, label, color, paper, size=26, label_at=0.5):
    out = []
    out.append(line(x, y1, x, y2, color, 1.6, opacity=0.9))
    out.append(arrow(x, y1, 0, -1, color))
    out.append(arrow(x, y2, 0, 1, color))
    mid = y1 + (y2 - y1) * label_at
    half = len(label) * size * 0.34 + 12
    out.append(f'<rect x="{x-half:.2f}" y="{mid-size*0.72:.2f}" width="{2*half:.2f}" '
               f'height="{size*1.2:.2f}" fill="{paper}"/>')
    out.append(
        f'<text x="{x:.2f}" y="{mid + 6:.2f}" font-family="{FONT}" font-size="{size}" '
        f'fill="{color}" text-anchor="middle" letter-spacing="2">{esc(label)}</text>'
    )
    return "".join(out)


def leader(x1, y1, x2, y2, label, color, size=24, anchor="start"):
    out = [line(x1, y1, x2, y2, color, 1.4, opacity=0.85), circle(x1, y1, 5, color, 1.4, fill=color)]
    out.append(text(x2 + (10 if anchor == "start" else -10), y2 - 10, label, size, color, anchor=anchor))
    return "".join(out)


def gear(cx, cy, r, teeth, color, tooth=0.10, rot=0.0, spokes=0):
    pts = []
    n = teeth * 4
    for i in range(n):
        a = 2 * math.pi * i / n + rot
        phase = i % 4
        rr = r * (1 + tooth) if phase in (2, 3) else r * (1 - tooth)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    out = [poly(pts, color, 2.0)]
    out.append(circle(cx, cy, r, color, 1.4, dash="14 10", opacity=0.55))
    out.append(circle(cx, cy, r * (1 - tooth), color, 1.4, opacity=0.55))
    out.append(circle(cx, cy, r * 0.24, color, 2.0))
    out.append(circle(cx, cy, r * 0.10, color, 1.8))
    for k in range(spokes):
        a = 2 * math.pi * k / spokes + 0.3
        out.append(line(cx + r * 0.10 * math.cos(a), cy + r * 0.10 * math.sin(a),
                        cx + r * 0.72 * math.cos(a), cy + r * 0.72 * math.sin(a),
                        color, 7, opacity=0.9))
    return "".join(out)


def spiral(cx, cy, r0, r1, turns, color, width=1.8):
    pts = []
    steps = int(turns * 90)
    for i in range(steps + 1):
        t = i / steps
        a = 2 * math.pi * turns * t
        r = r0 + (r1 - r0) * t
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return poly(pts, color, width, closed=False)


def crosshair(cx, cy, r, color, width=1.6):
    return "".join([
        circle(cx, cy, r, color, width),
        line(cx - r * 1.5, cy, cx + r * 1.5, cy, color, width),
        line(cx, cy - r * 1.5, cx, cy + r * 1.5, color, width),
    ])


def sheet(palette, sheet_no, title, subtitle, body, notes):
    paper, ink, grid, red, accent = palette
    out = []
    out.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
    out.append(f'<rect width="{W}" height="{H}" fill="{paper}"/>')

    # Paper vignette and a faint diagonal tooth so it does not read as flat UI.
    out.append(
        f'<radialGradient id="vig" cx="46%" cy="42%" r="75%">'
        f'<stop offset="0%" stop-color="{paper}" stop-opacity="0"/>'
        f'<stop offset="100%" stop-color="#000000" stop-opacity="0.07"/>'
        f'</radialGradient>'
        f'<rect width="{W}" height="{H}" fill="url(#vig)"/>'
    )

    # Grid.
    out.append(f'<defs>')
    out.append(f'<pattern id="small" width="40" height="40" patternUnits="userSpaceOnUse">'
               f'<path d="M 40 0 L 0 0 0 40" fill="none" stroke="{grid}" stroke-width="1" opacity="0.30"/>'
               f'</pattern>')
    out.append(f'<pattern id="large" width="200" height="200" patternUnits="userSpaceOnUse">'
               f'<rect width="200" height="200" fill="url(#small)"/>'
               f'<path d="M 200 0 L 0 0 0 200" fill="none" stroke="{grid}" stroke-width="1.5" opacity="0.55"/>'
               f'</pattern>')
    out.append(f'</defs>')
    out.append(f'<rect x="{M}" y="{M}" width="{W-2*M}" height="{H-2*M}" fill="url(#large)" opacity="0.75"/>')

    # Border: double rule plus registration crosshairs.
    out.append(f'<rect x="{M}" y="{M}" width="{W-2*M}" height="{H-2*M}" fill="none" stroke="{ink}" stroke-width="3.2"/>')
    out.append(f'<rect x="{M+16}" y="{M+16}" width="{W-2*M-32}" height="{H-2*M-32}" fill="none" stroke="{ink}" stroke-width="1.2" opacity="0.8"/>')
    for x in (M, W - M):
        for y in (M, H - M):
            out.append(circle(x, y, 16, ink, 1.4))
            out.append(line(x - 36, y, x + 36, y, ink, 1.2))
            out.append(line(x, y - 36, x, y + 36, ink, 1.2))

    out.append(body)

    # Notes block, bottom left.
    nx, ny = M + 70, 1650
    out.append(line(nx, ny, nx + 760, ny, ink, 1.2, opacity=0.7))
    out.append(text(nx, ny + 42, "NOTES", 24, ink, spacing=6, weight="bold"))
    for i, note in enumerate(notes):
        out.append(text(nx, ny + 92 + i * 38, note, 22, ink, spacing=1.2, opacity=0.9))
    out.append(line(nx, ny + 92 + len(notes) * 38 + 8, nx + 760,
                    ny + 92 + len(notes) * 38 + 8, ink, 1.2, opacity=0.7))

    # Title block, bottom right.
    tx, ty, tw, th = 2760, 1660, 960, 330
    out.append(f'<rect x="{tx}" y="{ty}" width="{tw}" height="{th}" fill="{paper}" stroke="{ink}" stroke-width="2.4"/>')
    out.append(line(tx, ty + 72, tx + tw, ty + 72, ink, 1.4))
    out.append(line(tx, ty + 176, tx + tw, ty + 176, ink, 1.4))
    out.append(line(tx, ty + 252, tx + tw, ty + 252, ink, 1.4))
    out.append(line(tx + 640, ty + 252, tx + 640, ty + th, ink, 1.4))
    out.append(text(tx + 26, ty + 46, "RICE / DRAFTING DIVISION", 25, ink, spacing=3.2, weight="bold"))
    out.append(text(tx + tw - 26, ty + 46, f"SHEET {sheet_no} OF 04", 25, ink, anchor="end", spacing=2.4))
    out.append(text(tx + 26, ty + 140, title, 44, ink, spacing=3.0, weight="bold"))
    out.append(text(tx + 26, ty + 222, subtitle, 23, ink, spacing=2.0, opacity=0.85))
    out.append(text(tx + 26, ty + 286, "PROJECT  DESKTOP / BLUEPRINT", 21, ink, spacing=1.6))
    out.append(text(tx + 26, ty + 316, "DRAWN  2026-12-03    SCALE  NTS", 21, ink, spacing=1.6))
    out.append(text(tx + 664, ty + 286, "REV", 21, ink, spacing=2.0))
    out.append(text(tx + 664, ty + 316, "A", 26, ink, spacing=2.0, weight="bold"))
    out.append(text(tx + 800, ty + 286, "CHECK", 21, ink, spacing=2.0))
    out.append(text(tx + 800, ty + 316, "RK", 26, ink, spacing=2.0, weight="bold"))
    out.append(f'<circle cx="{tx + 890}" cy="{ty + 300}" r="18" fill="none" stroke="{red}" stroke-width="2"/>')
    out.append(line(tx + 862, ty + 300, tx + 918, ty + 300, red, 1.4))

    # Sheet index, top left, like a drawing register.
    out.append(text(M + 70, M + 70, "BLUEPRINT SERIES / 2026", 26, ink, spacing=4, weight="bold"))
    out.append(text(M + 70, M + 108, "PRUSSIAN INK ON DRAFTING PAPER", 21, ink, spacing=2.2, opacity=0.8))
    out.append(line(M + 70, M + 128, M + 760, M + 128, ink, 1.2, opacity=0.7))

    out.append('</svg>')
    return "".join(out)


def orrery(palette, dark=False):
    paper, ink, grid, red, accent = palette
    cx, cy = 1680, 1020
    b = []
    # Construction axes.
    b.append(line(cx - 780, cy, cx + 780, cy, red, 1.3, dash="52 18 8 18", opacity=0.55))
    b.append(line(cx, cy - 720, cx, cy + 720, red, 1.3, dash="52 18 8 18", opacity=0.55))
    for radius in (210, 300, 390, 480, 570, 660):
        b.append(circle(cx, cy, radius, ink, 1.8, opacity=0.9))
        b.append(circle(cx, cy, radius + 14, ink, 0.9, opacity=0.45))
    # Degree ticks and labels on the outer ring.
    for deg in range(0, 360, 5):
        r1 = 640 if deg % 30 else 620
        r2 = 676
        x1, y1 = polar(cx, cy, r1, deg)
        x2, y2 = polar(cx, cy, r2, deg)
        b.append(line(x1, y1, x2, y2, ink, 1.6, opacity=0.85))
    for deg in range(0, 360, 30):
        x, y = polar(cx, cy, 720, deg - 90)
        b.append(text(x, y + 8, f"{deg:03d}", 22, ink, anchor="middle", spacing=1.0, opacity=0.9))
    # Orbit ellipses and bodies.
    for rx, ry, rot, phase in ((690, 235, -18, 200), (540, 175, 24, 65), (430, 140, -8, 310)):
        b.append(ellipse(cx, cy, rx, ry, rot, ink, 2.4, opacity=0.95))
        a = math.radians(phase)
        ex = cx + rx * math.cos(a) * math.cos(math.radians(rot)) - ry * math.sin(a) * math.sin(math.radians(rot))
        ey = cy + rx * math.cos(a) * math.sin(math.radians(rot)) + ry * math.sin(a) * math.cos(math.radians(rot))
        b.append(circle(ex, ey, 16, ink, 2.0))
        b.append(circle(ex, ey, 34, ink, 1.0, dash="5 7", opacity=0.7))
        b.append(crosshair(ex, ey, 48, red, 1.1))
    # Sun.
    b.append(circle(cx, cy, 72, ink, 2.4))
    b.append(circle(cx, cy, 46, ink, 1.2, dash="6 8", opacity=0.7))
    for deg in range(0, 360, 15):
        x1, y1 = polar(cx, cy, 78, deg)
        x2, y2 = polar(cx, cy, 96, deg)
        b.append(line(x1, y1, x2, y2, ink, 1.4))
    # Central column and section hatch on the ring band.
    b.append(line(cx - 24, cy + 676, cx + 24, cy + 676, ink, 2.0))
    b.append(line(cx - 24, cy + 676, cx - 24, cy + 730, ink, 2.0))
    b.append(line(cx + 24, cy + 676, cx + 24, cy + 730, ink, 2.0))
    b.append(line(cx - 24, cy + 730, cx + 24, cy + 730, ink, 2.0))
    # Dimensions.
    b.append(dim_h(cx - 660, cx + 660, cy + 790, "D 1320.0", ink, paper))
    b.append(dim_v(cx - 820, cy - 660, cy + 660, "R 660.0", ink, paper, label_at=0.28))
    # Leaders.
    b.append(leader(cx + 500, cy - 330, cx + 760, cy - 500, "ORBIT III / 687 d", ink, anchor="start"))
    b.append(leader(cx - 430, cy - 300, cx - 760, cy - 470, "OUTER RING / TI 6-4", ink, anchor="end"))
    b.append(leader(cx + 70, cy - 70, cx + 330, cy - 250, "PRIMARY / G2V", ink, anchor="start"))
    b.append(leader(cx - 350, cy + 420, cx - 620, cy + 560, "ECLIPTIC PLANE / 23.44 deg", ink, anchor="end"))
    # Compass rose, lower left of the drawing.
    rx, ry = 690, 1450
    b.append(circle(rx, ry, 86, ink, 1.6))
    b.append(circle(rx, ry, 66, ink, 1.0, dash="4 7", opacity=0.7))
    for deg in range(0, 360, 45):
        x1, y1 = polar(rx, ry, 66, deg)
        x2, y2 = polar(rx, ry, 108 if deg % 90 else 124, deg)
        b.append(line(x1, y1, x2, y2, ink, 1.6))
    b.append(poly([(rx, ry - 100), (rx + 22, ry), (rx, ry + 100), (rx - 22, ry)], ink, 1.4, fill=ink, opacity=0.8))
    b.append(text(rx, ry - 138, "N", 26, ink, anchor="middle", spacing=2, weight="bold"))
    b.append(text(rx, ry + 162, "AZIMUTH / TRUE NORTH", 18, ink, anchor="middle", spacing=1.4, opacity=0.8))
    return sheet(palette, "01", "EPICYCLIC ORRERY",
                 "PLATE I / CONCENTRIC ORBIT ASSEMBLY",
                 "".join(b),
                 ["1. ALL DIMENSIONS IN SHEET UNITS",
                  "2. GRID 40 x 40 / MAJOR 200",
                  "3. INK: PRUSSIAN BLUE / MARK: RED PENCIL",
                  "4. TOLERANCE +/- 0.2 UNLESS NOTED"])


def escapement(palette, dark=False):
    paper, ink, grid, red, accent = palette
    b = []
    # Large gear.
    gx, gy, gr = 1370, 1010, 360
    b.append(gear(gx, gy, gr, 40, ink, 0.085, spokes=6))
    # Pinion meshing at lower right.
    px, py, pr = 1960, 1260, 150
    b.append(gear(px, py, pr, 16, ink, 0.12, spokes=4))
    b.append(line(gx, gy, px, py, red, 1.2, dash="40 14 6 14", opacity=0.55))
    # Balance wheel.
    bx, by, br = 2450, 900, 300
    b.append(circle(bx, by, br, ink, 2.6))
    b.append(circle(bx, by, br - 18, ink, 1.2, opacity=0.6))
    b.append(circle(bx, by, br * 0.30, ink, 2.0))
    b.append(circle(bx, by, br * 0.11, ink, 1.8))
    for k in range(3):
        a = math.radians(90 + k * 120)
        b.append(line(bx + br * 0.11 * math.cos(a), by + br * 0.11 * math.sin(a),
                      bx + (br - 22) * math.cos(a), by + (br - 22) * math.sin(a), ink, 8))
    b.append(spiral(bx, by, 34, br * 0.82, 9.5, ink, 1.7))
    b.append(crosshair(bx, by, br + 46, red, 1.1))
    # Pallet fork between the gear and the balance.
    fx, fy = 2070, 1000
    b.append(circle(fx, fy, 26, ink, 2.2))
    b.append(poly([(fx, fy), (fx + 140, fy - 92), (fx + 190, fy - 76), (fx + 120, fy - 8)], ink, 2.2))
    b.append(poly([(fx, fy), (fx - 26, fy + 120), (fx + 24, fy + 140), (fx + 52, fy + 24)], ink, 2.2))
    b.append(poly([(fx + 188, fy - 80), (fx + 208, fy - 116), (fx + 226, fy - 92)], red, 1.8, fill=red, opacity=0.85))
    b.append(poly([(fx + 50, fy + 42), (fx + 80, fy + 70), (fx + 44, fy + 82)], red, 1.8, fill=red, opacity=0.85))
    # Bridge outline.
    b.append(path(f"M {gx-460},{gy-300} L {gx-360},{gy-470} L {gx+180},{gy-430} "
                  f"L {gx+300},{gy-250} L {gx+250},{gy+310} L {gx-120},{gy+430} "
                  f"L {gx-420},{gy+250} Z", ink, 1.2, opacity=0.35, dash="18 14"))
    for x, y in ((gx - 400, gy - 340), (gx + 240, gy - 400), (gx + 270, gy + 280), (gx - 320, gy + 350)):
        b.append(crosshair(x, y, 14, ink, 1.2))
    # Dimensions and leaders.
    b.append(dim_h(gx - gr, gx + gr, gy + 520, "D 720.0", ink, paper))
    b.append(dim_v(bx + br + 90, by - br, by + br, "D 600.0", ink, paper))
    b.append(leader(gx + 240, gy - 210, gx + 520, gy - 350, "RATCHET WHEEL / 40 T", ink, anchor="start"))
    b.append(leader(px + 90, py + 70, px + 330, py + 210, "PINION / 16 T", ink, anchor="start"))
    b.append(leader(bx - 210, by - 210, bx - 500, by - 350, "BALANCE / 28800 vph", ink, anchor="end"))
    b.append(leader(fx - 20, fy + 100, fx - 290, fy + 240, "PALLET FORK / JEWELED", ink, anchor="end"))
    b.append(leader(bx + 120, by + 150, bx + 360, by + 300, "HAIRSPRING / 9.5 TURNS", ink, anchor="start"))
    # Section cut A-A.
    b.append(line(gx - 560, gy + 600, bx + 420, gy + 600, red, 1.2, dash="60 16 10 16", opacity=0.6))
    b.append(text(gx - 610, gy + 610, "A", 30, red, anchor="middle", weight="bold"))
    b.append(text(bx + 470, gy + 610, "A", 30, red, anchor="middle", weight="bold"))
    return sheet(palette, "02", "REGULATOR / ESCAPEMENT",
                 "PLATE II / TIMEKEEPING TRAIN",
                 "".join(b),
                 ["1. GEAR MODULE 0.8 / PRESSURE ANGLE 20 deg",
                  "2. PITCH CIRCLES SHOWN DASHED",
                  "3. JEWELS MARKED IN RED PENCIL",
                  "4. ASSEMBLY TORQUE 0.6 N m"])


def celestial(palette, dark=True):
    paper, ink, grid, red, accent = palette
    cx, cy = 1900, 1050
    b = []
    # Polar grid.
    for r in range(120, 760, 80):
        b.append(circle(cx, cy, r, ink, 1.4, opacity=0.8))
        b.append(circle(cx, cy, r + 4, ink, 0.8, opacity=0.35))
    for deg in range(0, 360, 15):
        x1, y1 = polar(cx, cy, 120, deg)
        x2, y2 = polar(cx, cy, 820, deg)
        b.append(line(x1, y1, x2, y2, ink, 1.1, opacity=0.45))
    # Degree ring.
    b.append(circle(cx, cy, 820, ink, 2.4))
    b.append(circle(cx, cy, 850, ink, 1.0, opacity=0.6))
    for deg in range(0, 360, 5):
        inner = 820 if deg % 10 else 804
        x1, y1 = polar(cx, cy, inner, deg)
        x2, y2 = polar(cx, cy, 850, deg)
        b.append(line(x1, y1, x2, y2, ink, 1.4, opacity=0.8))
    for deg in range(0, 360, 30):
        x, y = polar(cx, cy, 892, deg - 90)
        b.append(text(x, y + 8, f"{deg:03d}", 22, ink, anchor="middle", spacing=1.0))
    # Ecliptic and offset rete circles.
    b.append(circle(cx, cy, 610, ink, 2.0, opacity=0.9))
    b.append(circle(cx + 140, cy - 90, 510, ink, 1.6, opacity=0.7))
    b.append(ellipse(cx, cy, 700, 260, -22, ink, 1.4, dash="24 12", opacity=0.6))
    b.append(ellipse(cx, cy, 540, 200, 38, ink, 1.2, dash="16 12", opacity=0.45))
    # Schematic constellations (not astronomically exact).
    stars = {
        "POLARIS": (348, 120), "VEGA": (72, 300), "DENEB": (38, 380),
        "ALTAIR": (105, 250), "ARCTURUS": (210, 220), "SPICA": (245, 360),
        "ANTARES": (200, 520), "SIRIUS": (150, 640), "RIGEL": (95, 590),
        "BETELGEUSE": (82, 500), "CAPELLA": (300, 210), "ALDEBARAN": (110, 430),
        "FOMALHAUT": (280, 660), "CANOPUS": (170, 760),
    }
    b.append(poly([(polar(cx, cy, r, a)) for a, r in [
        stars["POLARIS"], stars["VEGA"], stars["DENEB"], stars["ALTAIR"], stars["VEGA"]
    ]], ink, 1.2, closed=False, opacity=0.5))
    b.append(poly([(polar(cx, cy, r, a)) for a, r in [
        stars["BETELGEUSE"], stars["ALDEBARAN"], stars["RIGEL"], stars["SIRIUS"], stars["BETELGEUSE"]
    ]], ink, 1.2, closed=True, opacity=0.4))
    b.append(poly([(polar(cx, cy, r, a)) for a, r in [
        stars["ARCTURUS"], stars["SPICA"], stars["ANTARES"], stars["FOMALHAUT"], stars["CANOPUS"]
    ]], ink, 1.2, closed=False, opacity=0.4))
    for name, (a, r) in stars.items():
        x, y = polar(cx, cy, r, a)
        b.append(circle(x, y, 10 if name in ("POLARIS", "VEGA", "SIRIUS") else 6, ink, 1.6, fill=ink))
        b.append(circle(x, y, 24, ink, 0.8, dash="3 6", opacity=0.6))
        tx, ty = x + 26, y - 12
        if a > 300:
            tx, ty = x - 26, y - 12
            b.append(text(tx, ty, name, 17, ink, anchor="end", spacing=1.2, opacity=0.85))
        else:
            b.append(text(tx, ty, name, 17, ink, spacing=1.2, opacity=0.85))
    # Compass/altitude cross and sighting vanes.
    b.append(crosshair(cx, cy, 90, red, 1.3))
    b.append(circle(cx, cy, 30, ink, 2.0))
    b.append(circle(cx, cy, 12, ink, 1.6, fill=ink))
    # Section hatching on the outer ring, upper right quadrant.
    for i in range(24):
        a1 = math.radians(-80 + i * 1.6)
        a2 = math.radians(-80 + i * 1.6 + 1.0)
        p1 = (cx + 826 * math.cos(a1), cy + 826 * math.sin(a1))
        p2 = (cx + 844 * math.cos(a2), cy + 844 * math.sin(a2))
        b.append(line(*p1, *p2, ink, 1.0, opacity=0.55))
    b.append(leader(cx + 610, cy - 380, cx + 850, cy - 600, "ECLIPTIC / 23.44 deg", ink, anchor="start"))
    b.append(leader(cx - 520, cy - 220, cx - 830, cy - 400, "RETE / STARS", ink, anchor="end"))
    b.append(leader(cx + 120, cy + 700, cx + 380, cy + 840, "HORIZON / 0 deg", ink, anchor="start"))
    b.append(text(cx, cy + 980, "SCHEMATIC / NOT FOR NAVIGATION", 22, red, anchor="middle", spacing=4, opacity=0.9))
    return sheet(palette, "03", "CELESTIAL CHART",
                 "PLATE III / POLAR PROJECTION / LAT 28.13 N",
                 "".join(b),
                 ["1. PROJECTION: STEREOGRAPHIC / POLAR",
                  "2. RING GRADUATED IN DEGREES",
                  "3. CONSTELLATIONS ARE SCHEMATIC",
                  "4. RED MARK = SIGHTING AXIS"])


def turbine(palette, dark=False):
    paper, ink, grid, red, accent = palette
    cx, cy = 1850, 1050
    b = []
    # Hub and shroud.
    b.append(circle(cx, cy, 150, ink, 2.6))
    b.append(circle(cx, cy, 108, ink, 1.4, opacity=0.7))
    b.append(circle(cx, cy, 46, ink, 2.0))
    b.append(circle(cx, cy, 16, ink, 1.8, fill=ink))
    for k in range(12):
        a = math.radians(k * 30)
        x1, y1 = cx + 70 * math.cos(a), cy + 70 * math.sin(a)
        x2, y2 = cx + 142 * math.cos(a), cy + 142 * math.sin(a)
        b.append(circle(x1, y1, 5, ink, 1.2, fill=ink))
    b.append(circle(cx, cy, 660, ink, 3.0))
    b.append(circle(cx, cy, 640, ink, 1.4, opacity=0.7))
    b.append(circle(cx, cy, 690, ink, 1.0, dash="20 14", opacity=0.5))
    # Blades: swept outlines.
    blades = 24
    for k in range(blades):
        a0 = math.radians(k * 360 / blades)
        a1 = a0 + math.radians(14)
        p1 = (cx + 190 * math.cos(a0), cy + 190 * math.sin(a0))
        p2 = (cx + 620 * math.cos(a1), cy + 620 * math.sin(a1))
        p3 = (cx + 620 * math.cos(a1 + math.radians(5)), cy + 620 * math.sin(a1 + math.radians(5)))
        p4 = (cx + 190 * math.cos(a0 + math.radians(7)), cy + 190 * math.sin(a0 + math.radians(7)))
        c1 = (cx + 430 * math.cos(a0 + math.radians(1)), cy + 430 * math.sin(a0 + math.radians(1)))
        c2 = (cx + 430 * math.cos(a1 + math.radians(3)), cy + 430 * math.sin(a1 + math.radians(3)))
        d = (f"M {p1[0]:.2f},{p1[1]:.2f} Q {c1[0]:.2f},{c1[1]:.2f} {p2[0]:.2f},{p2[1]:.2f} "
             f"L {p3[0]:.2f},{p3[1]:.2f} Q {c2[0]:.2f},{c2[1]:.2f} {p4[0]:.2f},{p4[1]:.2f} Z")
        b.append(path(d, ink, 1.8, opacity=0.9))
        b.append(line(p1[0], p1[1], p2[0], p2[1], red, 0.9, dash="14 12", opacity=0.35))
    # Section hatching, lower right quadrant of the annulus.
    for i in range(18):
        a = math.radians(8 + i * 4.2)
        p1 = (cx + 660 * math.cos(a), cy + 660 * math.sin(a))
        p2 = (cx + 700 * math.cos(a), cy + 700 * math.sin(a))
        b.append(line(*p1, *p2, ink, 1.0, opacity=0.5))
    # Bolts on shroud.
    for k in range(16):
        a = math.radians(k * 22.5 + 11)
        x, y = cx + 672 * math.cos(a), cy + 672 * math.sin(a)
        b.append(circle(x, y, 7, ink, 1.2, fill=ink))
    # Dimensions.
    b.append(dim_h(cx - 660, cx + 660, cy + 830, "D 1320.0", ink, paper))
    b.append(dim_v(cx - 820, cy - 150, cy + 150, "D 300.0", ink, paper))
    b.append(leader(cx + 430, cy - 430, cx + 760, cy - 620, "24 BLADES / 15 deg PITCH", ink, anchor="start"))
    b.append(leader(cx - 360, cy + 420, cx - 760, cy + 620, "SHROUD / 12 mm", ink, anchor="end"))
    b.append(leader(cx + 90, cy + 60, cx + 330, cy + 250, "HUB / 12 x M8", ink, anchor="start"))
    # Section cut.
    b.append(line(cx - 840, cy + 900, cx + 840, cy + 900, red, 1.2, dash="60 16 10 16", opacity=0.6))
    b.append(text(cx - 890, cy + 910, "A", 30, red, anchor="middle", weight="bold"))
    b.append(text(cx + 890, cy + 910, "A", 30, red, anchor="middle", weight="bold"))
    return sheet(palette, "04", "RADIAL TURBINE",
                 "PLATE IV / SECTION A-A / 24 BLADE",
                 "".join(b),
                 ["1. SECTION A-A / LOOKING UPSTREAM",
                  "2. BLADE PITCH 15 deg / 24 PLACES",
                  "3. SHROUD AND HUB CONCENTRIC +/- 0.1",
                  "4. BALANCE GRADE ISO 1940 G2.5"])


def render(name, svg, out_dir, temp_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    svg_path = temp_dir / f"{name}.svg"
    png_path = out_dir / f"{name}.png"
    svg_path.write_text(svg, encoding="utf-8")
    subprocess.run(
        ["rsvg-convert", "-w", str(W), "-h", str(H), "-o", str(png_path), str(svg_path)],
        check=True,
    )
    return png_path


def main():
    out = Path.home() / "Pictures" / "walls" / "blueprint"
    light = (PAPER, INK, GRID, RED, INK)
    dark = (CYAN_PAPER, CYAN_INK, CYAN_GRID, CYAN_RED, CYAN_ACCENT)
    files = {
        ("light", "01-blueprint-orrery"): orrery(light),
        ("light", "02-blueprint-escapement"): escapement(light),
        ("dark", "01-blueprint-celestial"): celestial(dark),
        ("dark", "02-blueprint-turbine"): turbine(dark),
    }
    with tempfile.TemporaryDirectory(prefix="blueprint-svg-") as temporary:
        for (mode, name), svg in files.items():
            print(render(name, svg, out / mode, Path(temporary)))


if __name__ == "__main__":
    main()
