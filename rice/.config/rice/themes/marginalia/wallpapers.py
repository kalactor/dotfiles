#!/usr/bin/env python3
"""Generate original bookish wallpapers for the Marginalia theme."""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

W, H = 3840, 2160
S = 2
CW, CH = W * S, H * S

SERIF = "/usr/share/fonts/liberation/LiberationSerif-Regular.ttf"
SERIF_B = "/usr/share/fonts/liberation/LiberationSerif-Bold.ttf"
SERIF_I = "/usr/share/fonts/liberation/LiberationSerif-Italic.ttf"
SERIF_BI = "/usr/share/fonts/liberation/LiberationSerif-BoldItalic.ttf"
MONO = "/usr/share/fonts/TTF/JetBrainsMonoNLNerdFont-Regular.ttf"

PAPER = (246, 240, 226)
PAPER_DEEP = (233, 226, 209)
PAPER_LIGHT = (252, 248, 238)
INK = (42, 33, 24)
IRON = (58, 46, 34)
OXBLOOD = (122, 31, 43)
GREEN = (31, 92, 77)
DEEP_GREEN = (24, 70, 58)
GOLD = (176, 138, 62)
GOLD_LIGHT = (214, 182, 112)
MUTED = (100, 88, 70)


def px(value: float) -> int:
    return int(round(value * S))


def rgba(color, alpha=255):
    return (color[0], color[1], color[2], alpha)


def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def smoothstep(edge0, edge1, value):
    if edge1 == edge0:
        return 0.0
    t = max(0.0, min(1.0, (value - edge0) / (edge1 - edge0)))
    return t * t * (3 - 2 * t)


def font(size, style="regular"):
    path = {
        "regular": SERIF,
        "bold": SERIF_B,
        "italic": SERIF_I,
        "bolditalic": SERIF_BI,
        "mono": MONO,
    }[style]
    return ImageFont.truetype(path, px(size))


def text(draw, x, y, value, size, color, anchor="lt", style="regular",
         spacing=0.0, stroke=0, stroke_color=None):
    face = font(size, style)
    extra = {}
    if stroke:
        extra = {"stroke_width": stroke, "stroke_fill": stroke_color}
    if spacing <= 0 or not value:
        draw.text((px(x), px(y)), value, font=face, fill=color, anchor=anchor,
                  **extra)
        return
    widths = [draw.textlength(ch, font=face) for ch in value]
    total = sum(widths) + spacing * (len(value) - 1) * S
    if anchor[0] == "m":
        x -= total / (2 * S)
    elif anchor[0] == "r":
        x -= total / S
    for ch, width in zip(value, widths):
        draw.text((px(x), px(y)), ch, font=face, fill=color,
                  anchor="l" + anchor[1], **extra)
        x += (width + spacing * S) / S


def text_width(draw, value, size, style="regular", spacing=0.0):
    face = font(size, style)
    if spacing <= 0:
        return draw.textlength(value, font=face) / S
    total = sum(draw.textlength(ch, font=face) for ch in value)
    return (total + spacing * (len(value) - 1) * S) / S


def line(draw, x1, y1, x2, y2, color, width=1.0):
    draw.line([(px(x1), px(y1)), (px(x2), px(y2))], fill=color,
              width=max(1, px(width)))


def rect(draw, x1, y1, x2, y2, color, width=1.0):
    draw.rectangle([(px(x1), px(y1)), (px(x2), px(y2))], outline=color,
                   width=max(1, px(width)))


def fill_rect(draw, x1, y1, x2, y2, color):
    draw.rectangle([(px(x1), px(y1)), (px(x2), px(y2))], fill=color)


def circle(draw, x, y, r, color, width=1.0, fill=None):
    draw.ellipse([(px(x - r), px(y - r)), (px(x + r), px(y + r))],
                 outline=color, width=max(1, px(width)), fill=fill)


def gradient(top, bottom):
    small = Image.new("RGB", (1, CH))
    d = ImageDraw.Draw(small)
    for y in range(CH):
        d.point((0, y), fill=lerp(top, bottom, y / max(1, CH - 1)))
    return small.resize((CW, CH))


def vignette(img, strength=40):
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


def grain(img, strength=7):
    noise = Image.effect_noise((CW, CH), 16).convert("L")
    alpha = noise.point(lambda v: int(abs(v - 128) * strength / 64))
    layer = Image.new("RGBA", (CW, CH), (255, 255, 255, 0))
    layer.putalpha(alpha)
    return Image.alpha_composite(img, layer)


def radial_glow(img, cx, cy, radius, color, strength):
    side = 384
    mask = Image.new("L", (side, side))
    draw = ImageDraw.Draw(mask)
    half = (side - 1) / 2
    for y in range(side):
        for x in range(side):
            r = math.hypot((x - half) / half, (y - half) / half)
            v = max(0.0, 1.0 - r)
            v = v * v * (3 - 2 * v)
            draw.point((x, y), fill=int(255 * v))
    size = max(8, int(radius * 2 * S))
    mask = mask.resize((size, size), Image.BICUBIC)
    canvas = Image.new("L", (CW, CH), 0)
    canvas.paste(mask, (px(cx) - size // 2, px(cy) - size // 2))
    layer = Image.new("RGBA", (CW, CH), rgba(color, 0))
    layer.putalpha(canvas.point(lambda v: int(v * strength)))
    return Image.alpha_composite(img, layer)


def paper_base():
    img = gradient(PAPER_LIGHT, PAPER).convert("RGBA")
    img = vignette(img, 22)
    draw = ImageDraw.Draw(img)
    rnd = random.Random(17)
    for _ in range(2600):
        x = rnd.uniform(0, W)
        y = rnd.uniform(0, H)
        length = rnd.uniform(2, 14)
        angle = rnd.uniform(0, math.pi)
        shade = rnd.choice((190, 205, 214, 218))
        line(draw, x, y, x + math.cos(angle) * length,
             y + math.sin(angle) * length, rgba((shade, shade - 8, shade - 20),
                                                rnd.randint(8, 18)), 0.6)
    return img


def foxing(img, count=46, seed=9):
    layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    rnd = random.Random(seed)
    for _ in range(count):
        x = rnd.uniform(0, W)
        y = rnd.uniform(0, H)
        r = rnd.uniform(2, 16)
        draw.ellipse([(px(x - r), px(y - r)), (px(x + r), px(y + r))],
                     fill=rgba((150, 112, 70), rnd.randint(5, 16)))
    layer = layer.filter(ImageFilter.GaussianBlur(px(3)))
    return Image.alpha_composite(img, layer)


def combed_field(fw=2400, fh=1350, seed=7):
    palette = [
        (246, 240, 226), (246, 240, 226), (223, 228, 214),
        (190, 208, 198), (58, 116, 101), (246, 240, 226),
        (198, 168, 154), (122, 31, 43), (246, 240, 226),
        (176, 138, 62), (176, 198, 186), (246, 240, 226),
    ]
    count = len(palette)
    vein = (96, 74, 58)
    img = Image.new("RGB", (fw, fh))
    pixels = img.load()
    for y in range(fh):
        v = y / max(1, fh - 1)
        Y = v * 8.0
        for x in range(fw):
            u = x / max(1, fw - 1)
            X = u * 8.0
            w1 = (math.sin(Y * 1.15 + 1.7 * math.sin(X * 0.85))
                  + 0.55 * math.sin(Y * 2.4 + 0.7))
            w2 = (math.sin(X * 1.25 + 1.5 * math.sin(Y * 0.8))
                  + 0.55 * math.sin(X * 2.2 + 1.1))
            s = (X * 5.2 + 2.0 * w1
                 + 1.0 * math.sin(Y * 2.3 + 1.3 * w2)
                 + 0.35 * math.sin((X + Y) * 4.0))
            t = 0.5 + 0.5 * math.sin(s)
            band = t * count
            index = int(band) % count
            frac = band - int(band)
            blend = smoothstep(0.90, 1.0, frac)
            color = lerp(palette[index], palette[(index + 1) % count], blend)
            if frac > 0.972:
                color = lerp(color, vein, 0.42 * (frac - 0.972) / 0.028)
            pixels[x, y] = color
    return img


def gold_threads(img, count=60, seed=3):
    layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    rnd = random.Random(seed)
    for i in range(count):
        horizontal = i < count * 0.75
        x0 = rnd.uniform(0, W)
        y0 = rnd.uniform(0, H)
        amp1 = rnd.uniform(16, 150)
        freq1 = rnd.uniform(0.0015, 0.0065)
        phase1 = rnd.uniform(0, math.tau)
        amp2 = rnd.uniform(3, 26)
        freq2 = rnd.uniform(0.012, 0.03)
        phase2 = rnd.uniform(0, math.tau)
        points = []
        steps = 260
        for j in range(steps + 1):
            if horizontal:
                x = x0 + (W - x0) * j / steps
                y = y0 + amp1 * math.sin(x * freq1 + phase1) \
                    + amp2 * math.sin(x * freq2 + phase2)
            else:
                y = y0 + (H - y0) * j / steps
                x = x0 + amp1 * math.sin(y * freq1 + phase1) \
                    + amp2 * math.sin(y * freq2 + phase2)
            if -20 <= x <= W + 20 and -20 <= y <= H + 20:
                points.append((px(x), px(y)))
        if len(points) > 1:
            draw.line(points, fill=rgba(GOLD, rnd.randint(16, 52)),
                      width=max(1, px(rnd.uniform(0.7, 1.5))))
    return Image.alpha_composite(img, layer)


def caption(draw, left, right):
    line(draw, 120, H - 128, 120, H - 104, rgba(IRON, 150), 1)
    text(draw, 140, H - 126, left, 22, rgba(IRON, 215), spacing=4,
         stroke=px(2), stroke_color=rgba(PAPER_LIGHT, 190))
    text(draw, W - 140, H - 126, right, 20, rgba(MUTED, 205), anchor="rt",
         spacing=4, stroke=px(2), stroke_color=rgba(PAPER_LIGHT, 180))

def endpaper():
    img = combed_field().resize((CW, CH), Image.LANCZOS).convert("RGBA")
    paper = paper_base().convert("RGBA")
    paper.putalpha(54)
    img = Image.alpha_composite(img, paper)
    img = gold_threads(img, 56, 3)
    veil = Image.new("RGBA", (CW, CH), rgba(PAPER_LIGHT, 32))
    img = Image.alpha_composite(img, veil)
    img = img.filter(ImageFilter.GaussianBlur(px(0.35)))
    img = vignette(img, 26)
    draw = ImageDraw.Draw(img)
    rect(draw, 96, 96, W - 96, H - 96, rgba(IRON, 115), 1)
    rect(draw, 112, 112, W - 112, H - 112, rgba(IRON, 65), 0.8)
    caption(draw, "MARGINALIA  /  ENDPAPER", "STONE MARBLE  /  PLATE I")
    return img




def corner_flourish(draw, x, y, sx, sy, color):
    for radius in (54, 74, 94):
        if sx < 0 and sy < 0:
            box = (x, y, x + 2 * radius, y + 2 * radius)
            start, end = 0, 90
        elif sx > 0 and sy < 0:
            box = (x - 2 * radius, y, x, y + 2 * radius)
            start, end = 90, 180
        elif sx > 0 and sy > 0:
            box = (x - 2 * radius, y - 2 * radius, x, y)
            start, end = 180, 270
        else:
            box = (x, y - 2 * radius, x + 2 * radius, y)
            start, end = 270, 360
        draw.arc([px(box[0]), px(box[1]), px(box[2]), px(box[3])],
                 start=start, end=end, fill=color, width=max(1, px(1.2)))
    dx, dy = -sx * 104, -sy * 104
    line(draw, x, y, x + dx, y + dy, color, 1)
    circle(draw, x + dx, y + dy, 5, color, fill=color)


def open_book(draw, cx, cy, width, height, ink, fill):
    left = [
        (cx, cy - height * 0.42),
        (cx - width * 0.50, cy - height * 0.60),
        (cx - width * 0.46, cy + height * 0.44),
        (cx, cy + height * 0.58),
    ]
    right = [(2 * cx - x, y) for x, y in left]
    draw.polygon([(px(x), px(y)) for x, y in left], fill=fill, outline=ink,
                 width=max(1, px(1.4)))
    draw.polygon([(px(x), px(y)) for x, y in right], fill=fill, outline=ink,
                 width=max(1, px(1.4)))
    for i in range(1, 4):
        t = i / 4
        y0 = cy - height * 0.42 + height * 1.0 * t
        line(draw, cx - width * 0.06, y0, cx - width * 0.44,
             y0 - height * 0.12, rgba(ink, 90), 0.8)
        line(draw, cx + width * 0.06, y0, cx + width * 0.44,
             y0 - height * 0.12, rgba(ink, 90), 0.8)
    line(draw, cx, cy - height * 0.44, cx, cy + height * 0.58, ink, 1.4)


def leaf(draw, x, y, length, width, angle, color):
    ca, sa = math.cos(angle), math.sin(angle)
    points = []
    for t, offset in ((0.0, 0.0), (0.55, width), (1.0, 0.0), (0.55, -width)):
        px_ = x + ca * length * t - sa * offset
        py_ = y + sa * length * t + ca * offset
        points.append((px(px_), px(py_)))
    draw.polygon(points, fill=color)


def laurel(draw, cx, cy, side, color):
    p0 = (cx + side * 100, cy + 190)
    p1 = (cx + side * 330, cy + 170)
    p2 = (cx + side * 470, cy - 40)
    stem = []
    for i in range(61):
        t = i / 60
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        stem.append((px(x), px(y)))
    draw.line(stem, fill=color, width=max(1, px(1.4)))
    for i in range(9):
        t = 0.10 + i * 0.095
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        dx = 2 * (1 - t) * (p1[0] - p0[0]) + 2 * t * (p2[0] - p1[0])
        dy = 2 * (1 - t) * (p1[1] - p0[1]) + 2 * t * (p2[1] - p1[1])
        angle = math.atan2(dy, dx)
        for flip in (-1, 1):
            leaf(draw, x, y, 44 - i * 2, 10, angle + flip * 0.9, color)


def bookplate():
    img = paper_base()
    img = foxing(img, 52, 11)
    draw = ImageDraw.Draw(img)

    for radius, alpha in ((640, 55), (624, 34)):
        circle(draw, W / 2, 1120, radius, rgba(PAPER_DEEP, alpha), 2)
    for inset, width, alpha in ((116, 3, 210), (138, 1, 150), (178, 1, 80)):
        rect(draw, inset, inset, W - inset, H - inset, rgba(IRON, alpha), width)
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        corner_flourish(draw, W / 2 + sx * (W / 2 - 178),
                        H / 2 + sy * (H / 2 - 178), sx, sy, rgba(IRON, 170))

    cx = W / 2
    text(draw, cx, 520, "EX LIBRIS", 40, rgba(OXBLOOD, 235), anchor="mt",
         spacing=11)
    line(draw, cx - 420, 606, cx - 52, 606, rgba(IRON, 150), 1.2)
    line(draw, cx + 52, 606, cx + 420, 606, rgba(IRON, 150), 1.2)
    draw.polygon([(px(cx), px(594)), (px(cx + 14), px(606)),
                  (px(cx), px(618)), (px(cx - 14), px(606))],
                 fill=rgba(OXBLOOD, 220))

    text(draw, cx, 690, "MARGINALIA", 182, rgba(INK, 245), anchor="mt",
         style="bold", spacing=12)
    text(draw, cx, 916, "ANNOTATIONS IN THE MARGIN", 33, rgba(MUTED, 235),
         anchor="mt", spacing=8)

    open_book(draw, cx, 1210, 430, 220, rgba(IRON, 210), rgba(PAPER_LIGHT, 210))
    laurel(draw, cx, 1210, -1, rgba(GREEN, 190))
    laurel(draw, cx, 1210, 1, rgba(GREEN, 190))

    text(draw, cx, 1470, "read deeply · mark what matters", 48,
         rgba(OXBLOOD, 225), anchor="mt", style="italic")
    line(draw, cx - 300, 1582, cx + 300, 1582, rgba(IRON, 120), 1)
    text(draw, cx, 1616, "EX COLLECTIONE · MMXXVI", 24, rgba(MUTED, 215),
         anchor="mt", spacing=6)
    text(draw, cx, 1668, "PLATE II  /  EX LIBRIS", 20, rgba(MUTED, 180),
         anchor="mt", spacing=5)
    return img


def gilt_line(draw, x1, y1, x2, y2, width=2.0, alpha=235):
    line(draw, x1 + 1.2, y1 + 1.4, x2 + 1.2, y2 + 1.4, rgba((42, 30, 10), 150),
         width + 1.6)
    line(draw, x1, y1, x2, y2, rgba(GOLD, alpha), width)
    line(draw, x1, y1 - 0.5, x2, y2 - 0.5, rgba(GOLD_LIGHT, int(alpha * 0.75)),
         max(1.0, width * 0.4))


def gilt_rect(draw, x1, y1, x2, y2, width=2.0, alpha=235):
    gilt_line(draw, x1, y1, x2, y1, width, alpha)
    gilt_line(draw, x2, y1, x2, y2, width, alpha)
    gilt_line(draw, x2, y2, x1, y2, width, alpha)
    gilt_line(draw, x1, y2, x1, y1, width, alpha)


def gilt_corner(draw, x, y, sx, sy):
    for radius in (74, 104, 134):
        if sx < 0 and sy < 0:
            box = (x, y, x + 2 * radius, y + 2 * radius)
            start, end = 0, 90
        elif sx > 0 and sy < 0:
            box = (x - 2 * radius, y, x, y + 2 * radius)
            start, end = 90, 180
        elif sx > 0 and sy > 0:
            box = (x - 2 * radius, y - 2 * radius, x, y)
            start, end = 180, 270
        else:
            box = (x, y - 2 * radius, x + 2 * radius, y)
            start, end = 270, 360
        draw.arc([px(box[0]), px(box[1]), px(box[2]), px(box[3])],
                 start=start, end=end, fill=rgba((48, 34, 12), 150),
                 width=max(1, px(3.6)))
        draw.arc([px(box[0]), px(box[1]), px(box[2]), px(box[3])],
                 start=start, end=end, fill=rgba(GOLD, 230),
                 width=max(1, px(1.8)))
    dx, dy = -sx * 150, -sy * 150
    line(draw, x, y, x + dx, y + dy, rgba((48, 34, 12), 120), 3)
    line(draw, x, y, x + dx, y + dy, rgba(GOLD, 220), 1.4)
    circle(draw, x + dx, y + dy, 8, rgba((48, 34, 12), 120), fill=rgba(GOLD, 230))


def binding():
    img = gradient((30, 52, 42), (10, 20, 16)).convert("RGBA")
    noise = Image.effect_noise((CW, CH), 14).convert("L")
    dark = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    dark.putalpha(noise.point(lambda v: int(abs(v - 128) * 0.42)))
    img = Image.alpha_composite(img, dark)

    draw = ImageDraw.Draw(img)
    rnd = random.Random(21)
    for _ in range(900):
        x = rnd.uniform(0, W)
        y = rnd.uniform(0, H)
        length = rnd.uniform(6, 40)
        angle = rnd.uniform(-0.5, 0.5)
        line(draw, x, y, x + math.cos(angle) * length,
             y + math.sin(angle) * length,
             rgba(rnd.choice(((8, 14, 11), (54, 78, 64))),
                  rnd.randint(8, 26)), 0.7)

    img = radial_glow(img, 760, 430, 2100, (222, 182, 108), 0.16)
    img = vignette(img, 62)
    draw = ImageDraw.Draw(img)

    gilt_rect(draw, 108, 108, W - 108, H - 108, 2.6, 235)
    gilt_rect(draw, 136, 136, W - 136, H - 136, 1.1, 200)
    gilt_rect(draw, 226, 226, W - 226, H - 226, 1.6, 225)
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        gilt_corner(draw, W / 2 + sx * (W / 2 - 226),
                    H / 2 + sy * (H / 2 - 226), sx, sy)

    cx, cy = W / 2, H / 2 - 20
    hw, hh = 720, 470
    lozenge = [(cx, cy - hh), (cx + hw, cy), (cx, cy + hh), (cx - hw, cy)]
    draw.polygon([(px(x), px(y)) for x, y in lozenge],
                 outline=rgba((44, 32, 12), 170), width=max(1, px(3.4)))
    draw.polygon([(px(x), px(y)) for x, y in lozenge],
                 outline=rgba(GOLD, 235), width=max(1, px(1.7)))
    inner = [(cx, cy - hh * 0.86), (cx + hw * 0.86, cy),
             (cx, cy + hh * 0.86), (cx - hw * 0.86, cy)]
    draw.polygon([(px(x), px(y)) for x, y in inner],
                 outline=rgba(GOLD, 190), width=max(1, px(1.0)))

    for i in range(24):
        angle = math.tau * i / 24
        long_ray = i % 2 == 0
        r0 = 46
        r1 = 168 if long_ray else 108
        x0, y0 = cx + math.cos(angle) * r0, cy + math.sin(angle) * r0
        x1, y1 = cx + math.cos(angle) * r1, cy + math.sin(angle) * r1
        gilt_line(draw, x0, y0, x1, y1, 1.2 if long_ray else 0.9, 215)
        if long_ray:
            circle(draw, x1, y1, 4, rgba(GOLD_LIGHT, 210), fill=rgba(GOLD, 220))
    circle(draw, cx, cy, 42, rgba((44, 32, 12), 150), 3.4)
    circle(draw, cx, cy, 42, rgba(GOLD, 230), 1.6)
    circle(draw, cx, cy, 14, rgba(GOLD, 220), 1.2, fill=rgba(GOLD, 120))

    # Small tooled diamonds above and below the central panel.
    for dy in (-hh - 92, hh + 92):
        diamond = [(cx, cy + dy - 18), (cx + 26, cy + dy),
                   (cx, cy + dy + 18), (cx - 26, cy + dy)]
        draw.polygon([(px(x), px(y)) for x, y in diamond],
                     outline=rgba(GOLD, 210), width=max(1, px(1.2)))
        gilt_line(draw, cx - 190, cy + dy, cx - 52, cy + dy, 1.0, 190)
        gilt_line(draw, cx + 52, cy + dy, cx + 190, cy + dy, 1.0, 190)

    text(draw, cx, 1690, "MARGINALIA", 66, rgba(GOLD, 238), anchor="mt",
         style="bold", spacing=16)
    gilt_line(draw, cx - 230, 1790, cx + 230, 1790, 1.0, 190)
    text(draw, cx, 1816, "EX COLLECTIONE  ·  MMXXVI", 24, rgba(GOLD_LIGHT, 205),
         anchor="mt", spacing=6)
    text(draw, cx, 1874, "FULL LEATHER  /  GILT TOOLING  /  PLATE III", 18,
         rgba(GOLD_LIGHT, 145), anchor="mt", spacing=4)
    return img


def make_spine(width, height, color, rnd):
    sw, sh = max(2, px(width)), max(2, px(height))
    img = Image.new("RGBA", (sw, sh), rgba(color))
    draw = ImageDraw.Draw(img)
    top = lerp(color, (255, 255, 255), 0.10)
    bottom = lerp(color, (0, 0, 0), 0.32)
    for y in range(sh):
        draw.line([(0, y), (sw, y)], fill=rgba(lerp(top, bottom, y / (sh - 1))))
    draw.line([(0, 0), (0, sh)], fill=rgba((255, 255, 255), 60), width=max(1, px(1)))
    draw.line([(sw - 1, 0), (sw - 1, sh)], fill=rgba((0, 0, 0), 110),
              width=max(1, px(1)))

    band = max(px(6), int(sh * 0.018))
    positions = []
    if rnd.random() < 0.86:
        positions.append(rnd.uniform(0.07, 0.14))
    if rnd.random() < 0.86:
        positions.append(rnd.uniform(0.84, 0.92))
    if rnd.random() < 0.28:
        positions.append(rnd.uniform(0.46, 0.56))
    for pos in sorted(positions):
        by = int(sh * pos)
        draw.rectangle([px(5), by, sw - px(5), by + band],
                       fill=rgba(GOLD_LIGHT, 185))
        if rnd.random() < 0.7:
            draw.rectangle([px(5), by + band + px(2), sw - px(5),
                            by + band + px(4)], fill=rgba(GOLD, 135))

    titles = ("MARGINALIA", "ON READING", "THE COMMONPLACE", "INK & PAPER",
              "LEAVES", "THE MARGIN", "FOLIO", "EX LIBRIS", "QUIET PAGES",
              "COLOPHON", "ESSAYS", "THE ENDPAPER", "A BOOK OF NOTES",
              "PAPER & INK", "THE READING ROOM", "MARGINS", "ANNOTATIONS",
              "BINDINGS", "PALIMPSEST", "THE COLOPHON", "SECOND READING",
              "FOXING", "END PAPERS", "A PRIVATE LIBRARY", "LEAF BY LEAF",
              "THE QUIET HOUR", "COMMONPLACE", "NOTES IN THE MARGIN")
    if rnd.random() < 0.84:
        title = rnd.choice(titles)
        size = rnd.uniform(14, 21)
        face = font(size, "regular")
        tw = int(sum(draw.textlength(ch, font=face) for ch in title)
                 + px(2.2) * (len(title) - 1))
        th = int(px(size * 1.5))
        plate = Image.new("RGBA", (tw + px(8), th), (0, 0, 0, 0))
        pd = ImageDraw.Draw(plate)
        x = px(4)
        for ch in title:
            pd.text((x, 0), ch, font=face, fill=rgba(GOLD_LIGHT, 205),
                    anchor="lt")
            x += draw.textlength(ch, font=face) + px(2.2)
        plate = plate.rotate(-90, expand=True)
        if plate.width < sw - px(6):
            px_x = (sw - plate.width) // 2
            px_y = int(sh * rnd.uniform(0.18, 0.34))
            if px_y + plate.height > sh - px(20):
                px_y = max(px(14), sh - px(20) - plate.height)
            img.alpha_composite(plate, (px_x, px_y))
    else:
        cy = int(sh * rnd.uniform(0.22, 0.36))
        diamond = [(px(sw / 2), cy - px(10)), (px(sw / 2) + px(14), cy),
                   (px(sw / 2), cy + px(10)), (px(sw / 2) - px(14), cy)]
        draw.polygon(diamond, outline=rgba(GOLD_LIGHT, 160),
                     width=max(1, px(0.9)))
    return img


def spines():
    img = gradient((20, 28, 23), (8, 12, 10)).convert("RGBA")
    img = radial_glow(img, 640, 280, 2000, (222, 176, 96), 0.20)

    back = ImageDraw.Draw(img)
    for top, shelf in ((252, 760), (872, 1380), (1492, 2000)):
        fill_rect(back, 0, top - 26, W, shelf, rgba((11, 17, 14), 150))
        fill_rect(back, 0, shelf, W, shelf + 34, rgba((46, 36, 25), 255))
        line(back, 0, shelf, W, shelf, rgba((154, 120, 74), 175), 2.0)
        line(back, 0, shelf + 3, W, shelf + 3, rgba((96, 72, 44), 120), 1.0)
        line(back, 0, shelf + 34, W, shelf + 34, rgba((0, 0, 0), 195), 2.0)

        rnd = random.Random(top)
        x = -30.0
        while x < W + 30:
            if rnd.random() < 0.05 and x > 80:
                x += rnd.uniform(18, 42)
            width = rnd.uniform(46, 118)
            height = (shelf - top) * rnd.uniform(0.58, 0.98)
            color = rnd.choice((
                (31, 60, 47), (58, 38, 32), (86, 30, 34), (32, 44, 62),
                (74, 62, 40), (44, 52, 44), (108, 74, 44), (26, 36, 33),
                (94, 52, 40), (38, 54, 50),
            ))
            spine = make_spine(width, height, color, rnd)
            img.alpha_composite(spine, (px(x), px(shelf - height)))
            x += width + rnd.uniform(1.5, 4.5)

    img = vignette(img, 66)
    img = radial_glow(img, 380, 120, 1500, (230, 186, 110), 0.10)
    draw = ImageDraw.Draw(img)
    text(draw, W / 2, H - 74, "MARGINALIA  ·  BINDINGS  ·  PLATE IV", 22,
         rgba(GOLD_LIGHT, 150), anchor="mt", spacing=6)
    return img


def main():
    out = Path.home() / "Pictures" / "walls" / "marginalia"
    (out / "light").mkdir(parents=True, exist_ok=True)
    (out / "dark").mkdir(parents=True, exist_ok=True)
    builders = {
        ("light", "01-marginalia-endpaper"): endpaper,
        ("light", "02-marginalia-bookplate"): bookplate,
        ("dark", "01-marginalia-binding"): binding,
        ("dark", "02-marginalia-spines"): spines,
    }
    wanted = sys.argv[1:]
    for (mode, name), builder in builders.items():
        if wanted and not any(kind in name or kind == mode for kind in wanted):
            continue
        img = builder().convert("RGB")
        path = out / mode / f"{name}.jpg"
        img.save(path, quality=92, subsampling=1, optimize=True)
        print(path)


if __name__ == "__main__":
    main()
