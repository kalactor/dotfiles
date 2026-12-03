#!/usr/bin/env python3
"""Generate original signal-lab wallpapers for the Phosphor theme."""

from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 3840, 2160
S = 2
CW, CH = W * S, H * S

REG = "/usr/share/fonts/TTF/JetBrainsMonoNLNerdFont-Regular.ttf"
BOLD = "/usr/share/fonts/TTF/JetBrainsMonoNLNerdFont-Bold.ttf"

# Dark screen palette.
DBG_TOP = (4, 7, 8)
DBG_BOT = (6, 14, 14)
DGRID = (20, 60, 54)
DINK = (176, 212, 202)
DDIM = (96, 132, 124)
GREEN = (110, 242, 192)
CYAN = (90, 216, 240)
MAGENTA = (255, 92, 158)
AMBER = (255, 184, 107)

# Warm paper palette.
PAPER = (247, 243, 232)
PGRID = (178, 198, 190)
PINK = (22, 36, 31)
PTEAL = (11, 107, 99)
PMAG = (176, 42, 94)
PAMBER = (168, 79, 0)
PDIM = (92, 112, 104)


def px(value: float) -> int:
    return int(round(value * S))


def rgba(color, alpha=255):
    return (color[0], color[1], color[2], alpha)


def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def gradient(top, bottom):
    small = Image.new("RGB", (1, CH))
    draw = ImageDraw.Draw(small)
    for y in range(CH):
        draw.point((0, y), fill=lerp(top, bottom, y / max(1, CH - 1)))
    return small.resize((CW, CH))


def vignette(img, strength=46):
    small = Image.new("L", (96, 54))
    d = ImageDraw.Draw(small)
    for y in range(54):
        for x in range(96):
            dx = (x - 47.5) / 47.5
            dy = (y - 26.5) / 26.5
            r = min(1.0, math.hypot(dx, dy) / 1.35)
            d.point((x, y), fill=int(strength * (r ** 2.1)))
    black = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    black.putalpha(small.resize((CW, CH), Image.BICUBIC))
    return Image.alpha_composite(img, black)


def grain(img, strength=9):
    noise = Image.effect_noise((CW, CH), 16).convert("L")
    alpha = noise.point(lambda v: int(abs(v - 128) * strength / 64))
    layer = Image.new("RGBA", (CW, CH), (255, 255, 255, 0))
    layer.putalpha(alpha)
    return Image.alpha_composite(img, layer)


def screen_canvas():
    img = gradient(DBG_TOP, DBG_BOT).convert("RGBA")
    img = vignette(img, 70)
    return img


def paper_canvas():
    img = Image.new("RGBA", (CW, CH), rgba(PAPER))
    img = vignette(img, 26)
    return img


def font(size, bold=False):
    return ImageFont.truetype(BOLD if bold else REG, px(size))


def text(draw, x, y, value, size, color, anchor="lt", bold=False,
         spacing=0.0):
    face = font(size, bold)
    if spacing <= 0 or not value:
        draw.text((px(x), px(y)), value, font=face, fill=color, anchor=anchor)
        return
    widths = [draw.textlength(ch, font=face) for ch in value]
    total = sum(widths) + spacing * (len(value) - 1) * S
    if anchor[0] == "m":
        x -= total / (2 * S)
    elif anchor[0] == "r":
        x -= total / S
    for ch, width in zip(value, widths):
        draw.text((px(x), px(y)), ch, font=face, fill=color, anchor="l" + anchor[1])
        x += (width + spacing * S) / S


def line(draw, x1, y1, x2, y2, color, width=1.0):
    draw.line([(px(x1), px(y1)), (px(x2), px(y2))], fill=color, width=max(1, px(width)))


def rect(draw, x1, y1, x2, y2, color, width=1.0):
    draw.rectangle([(px(x1), px(y1)), (px(x2), px(y2))], outline=color,
                   width=max(1, px(width)))


def circle(draw, x, y, r, color, width=1.0, fill=None):
    draw.ellipse([(px(x - r), px(y - r)), (px(x + r), px(y + r))],
                 outline=color, width=max(1, px(width)), fill=fill)


def glow(img, layer, radius=10, strength=0.9):
    blurred = layer.filter(ImageFilter.GaussianBlur(px(radius)))
    if strength != 1.0:
        alpha = blurred.getchannel("A").point(lambda v: int(v * strength))
        blurred.putalpha(alpha)
    return Image.alpha_composite(Image.alpha_composite(img, blurred), layer)


def dashed_line(draw, x1, y1, x2, y2, color, width=1.0, dash=16, gap=12):
    length = math.hypot(x2 - x1, y2 - y1)
    if length == 0:
        return
    ux, uy = (x2 - x1) / length, (y2 - y1) / length
    pos = 0.0
    while pos < length:
        end = min(pos + dash, length)
        line(draw, x1 + ux * pos, y1 + uy * pos, x1 + ux * end, y1 + uy * end,
             color, width)
        pos += dash + gap


def arrow(draw, x1, y1, x2, y2, color, width=1.0, size=12):
    line(draw, x1, y1, x2, y2, color, width)
    a = math.atan2(y2 - y1, x2 - x1)
    for sign in (1, -1):
        bx = x2 - size * math.cos(a + sign * 0.42)
        by = y2 - size * math.sin(a + sign * 0.42)
        line(draw, x2, y2, bx, by, color, width)


def scope_grid(img, color_minor, color_major):
    draw = ImageDraw.Draw(img)
    step = 40
    while step < W:
        line(draw, step, 0, step, H, color_minor, 1)
        step += 40
    step = 40
    while step < H:
        line(draw, 0, step, W, step, color_minor, 1)
        step += 40
    for x in range(0, W + 1, 200):
        line(draw, x, 0, x, H, color_major, 1)
    for y in range(0, H + 1, 200):
        line(draw, 0, y, W, y, color_major, 1)


def waterfall():
    img = screen_canvas()
    draw = ImageDraw.Draw(img)
    glow_layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_layer)

    # Frame and header.
    rect(draw, 90, 90, W - 90, H - 90, rgba(DGRID, 120), 1.2)
    rect(draw, 106, 106, W - 106, H - 106, rgba(DGRID, 60), 0.8)
    text(draw, 180, 140, "SPECTRAL WATERFALL", 50, rgba(GREEN, 235), bold=True, spacing=5)
    text(draw, 180, 212, "0 - 20 000 Hz  /  FFT 4096  /  60 s WINDOW", 22, rgba(DDIM))
    line(draw, 180, 260, 1320, 260, rgba(DGRID, 160), 1)
    text(draw, W - 180, 150, "PHOSPHOR / SIGNAL LAB", 22, rgba(DDIM), anchor="rt", spacing=3)
    text(draw, W - 180, 190, "RUN 0312  /  03 DEC 2026", 19, rgba(DDIM, 190), anchor="rt", spacing=2)

    x0, x1, y0, y1 = 320, 3520, 780, 1960
    # Plot grid.
    for x in range(x0, x1 + 1, 120):
        line(draw, x, y0, x, y1, rgba(DGRID, 42), 0.8)
    for y in range(y0, y1 + 1, 80):
        line(draw, x0, y, x1, y, rgba(DGRID, 42), 0.8)
    rect(draw, x0, y0, x1, y1, rgba(DGRID, 150), 1.1)

    # Frequency axis.
    labels = ("20k", "10k", "5k", "2k", "1k", "500", "200", "100")
    for i, label in enumerate(labels):
        y = y0 + (y1 - y0) * i / (len(labels) - 1)
        line(draw, x0 - 14, y, x0, y, rgba(DINK, 140), 1)
        text(draw, x0 - 26, y - 11, label, 17, rgba(DDIM, 220), anchor="rt")
    # Time axis.
    for i, label in enumerate(("00:00", "00:15", "00:30", "00:45", "01:00")):
        x = x0 + (x1 - x0) * i / 4
        line(draw, x, y1, x, y1 + 14, rgba(DINK, 140), 1)
        text(draw, x, y1 + 30, label, 17, rgba(DDIM, 220), anchor="mt")

    random.seed(31)
    count = 70
    step = (y1 - y0) / count
    for i in range(count):
        t = i / (count - 1)
        base = y0 + i * step
        if t < 0.55:
            color = lerp(GREEN, CYAN, t / 0.55)
        else:
            color = lerp(CYAN, MAGENTA, (t - 0.55) / 0.45)
        phase = random.random() * math.tau
        amp = 18 + 34 * math.exp(-((t - 0.58) ** 2) / 0.08)
        alpha = 58 + int(70 * math.exp(-((t - 0.58) ** 2) / 0.12))
        pts = []
        for x in range(x0, x1 + 1, 8):
            u = (x - x0) / (x1 - x0)
            env = 0.45 + 0.55 * math.exp(-((u - 0.56) ** 2) / 0.07)
            wave = (
                math.sin(x * 0.0075 + phase) * 0.62
                + math.sin(x * 0.0171 + phase * 1.7) * 0.24
                + math.sin(x * 0.0413 + phase * 0.4) * 0.09
            )
            pts.append((x, base + wave * amp * env))
        gd.line([(px(x), px(y)) for x, y in pts], fill=rgba(color, min(220, alpha + 80)),
                width=px(4), joint="curve")
        draw.line([(px(x), px(y)) for x, y in pts], fill=rgba(color, alpha),
                  width=max(1, px(1.6)), joint="curve")

    # Bright selected ridges.
    for i, color in ((14, GREEN), (36, CYAN), (57, MAGENTA)):
        t = i / (count - 1)
        base = y0 + i * step
        amp = 46
        pts = [(x, base + amp * math.sin(x * 0.011 + i)) for x in range(x0, x1 + 1, 6)]
        gd.line([(px(x), px(y)) for x, y in pts], fill=rgba(color, 180), width=px(5))
        draw.line([(px(x), px(y)) for x, y in pts], fill=rgba(color, 235), width=px(2.2))

    # Transients.
    for x, height in ((780, 0.9), (1420, 0.5), (2100, 0.75), (2660, 0.55), (3180, 0.8)):
        top = y1 - (y1 - y0) * height
        line(draw, x, y1, x, top, rgba(CYAN, 32), 1.2)
        line(draw, x, y1, x, top + 90, rgba(CYAN, 60), 0.9)

    # Cursor and annotations.
    dashed_line(draw, 2460, y0, 2460, y1, rgba(AMBER, 120), 1, 18, 14)
    text(draw, 2478, y0 + 16, "CURSOR 00:42.300", 17, rgba(AMBER, 210))
    arrow(draw, 1420, 1000, 1180, 900, rgba(DINK, 150), 1, 10)
    text(draw, 1160, 882, "PEAK 1.24 kHz / -6 dB", 18, rgba(DINK, 210), anchor="rt")
    text(draw, x0, y1 + 74, "NOISE FLOOR  -92 dB", 17, rgba(DDIM, 190))
    text(draw, x1, y1 + 74, "PHOSPHOR LAB / SHEET 01", 17, rgba(DDIM, 190), anchor="rt")

    # Subtle scanlines.
    for y in range(0, H, 4):
        line(draw, 0, y, W, y, (0, 0, 0, 14), 1)

    img = glow(img, glow_layer, 7, 0.85)
    return img


def oscilloscope():
    img = screen_canvas()
    draw = ImageDraw.Draw(img)
    scope_grid(img, rgba(DGRID, 12), rgba(DGRID, 30))
    draw = ImageDraw.Draw(img)

    rect(draw, 80, 80, W - 80, H - 80, rgba(DGRID, 130), 1.1)
    for x in (80, W - 80):
        for y in (80, H - 80):
            line(draw, x - 20, y, x + 20, y, rgba(DINK, 150), 1)
            line(draw, x, y - 20, x, y + 20, rgba(DINK, 150), 1)

    text(draw, 150, 140, "OSCILLOSCOPE / DSO-X 3024T", 32, rgba(DINK, 235), bold=True, spacing=3)
    text(draw, 150, 194, "CH1 2.00 V/div   CH2 500 mV/div   M 1.00 ms/div", 20, rgba(DDIM))
    text(draw, W - 150, 142, "TRIG'D", 26, rgba(GREEN, 230), anchor="rt", bold=True, spacing=3)
    text(draw, W - 150, 188, "f 1.0000 kHz   Vpp 4.08 V", 19, rgba(DDIM), anchor="rt")
    text(draw, W - 150, 220, "JITTER 0.42 %   DUTY 49.8 %", 19, rgba(DDIM), anchor="rt")

    glow_layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_layer)

    def trace(fn, color, width=2.1, alpha=240):
        pts = [(x, fn(x)) for x in range(240, 3601, 4)]
        gd.line([(px(x), px(y)) for x, y in pts], fill=rgba(color, 150), width=px(5), joint="curve")
        draw.line([(px(x), px(y)) for x, y in pts], fill=rgba(color, alpha),
                  width=max(1, px(width)), joint="curve")

    trace(lambda x: 900 - 155 * (0.72 * math.sin(x * 0.0135 + 0.5)
                                 + 0.22 * math.sin(x * 0.0405 + 1.1)
                                 + 0.06 * math.sin(x * 0.12)), GREEN)
    trace(lambda x: 1230 - 82 * (0.66 * math.sin(x * 0.0236 + 2.1)
                                 + 0.26 * math.sin(x * 0.0710)
                                 + 0.08 * math.sin(x * 0.19)), CYAN, 1.8, 210)

    # Lissajous.
    pts = []
    for i in range(0, 720):
        t = i / 720 * math.tau * 4
        x = 2880 + 300 * math.sin(3 * t + 0.4)
        y = 1600 + 210 * math.sin(2 * t + 0.9)
        pts.append((x, y))
    gd.line([(px(x), px(y)) for x, y in pts], fill=rgba(MAGENTA, 150), width=px(4))
    draw.line([(px(x), px(y)) for x, y in pts], fill=rgba(MAGENTA, 220), width=px(1.8))
    text(draw, 2880, 1920, "X-Y  CH1 / CH2", 18, rgba(DDIM), anchor="mt")

    # Trigger markers.
    for x in (1080, 1800, 2520):
        line(draw, x, 250, x, 420, rgba(AMBER, 80), 1)
        draw.polygon([(px(x - 9), px(250)), (px(x + 9), px(250)), (px(x), px(272))],
                     fill=rgba(AMBER, 190))
    text(draw, 1800, 214, "TRIG", 15, rgba(AMBER, 170), anchor="mt")

    # Cursors and delta measurement.
    for x, label in ((1500, "T1"), (2160, "T2")):
        dashed_line(draw, x, 520, x, 1560, rgba(AMBER, 110), 1, 16, 12)
        text(draw, x + 12, 520, label, 18, rgba(AMBER, 210))
    arrow(draw, 1520, 1460, 2140, 1460, rgba(AMBER, 160), 1, 9)
    arrow(draw, 2140, 1460, 1520, 1460, rgba(AMBER, 160), 1, 9)
    text(draw, 1830, 1428, "delta T 660 us", 17, rgba(AMBER, 210), anchor="mt")

    # Readout at bottom.
    text(draw, 150, H - 170, "RUN   AUTO   2.5 GS/s   10 Mpts", 19, rgba(DDIM), spacing=1)
    text(draw, W - 150, H - 170, "03 DEC 2026   07:42:18", 19, rgba(DDIM), anchor="rt")
    text(draw, 150, H - 132, "CH1 20 MHz BW   AC  1MΩ", 17, rgba(DDIM, 190))
    text(draw, W - 150, H - 132, "PHOSPHOR / SHEET 02", 17, rgba(DDIM, 190), anchor="rt")

    # Scanlines and corner glow.
    for y in range(0, H, 4):
        line(draw, 0, y, W, y, (0, 0, 0, 16), 1)
    img = glow(img, glow_layer, 8, 0.8)
    return img


def chart_recorder():
    img = paper_canvas()
    draw = ImageDraw.Draw(img)
    rect(draw, 100, 100, W - 100, H - 100, rgba(PINK, 70), 1.3)
    rect(draw, 116, 116, W - 116, H - 116, rgba(PINK, 45), 0.8)

    text(draw, 190, 155, "CHART RECORDER / 24 H", 42, rgba(PINK, 240), bold=True, spacing=4)
    text(draw, 190, 215, "PHOSPHOR LAB  /  RUN 0312  /  SPEED 20 mm/h", 20, rgba(PDIM))
    line(draw, 190, 262, 1230, 262, rgba(PINK, 75), 1)
    circle(draw, W - 260, 180, 9, rgba(PMAG, 220), 1, fill=rgba(PMAG, 220))
    text(draw, W - 238, 166, "REC", 24, rgba(PMAG, 230), bold=True, spacing=3)
    text(draw, W - 190, 170, "03 DEC 2026", 18, rgba(PDIM), anchor="rt")

    x0, x1, y0, y1 = 300, 3540, 760, 1840
    for x in range(x0, x1 + 1, 40):
        line(draw, x, y0, x, y1, rgba(PGRID, 45), 0.7)
    for y in range(y0, y1 + 1, 40):
        line(draw, x0, y, x1, y, rgba(PGRID, 45), 0.7)
    for x in range(x0, x1 + 1, 200):
        line(draw, x, y0, x, y1, rgba(PGRID, 95), 0.9)
    for y in range(y0, y1 + 1, 200):
        line(draw, x0, y, x1, y, rgba(PGRID, 95), 0.9)
    rect(draw, x0, y0, x1, y1, rgba(PINK, 100), 1.1)

    for i, label in enumerate(("00:00", "04:00", "08:00", "12:00", "16:00", "20:00", "24:00")):
        x = x0 + (x1 - x0) * i / 6
        line(draw, x, y1, x, y1 + 14, rgba(PINK, 90), 1)
        text(draw, x, y1 + 28, label, 17, rgba(PDIM), anchor="mt")

    # Three pen traces.
    random.seed(7)
    pens = (
        ("TEMP / C", "TEMP", PTEAL, 1010, 78, ((0.62, 58, 0.012),)),
        ("PRESS / hPa", "PRESS", PMAG, 1300, 52, ((0.78, -44, 0.02),)),
        ("FLOW / L/min", "FLOW", PAMBER, 1585, 92, ((0.34, 64, 0.015), (0.89, 46, 0.01))),
    )
    for label, name, color, baseline, amp, bumps in pens:
        value = 0.0
        pts = []
        for x in range(x0, x1 + 1, 10):
            value += random.uniform(-1, 1) * 0.14
            value *= 0.93
            u = (x - x0) / (x1 - x0)
            bump = sum(height * math.exp(-((u - center) ** 2) / (2 * width ** 2))
                       for center, height, width in bumps)
            y = (baseline + amp * value + amp * 0.42 * math.sin(u * math.tau * 2.2 + baseline)
                 - bump)
            pts.append((x, y))
        draw.line([(px(x), px(y)) for x, y in pts], fill=rgba(color, 215),
                  width=max(1, px(1.8)), joint="curve")
        line(draw, x0 - 22, baseline, x0 - 8, baseline, rgba(color, 220), 2)
        text(draw, x0 - 30, baseline - 12, label, 15, rgba(color, 235), anchor="rt", spacing=1)
        text(draw, x1 + 22, baseline - 12, name, 18, rgba(color, 235), spacing=2)

    # Event marker and annotation.
    dashed_line(draw, 2380, y0, 2380, y1, rgba(PMAG, 120), 1, 18, 12)
    text(draw, 2400, y0 + 18, "EVENT 14:32  /  +12 C", 18, rgba(PMAG, 220))
    arrow(draw, 2384, 1180, 2500, 1120, rgba(PINK, 90), 1, 9)
    text(draw, 2520, 1104, "SETPOINT", 16, rgba(PDIM))

    # Summary box.
    bx, by = 2720, 1900
    rect(draw, bx, by, W - 190, by + 150, rgba(PINK, 80), 1)
    text(draw, bx + 22, by + 18, "SUMMARY / LAST 24 H", 17, rgba(PDIM), spacing=2)
    text(draw, bx + 22, by + 58, "TEMP 24.1 C   PRESS 1013 hPa", 18, rgba(PINK, 220))
    text(draw, bx + 22, by + 92, "FLOW 12.8 L/min   ALARMS 0", 18, rgba(PINK, 220))
    text(draw, 190, H - 170, "PHOSPHOR / SHEET 03", 16, rgba(PDIM, 190))
    text(draw, W - 190, H - 170, "PAPER 90 g/m2  /  INK 4 PENS", 16, rgba(PDIM, 190), anchor="rt")

    return grain(img, 7)


def spectrum():
    img = paper_canvas()
    draw = ImageDraw.Draw(img)
    rect(draw, 100, 100, W - 100, H - 100, rgba(PINK, 70), 1.3)
    rect(draw, 116, 116, W - 116, H - 116, rgba(PINK, 45), 0.8)

    text(draw, 190, 155, "SPECTRUM ANALYSIS / 1/3 OCTAVE", 38, rgba(PINK, 240), bold=True, spacing=4)
    text(draw, 190, 212, "FFT 8192  /  HANN WINDOW  /  FS 48 kHz", 20, rgba(PDIM))
    line(draw, 190, 258, 1400, 258, rgba(PINK, 75), 1)
    text(draw, W - 190, 160, "PLOT 04  /  03 DEC 2026", 18, rgba(PDIM), anchor="rt", spacing=2)

    x0, x1, y0, y1 = 300, 3500, 760, 1760
    for i in range(0, 10):
        x = x0 + (x1 - x0) * i / 9
        line(draw, x, y0, x, y1, rgba(PGRID, 70), 0.8)
    for i in range(0, 13):
        y = y0 + (y1 - y0) * i / 12
        line(draw, x0, y, x1, y, rgba(PGRID, 70), 0.8)
    rect(draw, x0, y0, x1, y1, rgba(PINK, 100), 1.1)

    # Diagonally hatched plot paper.
    for offset in range(-int(y1 - y0), int(x1 - x0), 26):
        line(draw, x0 + offset, y1, x0 + offset + (y1 - y0), y0, rgba(PGRID, 26), 0.6)

    freqs = (20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000)
    for f in freqs:
        x = x0 + (x1 - x0) * math.log10(f / 20) / math.log10(1000)
        line(draw, x, y1, x, y1 + 14, rgba(PINK, 90), 1)
        label = f"{f // 1000}k" if f >= 1000 else str(f)
        text(draw, x, y1 + 28, label, 16, rgba(PDIM), anchor="mt")

    for i, db in enumerate((0, -12, -24, -36, -48, -60, -72)):
        y = y0 + (y1 - y0) * i / 6
        line(draw, x0 - 14, y, x0, y, rgba(PINK, 90), 1)
        text(draw, x0 - 26, y - 10, str(db), 16, rgba(PDIM), anchor="rt")
    text(draw, x0 - 26, y0 - 34, "dB", 16, rgba(PDIM), anchor="rt")

    # Bar spectrum.
    random.seed(12)
    bars = 84
    bar_w = (x1 - x0) / bars * 0.62
    peak_pts = []
    for i in range(bars):
        u = i / (bars - 1)
        f = 20 * (1000 ** u)
        level = -66 + 7 * math.sin(u * 12 + 1.2)
        for center, height, width in ((60, 34, 0.05), (240, 30, 0.06), (1200, 48, 0.07),
                                      (4200, 38, 0.05), (9000, 26, 0.04)):
            level += height * math.exp(-((f - center) ** 2) / (2 * (center * width) ** 2))
        level += random.uniform(-3, 3)
        level = max(-71.5, min(-3, level))
        x = x0 + (x1 - x0) * u
        top = y1 - (y1 - y0) * (level + 72) / 72
        bar_w = (x1 - x0) / bars * 0.62
        draw.rectangle([(px(x - bar_w / 2), px(top)), (px(x + bar_w / 2), px(y1))],
                       fill=rgba(PTEAL, 48), outline=rgba(PTEAL, 150), width=max(1, px(0.7)))
        line(draw, x - bar_w / 2, top, x + bar_w / 2, top, rgba(PTEAL, 235), 1.4)
        peak_pts.append((x, top))

    draw.line([(px(x), px(y - 6)) for x, y in peak_pts], fill=rgba(PMAG, 210),
              width=max(1, px(1.6)), joint="curve")
    text(draw, x1 + 22, peak_pts[-1][1], "PEAK HOLD", 15, rgba(PMAG, 220), anchor="lt")

    # Peak annotation.
    px_peak, py_peak = peak_pts[49]
    dashed_line(draw, px_peak, py_peak, px_peak, y0 + 40, rgba(PMAG, 90), 1, 12, 10)
    circle(draw, px_peak, py_peak, 6, rgba(PMAG, 230), 1, fill=rgba(PMAG, 230))
    text(draw, px_peak + 18, py_peak - 42, "1.24 kHz / -6 dB", 18, rgba(PMAG, 230))
    text(draw, x0, y1 + 74, "NOISE FLOOR -84 dB   /   THD 0.08 %", 17, rgba(PDIM))
    text(draw, x1, y1 + 74, "PHOSPHOR / SHEET 04", 16, rgba(PDIM, 190), anchor="rt")

    # Inset waveform.
    ix0, iy0, ix1, iy1 = 2780, 300, 3500, 560
    rect(draw, ix0, iy0, ix1, iy1, rgba(PINK, 70), 1)
    for i in range(1, 4):
        x = ix0 + (ix1 - ix0) * i / 4
        line(draw, x, iy0, x, iy1, rgba(PGRID, 80), 0.7)
    for i in range(1, 3):
        y = iy0 + (iy1 - iy0) * i / 3
        line(draw, ix0, y, ix1, y, rgba(PGRID, 80), 0.7)
    pts = []
    for i in range(0, 240):
        u = i / 239
        x = ix0 + 16 + (ix1 - ix0 - 32) * u
        y = (iy0 + iy1) / 2 - 34 * math.sin(u * math.tau * 3 + 0.6)
        pts.append((x, y))
    draw.line([(px(x), px(y)) for x, y in pts], fill=rgba(PTEAL, 220), width=max(1, px(1.4)))
    text(draw, ix0 + 14, iy0 + 12, "CH1 / 1 ms", 14, rgba(PDIM), spacing=1)
    text(draw, ix0, iy1 + 34, "PEAKS", 15, rgba(PDIM), spacing=2)
    text(draw, ix0, iy1 + 58, "60 Hz   -34 dB", 15, rgba(PTEAL, 220))
    text(draw, ix0, iy1 + 82, "1.24 kHz  -6 dB", 15, rgba(PMAG, 220))
    text(draw, ix0, iy1 + 106, "4.20 kHz -12 dB", 15, rgba(PTEAL, 220))

    return grain(img, 7)


def main():
    out = Path.home() / "Pictures" / "walls" / "phosphor"
    (out / "light").mkdir(parents=True, exist_ok=True)
    (out / "dark").mkdir(parents=True, exist_ok=True)
    sheets = {
        (out / "dark" / "01-phosphor-waterfall.png"): waterfall,
        (out / "dark" / "02-phosphor-oscilloscope.png"): oscilloscope,
        (out / "light" / "01-phosphor-chart.png"): chart_recorder,
        (out / "light" / "02-phosphor-spectrum.png"): spectrum,
    }
    for path, builder in sheets.items():
        img = builder().convert("RGB")
        img = img.resize((W, H), Image.LANCZOS)
        img.save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main()
