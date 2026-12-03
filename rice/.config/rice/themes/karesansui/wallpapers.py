#!/usr/bin/env python3
"""Generate original dry-garden wallpapers for the Karesansui theme.

Four sheets: a raked-sand garden and a shoji screen (light), a moonlit
garden and a stone lantern (dark). Everything is drawn from vectors and
hand-picked pigments; nothing is sampled from a photograph.
"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H = 3840, 2160
S = 2
CW, CH = W * S, H * S

SANS = "/usr/share/fonts/liberation/LiberationSans-Regular.ttf"
SANS_B = "/usr/share/fonts/liberation/LiberationSans-Bold.ttf"

# Day: warm sand, grey stone, moss, rice paper
SAND = (242, 238, 227)
SAND_LIGHT = (250, 247, 238)
SAND_DEEP = (231, 225, 210)
RAKE = (208, 200, 182)
RAKE_DEEP = (194, 185, 165)
STONE = (126, 129, 118)
STONE_LIGHT = (172, 173, 159)
STONE_DARK = (86, 90, 82)
MOSS = (104, 124, 84)
MOSS_LIGHT = (146, 162, 116)
MOSS_DARK = (72, 92, 60)
INK = (43, 49, 43)
PAPER = (246, 241, 229)
PAPER_LIGHT = (252, 248, 239)
PAPER_DEEP = (236, 229, 214)
WOOD = (150, 118, 82)
WOOD_DARK = (106, 80, 55)
WOOD_LIGHT = (184, 152, 112)

# Night: charcoal-teal, moonlit sand, moss, warm lantern light
NIGHT = (20, 25, 26)
NIGHT_DEEP = (12, 16, 17)
NIGHT_SKY = (26, 35, 37)
SAND_N = (56, 61, 55)
SAND_N_LIGHT = (72, 77, 68)
SAND_N_DEEP = (44, 49, 44)
RAKE_N = (42, 47, 42)
STONE_N = (62, 66, 60)
STONE_N_LIGHT = (84, 88, 78)
STONE_N_DARK = (38, 42, 37)
MOSS_N = (44, 58, 42)
MOSS_N_LIGHT = (64, 80, 58)
MOON = (228, 226, 205)
WARM = (217, 180, 138)
WARM_DEEP = (156, 116, 76)
PALE = (244, 241, 226)


def px(value: float) -> int:
    return int(round(value * S))


def rgba(color, alpha=255):
    return (color[0], color[1], color[2], alpha)


def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def shade(color, amount):
    if amount >= 0:
        return lerp(color, (255, 255, 255), amount)
    return lerp(color, (0, 0, 0), -amount)


def font(size, style="regular"):
    path = SANS_B if style == "bold" else SANS
    return ImageFont.truetype(path, px(size))


def text(draw, x, y, value, size, color, anchor="lt", style="regular",
         spacing=0.0):
    face = font(size, style)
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
        draw.text((px(x), px(y)), ch, font=face, fill=color,
                  anchor="l" + anchor[1])
        x += (width + spacing * S) / S


def gradient(top, bottom):
    small = Image.new("RGB", (1, CH))
    d = ImageDraw.Draw(small)
    for y in range(CH):
        d.point((0, y), fill=lerp(top, bottom, y / max(1, CH - 1)))
    return small.resize((CW, CH))


def area_gradient(top, bottom, y0, y1):
    small = Image.new("RGB", (1, CH))
    d = ImageDraw.Draw(small)
    span = max(1.0, y1 - y0)
    for yy in range(CH):
        t = max(0.0, min(1.0, (yy / S - y0) / span))
        d.point((0, yy), fill=lerp(top, bottom, t))
    return small.resize((CW, CH))


def radial_glow(img, cx, cy, radius, color, strength):
    side = 300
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


def vignette(img, strength=34):
    small = Image.new("L", (96, 54))
    d = ImageDraw.Draw(small)
    for y in range(54):
        for x in range(96):
            dx = (x - 47.5) / 47.5
            dy = (y - 26.5) / 26.5
            r = min(1.0, math.hypot(dx, dy) / 1.38)
            d.point((x, y), fill=int(strength * (r ** 2.1)))
    black = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    black.putalpha(small.resize((CW, CH), Image.BICUBIC))
    return Image.alpha_composite(img, black)


def grain(img, strength=5):
    noise = Image.effect_noise((CW, CH), 15).convert("L")
    alpha = noise.point(lambda v: int(abs(v - 128) * strength / 64))
    layer = Image.new("RGBA", (CW, CH), (255, 255, 255, 0))
    layer.putalpha(alpha)
    return Image.alpha_composite(img, layer)


def mottle(img, light, deep, seed=3, count=26, blur=70, low=8, high=18):
    layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    rnd = random.Random(seed)
    for _ in range(count):
        x = rnd.uniform(0, W)
        y = rnd.uniform(0, H)
        r = rnd.uniform(140, 460)
        color = deep if rnd.random() < 0.5 else light
        draw.ellipse([(px(x - r), px(y - r)), (px(x + r), px(y + r))],
                     fill=rgba(color, rnd.randint(low, high)))
    layer = layer.filter(ImageFilter.GaussianBlur(px(blur)))
    return Image.alpha_composite(img, layer)


def soft_shadow(img, cx, cy, rx, ry, color=(0, 0, 0), alpha=60, blur=18):
    layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.ellipse([(px(cx - rx), px(cy - ry)), (px(cx + rx), px(cy + ry))],
                 fill=rgba(color, alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(px(blur)))
    return Image.alpha_composite(img, layer)


def poly(draw, verts, color, outline=None, width=0.0):
    pts = [(px(x), px(y)) for x, y in verts]
    if color is None or (isinstance(color, tuple) and len(color) == 4
                         and color[3] == 0):
        color = None
    draw.polygon(pts, fill=color, outline=outline,
                 width=max(1, px(width)) if outline else 0)


def line(draw, x1, y1, x2, y2, color, width=1.0):
    draw.line([(px(x1), px(y1)), (px(x2), px(y2))], fill=color,
              width=max(1, px(width)))


# ---------------------------------------------------------------------------
# Sand and stones


def rake_field(img, groove, highlight, spacing=30, amp=3.0, seed=5):
    """Wavy horizontal rake lines with a lit ridge under each groove."""
    draw = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    phase = rnd.uniform(0, math.tau)
    phase2 = rnd.uniform(0, math.tau)
    step = 20
    y = -spacing
    while y < H + spacing:
        points = []
        x = 0
        while x <= W + step:
            wobble = (amp * math.sin(x / 620.0 * math.tau + phase)
                      + amp * 0.45 * math.sin(x / 190.0 * math.tau + phase2))
            points.append((x, y + wobble))
            x += step
        draw.line([(px(a), px(b)) for a, b in points], fill=groove,
                  width=max(1, px(2.0)))
        draw.line([(px(a), px(b + 3.2)) for a, b in points], fill=highlight,
                  width=max(1, px(1.4)))
        y += spacing
    return img


def stone_shape(cx, cy, r, seed):
    rnd = random.Random(seed)
    waves = [(rnd.uniform(0, math.tau), rnd.uniform(2, 4),
              rnd.uniform(0.015, 0.042)) for _ in range(3)]
    pts = []
    n = 200
    for k in range(n):
        a = math.tau * k / n
        wob = 1.0
        for phase, freq, amount in waves:
            wob += amount * math.sin(freq * a + phase)
        pts.append((cx + r * wob * math.cos(a),
                    cy + r * wob * 0.82 * math.sin(a)))
    return pts


def draw_stone(img, cx, cy, r, seed, base, light, dark, shadow_alpha=64):
    img = soft_shadow(img, cx + r * 0.12, cy + r * 0.20, r * 1.06, r * 0.60,
                      alpha=shadow_alpha, blur=22)
    img = soft_shadow(img, cx + r * 0.05, cy + r * 0.10, r * 0.94, r * 0.50,
                      alpha=int(shadow_alpha * 0.55), blur=8)
    pts = stone_shape(cx, cy, r, seed)
    mask = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(mask).polygon([(px(x), px(y)) for x, y in pts], fill=255)
    body = area_gradient(light, dark, cy - r * 0.95, cy + r * 0.95)
    img.paste(body, (0, 0), mask)
    draw = ImageDraw.Draw(img)
    draw.polygon([(px(x), px(y)) for x, y in pts], outline=rgba(dark, 200),
                 width=max(1, px(2.2)))
    # a soft upper-left ridge
    rnd = random.Random(seed + 1)
    for _ in range(3):
        a0 = rnd.uniform(2.1, 2.8)
        a1 = a0 + rnd.uniform(0.5, 1.1)
        rr = r * rnd.uniform(0.58, 0.8)
        arc = [(cx + rr * math.cos(a0 + (a1 - a0) * t / 40) * 1.0,
                cy + rr * math.sin(a0 + (a1 - a0) * t / 40) * 0.82)
               for t in range(41)]
        draw.line([(px(x), px(y)) for x, y in arc], fill=rgba(light, 120),
                  width=max(1, px(2.6)))
    # fine speckle
    for _ in range(70):
        a = rnd.uniform(0, math.tau)
        rr = r * math.sqrt(rnd.random()) * 0.92
        x = cx + rr * math.cos(a)
        y = cy + rr * 0.82 * math.sin(a)
        tone = shade(base, rnd.uniform(-0.16, 0.14))
        draw.ellipse([(px(x - 2), px(y - 2)), (px(x + 2), px(y + 2))],
                     fill=rgba(tone, rnd.randint(30, 90)))
    return img


def rings_layer(img, cx, cy, r, groove, highlight, spacing=30, seed=7,
                fade=2.55):
    outer = r * fade
    gmask = Image.new("L", (CW, CH), 0)
    hmask = Image.new("L", (CW, CH), 0)
    gd = ImageDraw.Draw(gmask)
    hd = ImageDraw.Draw(hmask)
    count = int((outer - r * 1.15) / spacing) + 1
    n = 150
    for i in range(count):
        rr = r * 1.15 + i * spacing
        pts = []
        for k in range(n + 1):
            a = math.tau * k / n
            wob = (1 + 0.018 * math.sin(3 * a + seed)
                   + 0.012 * math.sin(5 * a + seed * 2))
            pts.append((cx + rr * wob * math.cos(a),
                        cy + rr * wob * 0.84 * math.sin(a)))
        gd.line([(px(x), px(y)) for x, y in pts], fill=255,
                width=max(1, px(2.0)))
        pts = []
        for k in range(n + 1):
            a = math.tau * k / n
            wob = (1 + 0.018 * math.sin(3 * a + seed)
                   + 0.012 * math.sin(5 * a + seed * 2))
            pts.append((cx + rr * wob * math.cos(a),
                        cy + (rr * wob + 3.4) * 0.84 * math.sin(a)))
        hd.line([(px(x), px(y)) for x, y in pts], fill=255,
                width=max(1, px(1.3)))
    # fade the ring field out at its edge
    mask_small = Image.new("L", (200, 200), 0)
    md = ImageDraw.Draw(mask_small)
    for y in range(200):
        for x in range(200):
            dx = (x - 99.5) / 99.5
            dy = (y - 99.5) / 99.5
            d = math.hypot(dx, dy)
            inner = (r * 1.15) / outer
            v = 0
            if d <= 1.0:
                t = max(0.0, min(1.0, (d - inner) / (1.0 - inner)))
                v = int(255 * (1.0 - t * t))
            md.point((x, y), fill=v)
    size = int(outer * 2 * S)
    mask_small = mask_small.resize((size, size), Image.BICUBIC)
    canvas = Image.new("L", (CW, CH), 0)
    canvas.paste(mask_small, (px(cx) - size // 2, px(cy) - size // 2))
    gmask = ImageChops.multiply(gmask, canvas).point(lambda v: int(v * 0.90))
    hmask = ImageChops.multiply(hmask, canvas).point(lambda v: int(v * 0.68))
    glayer = Image.new("RGBA", (CW, CH), rgba(groove, 255))
    glayer.putalpha(gmask)
    hlayer = Image.new("RGBA", (CW, CH), rgba(highlight, 255))
    hlayer.putalpha(hmask)
    img = Image.alpha_composite(img, glayer)
    return Image.alpha_composite(img, hlayer)


def moss_patch(img, cx, cy, r, color, light, dark, seed=9):
    rnd = random.Random(seed)
    mask = Image.new("L", (CW, CH), 0)
    md = ImageDraw.Draw(mask)
    for _ in range(15):
        a = rnd.uniform(0, math.tau)
        d = r * rnd.uniform(0, 0.62)
        rr = rnd.uniform(0.26, 0.5) * r
        x = cx + d * math.cos(a)
        y = cy + d * 0.7 * math.sin(a)
        md.ellipse([(px(x - rr), px(y - rr * 0.8)),
                    (px(x + rr), px(y + rr * 0.8))],
                   fill=rnd.randint(185, 255))
    mask = mask.filter(ImageFilter.GaussianBlur(px(11)))
    base = Image.new("RGBA", (CW, CH), rgba(color, 255))
    base.putalpha(mask)
    img = Image.alpha_composite(img, base)

    light_mask = Image.new("L", (CW, CH), 0)
    ld = ImageDraw.Draw(light_mask)
    for _ in range(9):
        a = rnd.uniform(0, math.tau)
        d = r * rnd.uniform(0, 0.4)
        rr = rnd.uniform(0.16, 0.32) * r
        x = cx + d * math.cos(a)
        y = cy + d * 0.7 * math.sin(a)
        ld.ellipse([(px(x - rr), px(y - rr * 0.75)),
                    (px(x + rr), px(y + rr * 0.75))],
                   fill=rnd.randint(170, 240))
    light_mask = light_mask.filter(ImageFilter.GaussianBlur(px(9)))
    light_mask = ImageChops.multiply(
        light_mask, mask.point(lambda v: int(v * 0.62)))
    light_layer = Image.new("RGBA", (CW, CH), rgba(light, 255))
    light_layer.putalpha(light_mask)
    img = Image.alpha_composite(img, light_layer)

    draw = ImageDraw.Draw(img)
    for _ in range(240):
        a = rnd.uniform(0, math.tau)
        d = r * math.sqrt(rnd.random()) * 0.95
        x = cx + d * math.cos(a)
        y = cy + d * 0.72 * math.sin(a)
        if mask.getpixel((min(CW - 1, px(x)), min(CH - 1, px(y)))) < 45:
            continue
        rr = rnd.uniform(1.0, 3.4)
        tone = light if rnd.random() < 0.5 else dark
        draw.ellipse([(px(x - rr), px(y - rr)), (px(x + rr), px(y + rr))],
                     fill=rgba(tone, rnd.randint(50, 140)))
    return img


def caption(draw, left, right, ink, accent, alpha=180):
    line(draw, 120, H - 128, 120, H - 104, rgba(accent, 150), 1.5)
    text(draw, 140, H - 126, left, 20, rgba(ink, alpha), spacing=5)
    text(draw, W - 140, H - 126, right, 18, rgba(ink, alpha - 30),
         anchor="rt", spacing=5)


def border(draw, color):
    draw.rectangle([(px(64), px(64)), (px(W - 64), px(H - 64))],
                   outline=rgba(color, 110), width=max(1, px(1.5)))


# ---------------------------------------------------------------------------
# Sheets


def raked_day():
    img = gradient(SAND_LIGHT, SAND_DEEP).convert("RGBA")
    img = mottle(img, SAND_LIGHT, SAND_DEEP, seed=3, count=30)
    img = rake_field(img, rgba(RAKE, 180), rgba((255, 253, 246), 120),
                     spacing=32, amp=3.2, seed=5)

    stones = [
        (W * 0.635, H * 0.50, 250, 21),
        (W * 0.363, H * 0.665, 165, 33),
        (W * 0.475, H * 0.315, 108, 47),
    ]
    for cx, cy, r, seed in stones:
        img = rings_layer(img, cx, cy, r, RAKE_DEEP, (255, 253, 244),
                          spacing=32, seed=seed)
    img = radial_glow(img, W * 0.20, H * 0.12, 2100, (255, 252, 240), 0.20)
    for cx, cy, r, seed in stones:
        img = draw_stone(img, cx, cy, r, seed, STONE, STONE_LIGHT, STONE_DARK)
    for cx, cy, r, seed in (
        (W * 0.150, H * 0.790, 46, 61),
        (W * 0.205, H * 0.845, 32, 67),
        (W * 0.115, H * 0.870, 24, 71),
    ):
        img = draw_stone(img, cx, cy, r, seed, STONE, STONE_LIGHT, STONE_DARK,
                         shadow_alpha=48)
    img = moss_patch(img, W * 0.688, H * 0.585, 150, MOSS, MOSS_LIGHT,
                     MOSS_DARK, seed=11)
    img = moss_patch(img, W * 0.318, H * 0.745, 96, MOSS, MOSS_LIGHT,
                     MOSS_DARK, seed=19)
    img = radial_glow(img, W * 0.5, H * 0.45, 1500, (255, 250, 232), 0.08)
    draw = ImageDraw.Draw(img)
    border(draw, STONE)
    caption(draw, "KARESANSUI  /  RAKED SAND", "DRY GARDEN  /  PLATE I",
            INK, STONE)
    img = vignette(img, 26)
    return grain(img, 5)


def leaf_polygon(cx, cy, length, width, angle):
    ca, sa = math.cos(angle), math.sin(angle)
    base = [(-0.10 * length, 0.0),
            (0.30 * length, -0.34 * width),
            (0.72 * length, -0.46 * width),
            (1.00 * length, 0.0),
            (0.72 * length, 0.46 * width),
            (0.30 * length, 0.34 * width)]
    return [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in base]


def branch_mask_multi(specs, seed=4):
    mask = Image.new("L", (CW, CH), 0)
    draw = ImageDraw.Draw(mask)
    rnd = random.Random(seed)
    for points, width_start, width_end, leaf_count, leaf_len in specs:
        n = len(points) - 1
        for i in range(n):
            w = width_start + (width_end - width_start) * (i / n)
            draw.line([(px(points[i][0]), px(points[i][1])),
                       (px(points[i + 1][0]), px(points[i + 1][1]))],
                      fill=255, width=max(1, px(w)))
        for k in range(leaf_count):
            t = 0.10 + 0.86 * k / max(1, leaf_count - 1)
            idx = min(n - 1, int(t * n))
            x0, y0 = points[idx]
            x1, y1 = points[idx + 1]
            ang = math.atan2(y1 - y0, x1 - x0)
            for side in (-1, 1):
                if rnd.random() < 0.22:
                    continue
                a = ang + side * rnd.uniform(0.55, 1.02)
                length = leaf_len * rnd.uniform(0.72, 1.12)
                draw.polygon(
                    [(px(x), px(y)) for x, y in
                     leaf_polygon(x0, y0, length, length * 0.40, a)],
                    fill=255,
                )
                draw.line(
                    [(px(x0), px(y0)),
                     (px(x0 + math.cos(a) * length * 0.18),
                      px(y0 + math.sin(a) * length * 0.18))],
                    fill=255, width=max(1, px(2.5)),
                )
    return mask


def shoji_day():
    img = gradient(PAPER_LIGHT, PAPER_DEEP).convert("RGBA")
    img = mottle(img, PAPER_LIGHT, PAPER_DEEP, seed=8, count=22,
                 blur=80, low=5, high=13)

    # paper fibres
    draw = ImageDraw.Draw(img)
    rnd = random.Random(31)
    for _ in range(900):
        x = rnd.uniform(0, W)
        y = rnd.uniform(0, H)
        length = rnd.uniform(8, 90)
        tone = PAPER_DEEP if rnd.random() < 0.5 else (255, 253, 246)
        draw.line([(px(x), px(y)), (px(x + length), px(y))],
                  fill=rgba(tone, rnd.randint(6, 18)), width=1)

    # a soft garden silhouette bleeding through the paper
    veil = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    vd = ImageDraw.Draw(veil)
    for i in range(7):
        x = W * (0.08 + i * 0.135) + rnd.uniform(-30, 30)
        top = H * rnd.uniform(0.06, 0.2)
        w = rnd.uniform(10, 22)
        vd.rectangle([(px(x - w), px(top)), (px(x + w), px(H * 0.9))],
                     fill=rgba((150, 148, 120), 42))
        for j in range(6):
            ly = top + (H * 0.9 - top) * (j + 1) / 7
            vd.ellipse([(px(x - w * 3.2), px(ly - 8)),
                        (px(x - w * 1.1), px(ly + 8))],
                       fill=rgba((150, 148, 120), 34))
            vd.ellipse([(px(x + w * 1.1), px(ly - 8)),
                        (px(x + w * 3.2), px(ly + 8))],
                       fill=rgba((150, 148, 120), 34))
    veil = veil.filter(ImageFilter.GaussianBlur(px(26)))
    img = Image.alpha_composite(img, veil)

    # branch shadow on the paper
    branch_pts = []
    for i in range(64):
        t = i / 63
        x = W * (0.02 + 0.95 * t)
        y = H * 0.76 - H * 0.36 * (t ** 1.3) + H * 0.07 * math.sin(t * 4.2)
        branch_pts.append((x, y))

    def twig(points, t0, angle_off, length, bend, seed):
        rnd = random.Random(seed)
        idx = int(t0 * (len(points) - 1))
        bx, by = points[idx]
        x1, y1 = points[idx + 1]
        ang = math.atan2(y1 - by, x1 - bx) + angle_off
        out = []
        for i in range(12):
            u = i / 11
            a = ang + bend * u
            out.append((bx + math.cos(a) * length * u,
                        by + math.sin(a) * length * u))
        return out

    specs = [(branch_pts, 30, 7, 24, 220)]
    for t0, off, ln, bend, sd in (
        (0.26, -0.95, W * 0.13, -0.25, 71),
        (0.47, -0.72, W * 0.15, -0.32, 73),
        (0.67, -1.05, W * 0.11, -0.20, 79),
    ):
        specs.append((twig(branch_pts, t0, off, ln, bend, sd), 9, 2.0, 8, 160))
    smask = branch_mask_multi(specs, seed=12)
    smask = smask.filter(ImageFilter.GaussianBlur(px(9)))
    shadow = Image.new("RGBA", (CW, CH), rgba((92, 82, 64), 60))
    shadow.putalpha(smask.point(lambda v: int(v * 0.34)))
    img = Image.alpha_composite(img, shadow)

    # warm light from the upper left
    img = radial_glow(img, W * 0.12, H * 0.02, 2400, (255, 250, 235), 0.22)
    img = radial_glow(img, W * 0.72, H * 0.42, 1800, (255, 246, 226), 0.08)

    # wooden frame and kumiko grid
    draw = ImageDraw.Draw(img)
    outer = 74
    fill_rect = lambda x1, y1, x2, y2, c: draw.rectangle(
        [(px(x1), px(y1)), (px(x2), px(y2))], fill=c)
    fill_rect(0, 0, W, outer, rgba(WOOD_DARK, 255))
    fill_rect(0, H - outer, W, H, rgba(WOOD_DARK, 255))
    fill_rect(0, 0, outer, H, rgba(WOOD_DARK, 255))
    fill_rect(W - outer, 0, W, H, rgba(WOOD_DARK, 255))
    fill_rect(0, 0, W, outer - 8, rgba(WOOD, 255))
    fill_rect(0, H - outer + 8, W, H, rgba(WOOD, 255))
    fill_rect(0, 0, outer - 8, H, rgba(WOOD, 255))
    fill_rect(W - outer + 8, 0, W, H, rgba(WOOD, 255))
    inner = outer + 26
    fill_rect(inner, inner, W - inner, inner + 6, rgba(WOOD_DARK, 90))
    fill_rect(inner, H - inner - 6, W - inner, H - inner, rgba(WOOD_LIGHT, 120))
    fill_rect(inner, inner, inner + 6, H - inner, rgba(WOOD_DARK, 90))
    fill_rect(W - inner - 6, inner, W - inner, H - inner, rgba(WOOD_LIGHT, 110))

    bar = 24
    for i in range(1, 4):
        x = W * i / 4
        fill_rect(x - bar / 2, outer, x + bar / 2, H - outer, rgba(WOOD, 255))
        fill_rect(x - bar / 2, outer, x - bar / 2 + 4, H - outer,
                  rgba(WOOD_LIGHT, 200))
        fill_rect(x + bar / 2 - 4, outer, x + bar / 2, H - outer,
                  rgba(WOOD_DARK, 170))
    for j in range(1, 3):
        y = H * j / 3
        fill_rect(outer, y - 11, W - outer, y + 11, rgba(WOOD, 255))
        fill_rect(outer, y - 11, W - outer, y - 7, rgba(WOOD_LIGHT, 200))
        fill_rect(outer, y + 7, W - outer, y + 11, rgba(WOOD_DARK, 170))

    border(draw, WOOD_DARK)
    caption(draw, "KARESANSUI  /  SHOJI", "DRY GARDEN  /  PLATE II", INK,
            WOOD_DARK)
    img = vignette(img, 30)
    return grain(img, 5)


def raked_night():
    img = gradient(NIGHT_SKY, NIGHT_DEEP).convert("RGBA")
    img = mottle(img, SAND_N_LIGHT, NIGHT_DEEP, seed=13, count=24,
                 blur=80, low=6, high=14)
    img = rake_field(img, rgba(RAKE_N, 200), rgba(SAND_N_LIGHT, 120),
                     spacing=32, amp=3.0, seed=17)
    stones = [
        (W * 0.635, H * 0.50, 250, 21),
        (W * 0.363, H * 0.665, 165, 33),
        (W * 0.475, H * 0.315, 108, 47),
    ]
    for cx, cy, r, seed in stones:
        img = rings_layer(img, cx, cy, r, RAKE_N, SAND_N_LIGHT,
                          spacing=32, seed=seed)
    img = radial_glow(img, W * 0.78, H * 0.08, 2400, MOON, 0.20)
    for cx, cy, r, seed in stones:
        img = draw_stone(img, cx, cy, r, seed, STONE_N, STONE_N_LIGHT,
                         STONE_N_DARK, shadow_alpha=90)
    for cx, cy, r, seed in (
        (W * 0.150, H * 0.790, 46, 61),
        (W * 0.205, H * 0.845, 32, 67),
        (W * 0.115, H * 0.870, 24, 71),
    ):
        img = draw_stone(img, cx, cy, r, seed, STONE_N, STONE_N_LIGHT,
                         STONE_N_DARK, shadow_alpha=70)
    img = moss_patch(img, W * 0.688, H * 0.585, 150, MOSS_N, MOSS_N_LIGHT,
                     (34, 48, 32), seed=11)
    img = moss_patch(img, W * 0.318, H * 0.745, 96, MOSS_N, MOSS_N_LIGHT,
                     (34, 48, 32), seed=19)
    img = radial_glow(img, W * 0.5, H * 0.55, 1900, MOON, 0.06)
    draw = ImageDraw.Draw(img)
    border(draw, STONE_N_LIGHT)
    caption(draw, "KARESANSUI  /  MOON GARDEN", "DRY GARDEN  /  PLATE III",
            PALE, STONE_N_LIGHT, alpha=170)
    img = vignette(img, 40)
    return grain(img, 5)


def lantern_night():
    img = gradient(NIGHT_SKY, NIGHT).convert("RGBA")
    horizon = H * 0.56

    # moon and halo
    img = radial_glow(img, W * 0.40, H * 0.15, 1000, MOON, 0.16)
    draw = ImageDraw.Draw(img)
    draw.ellipse([(px(W * 0.40 - 78), px(H * 0.15 - 78)),
                  (px(W * 0.40 + 78), px(H * 0.15 + 78))],
                 fill=rgba(MOON, 210))
    rnd = random.Random(23)
    for _ in range(26):
        x = rnd.uniform(W * 0.05, W * 0.95)
        y = rnd.uniform(H * 0.04, H * 0.44)
        r = rnd.uniform(0.8, 2.0)
        draw.ellipse([(px(x - r), px(y - r)), (px(x + r), px(y + r))],
                     fill=rgba(MOON, rnd.randint(40, 110)))

    # ground, softened into the sky at the horizon
    ground = gradient(NIGHT, NIGHT_DEEP).convert("RGBA")
    gm_small = Image.new("L", (1, CH), 0)
    for yy in range(CH):
        t = (yy / S - (horizon - 55)) / 130.0
        t = max(0.0, min(1.0, t))
        gm_small.putpixel((0, yy), int(255 * (t * t * (3 - 2 * t))))
    gm = gm_small.resize((CW, CH), Image.BILINEAR)
    img = Image.composite(ground, img, gm)
    img = radial_glow(img, W * 0.46, horizon, 1300, (120, 130, 110), 0.06)

    # raked foreground in loose perspective
    draw = ImageDraw.Draw(img)
    y = horizon + 22
    row = 0
    while y < H + 40:
        gap = 30 + (y - horizon) * 0.055
        pts = []
        x = 0
        while x <= W + 30:
            wob = 3.0 * math.sin(x / 700.0 * math.tau + row * 0.7)
            pts.append((x, y + wob))
            x += 26
        draw.line([(px(a), px(b)) for a, b in pts], fill=rgba(RAKE_N, 190),
                  width=max(1, px(2.0)))
        draw.line([(px(a), px(b + 3.0)) for a, b in pts],
                  fill=rgba(SAND_N_LIGHT, 90), width=max(1, px(1.2)))
        y += gap
        row += 1

    # stone lantern: base, pillar, platform, light chamber, roof, finial
    cx = W * 0.66
    base_y = H * 0.855
    warm_center = (cx, H * 0.635)
    img = radial_glow(img, cx, base_y, 900, WARM, 0.16)
    img = radial_glow(img, warm_center[0], warm_center[1], 720, WARM, 0.24)
    draw = ImageDraw.Draw(img)

    def stone_fill(pts, top, bottom, outline=STONE_N_DARK):
        mask = Image.new("L", (CW, CH), 0)
        ImageDraw.Draw(mask).polygon([(px(x), px(y)) for x, y in pts],
                                     fill=255)
        ys = [y for _, y in pts]
        body = area_gradient(top, bottom, min(ys), max(ys))
        img.paste(body, (0, 0), mask)
        draw.polygon([(px(x), px(y)) for x, y in pts],
                     outline=rgba(outline, 220), width=max(1, px(2.0)))

    # base plinth
    stone_fill([(cx - 300, base_y), (cx + 300, base_y),
                (cx + 240, base_y - 74), (cx - 240, base_y - 74)],
               STONE_N_LIGHT, STONE_N_DARK)
    # lower step
    stone_fill([(cx - 220, base_y - 74), (cx + 220, base_y - 74),
                (cx + 190, base_y - 118), (cx - 190, base_y - 118)],
               STONE_N_LIGHT, STONE_N_DARK)
    # pillar
    stone_fill([(cx - 74, base_y - 118), (cx + 74, base_y - 118),
                (cx + 62, base_y - 400), (cx - 62, base_y - 400)],
               STONE_N, STONE_N_DARK)
    # platform
    stone_fill([(cx - 210, base_y - 400), (cx + 210, base_y - 400),
                (cx + 168, base_y - 462), (cx - 168, base_y - 462)],
               STONE_N_LIGHT, STONE_N_DARK)

    # light chamber with warm window
    ch_top, ch_bottom = base_y - 680, base_y - 462
    stone_fill([(cx - 156, ch_bottom), (cx + 156, ch_bottom),
                (cx + 142, ch_top), (cx - 142, ch_top)],
               STONE_N, STONE_N_DARK)
    win = [(cx - 82, ch_bottom - 34), (cx + 82, ch_bottom - 34),
           (cx + 68, ch_top + 38), (cx - 68, ch_top + 38)]
    mask = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(mask).polygon([(px(x), px(y)) for x, y in win], fill=255)
    glow = gradient(shade(WARM, 0.24), WARM_DEEP)
    img.paste(glow, (0, 0), mask)
    draw.polygon([(px(x), px(y)) for x, y in win],
                 outline=rgba(WARM_DEEP, 230), width=max(1, px(3.0)))
    # mullions
    draw.line([(px(cx), px(ch_bottom - 34)), (px(cx), px(ch_top + 38))],
              fill=rgba(STONE_N_DARK, 230), width=max(1, px(7)))
    draw.line([(px(cx - 74), px((ch_top + ch_bottom) / 2)),
               (px(cx + 74), px((ch_top + ch_bottom) / 2))],
              fill=rgba(STONE_N_DARK, 200), width=max(1, px(5)))

    # roof: shallow curved pyramid
    roof_y = ch_top - 8
    roof = [(cx - 272, roof_y), (cx - 200, roof_y - 82),
            (cx - 100, roof_y - 134), (cx, roof_y - 146),
            (cx + 100, roof_y - 134), (cx + 200, roof_y - 82),
            (cx + 272, roof_y), (cx + 206, roof_y + 30),
            (cx - 206, roof_y + 30)]
    stone_fill(roof, STONE_N_LIGHT, STONE_N_DARK)
    # finial
    draw.ellipse([(px(cx - 30), px(roof_y - 196)),
                  (px(cx + 30), px(roof_y - 136))],
                 fill=rgba(STONE_N_LIGHT, 255),
                 outline=rgba(STONE_N_DARK, 220), width=max(1, px(2)))
    draw.ellipse([(px(cx - 11), px(roof_y - 218)),
                  (px(cx + 11), px(roof_y - 194))],
                 fill=rgba(STONE_N_LIGHT, 255))

    # light spill on the ground
    img = radial_glow(img, cx, base_y - 20, 760, WARM, 0.14)

    # moss and a couple of stones at the foot
    img = moss_patch(img, cx + 260, base_y - 10, 130, MOSS_N, MOSS_N_LIGHT,
                     (34, 48, 32), seed=41)
    img = moss_patch(img, cx - 300, base_y + 20, 90, MOSS_N, MOSS_N_LIGHT,
                     (34, 48, 32), seed=43)
    for sx, sy, sr, sd in ((W * 0.30, H * 0.86, 46, 51),
                           (W * 0.37, H * 0.90, 30, 57)):
        img = draw_stone(img, sx, sy, sr, sd, STONE_N, STONE_N_LIGHT,
                         STONE_N_DARK, shadow_alpha=70)

    # pine branch silhouette from the upper left
    bpts = []
    for i in range(40):
        t = i / 39
        x = W * (-0.02 + 0.34 * t)
        y = H * (0.10 + 0.16 * (t ** 0.8)) + H * 0.03 * math.sin(t * 5)
        bpts.append((x, y))
    bidx = int(0.55 * (len(bpts) - 1))
    bx, by = bpts[bidx]
    x1, y1 = bpts[bidx + 1]
    bang = math.atan2(y1 - by, x1 - bx) - 0.85
    twig_pts = []
    for i in range(10):
        u = i / 9
        a = bang - 0.25 * u
        twig_pts.append((bx + math.cos(a) * W * 0.10 * u,
                         by + math.sin(a) * W * 0.10 * u))
    bmask = branch_mask_multi(
        [(bpts, 22, 6, 16, 190), (twig_pts, 7, 2.0, 7, 140)], seed=31)
    bmask = bmask.filter(ImageFilter.GaussianBlur(px(2.4)))
    blayer = Image.new("RGBA", (CW, CH), rgba(NIGHT_DEEP, 222))
    blayer.putalpha(bmask.point(lambda v: int(v * 0.92)))
    img = Image.alpha_composite(img, blayer)

    draw = ImageDraw.Draw(img)
    caption(draw, "KARESANSUI  /  STONE LANTERN", "DRY GARDEN  /  PLATE IV",
            PALE, WARM, alpha=170)
    img = vignette(img, 46)
    return grain(img, 5)


SHEETS = {
    "raked": raked_day,
    "shoji": shoji_day,
    "moon": raked_night,
    "lantern": lantern_night,
}


def main():
    out = Path.home() / "Pictures" / "walls" / "karesansui"
    (out / "light").mkdir(parents=True, exist_ok=True)
    (out / "dark").mkdir(parents=True, exist_ok=True)
    targets = {
        "raked": out / "light" / "01-karesansui-raked.jpg",
        "shoji": out / "light" / "02-karesansui-shoji.jpg",
        "moon": out / "dark" / "01-karesansui-moon.jpg",
        "lantern": out / "dark" / "02-karesansui-lantern.jpg",
    }
    wanted = [a for a in sys.argv[1:] if a in SHEETS] or list(SHEETS)
    for name in wanted:
        img = SHEETS[name]().convert("RGB")
        img.save(targets[name], quality=92, subsampling=1, optimize=True)
        print(targets[name])


if __name__ == "__main__":
    main()
