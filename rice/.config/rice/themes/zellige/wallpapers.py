#!/usr/bin/env python3
"""Generate original zellige wallpapers for the Zellige theme.

Four sheets: a day tile panel and an arch panel (light), a brass lantern
and a night tile panel (dark). All geometry is drawn from vectors; the
glazed colours are hand-picked, not sampled from a photograph.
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

# Sunlit plaster and glaze
PLASTER = (244, 236, 218)
PLASTER_LIGHT = (251, 246, 235)
PLASTER_DEEP = (232, 222, 200)
INK = (36, 31, 26)
EMERALD = (29, 107, 87)
EMERALD_DEEP = (22, 84, 68)
COBALT = (42, 77, 143)
COBALT_DEEP = (30, 56, 110)
TERRACOTTA = (157, 63, 38)
TERRACOTTA_LIGHT = (190, 92, 60)
SAFFRON = (201, 138, 27)
MINT = (127, 179, 160)
BRASS = (176, 138, 62)
BRASS_LIGHT = (214, 182, 112)
BRASS_DEEP = (128, 96, 40)
CREAM = (248, 242, 228)

# Night indigo and lantern light
NIGHT = (15, 20, 32)
INDIGO = (22, 30, 48)
INDIGO_DEEP = (10, 14, 22)
TEAL = (127, 214, 176)
TEAL_MID = (74, 170, 144)
TEAL_DEEP = (44, 112, 94)
SKY = (86, 126, 186)
NIGHT_TERRA = (196, 112, 92)
NIGHT_TERRA_DEEP = (130, 66, 54)
NIGHT_BRASS = (224, 184, 120)
NIGHT_BRASS_DEEP = (150, 110, 55)
PARCHMENT = (240, 229, 208)
PALE_GOLD = (255, 232, 170)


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


def grain(img, strength=6):
    noise = Image.effect_noise((CW, CH), 16).convert("L")
    alpha = noise.point(lambda v: int(abs(v - 128) * strength / 64))
    layer = Image.new("RGBA", (CW, CH), (255, 255, 255, 0))
    layer.putalpha(alpha)
    return Image.alpha_composite(img, layer)


def radial_glow(img, cx, cy, radius, color, strength):
    side = 320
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


def top_sheen(img, color=(255, 250, 238), strength=0.12):
    grad = Image.linear_gradient("L").resize((CW, CH))
    layer = Image.new("RGBA", (CW, CH), rgba(color, 0))
    layer.putalpha(grad.point(lambda v: int((255 - v) * strength)))
    return Image.alpha_composite(img, layer)


def bottom_glow(img, color, strength=0.18):
    grad = Image.linear_gradient("L").resize((CW, CH))
    layer = Image.new("RGBA", (CW, CH), rgba(color, 0))
    layer.putalpha(grad.point(lambda v: int(v * strength)))
    return Image.alpha_composite(img, layer)


# ---------------------------------------------------------------------------
# Zellige geometry


def star_verts(cx, cy, r_out, r_in, points=8, rotation=-math.pi / 2):
    verts = []
    for k in range(points * 2):
        r = r_out if k % 2 == 0 else r_in
        a = rotation + k * math.pi / points
        verts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return verts


def diamond_verts(cx, cy, r, rotation=0.0):
    verts = []
    for k in range(4):
        a = rotation + k * math.pi / 2
        verts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return verts


def expand(verts, cx, cy, distance):
    out = []
    for x, y in verts:
        dx, dy = x - cx, y - cy
        length = math.hypot(dx, dy) or 1.0
        out.append((x + dx / length * distance, y + dy / length * distance))
    return out


def poly(draw, verts, color, outline=None, width=0.0):
    pts = [(px(x), px(y)) for x, y in verts]
    if color is None or (isinstance(color, tuple) and len(color) == 4
                         and color[3] == 0):
        color = None
    draw.polygon(pts, fill=color, outline=outline,
                 width=max(1, px(width)) if outline else 0)


def draw_star(draw, cx, cy, r_out, r_in, points, rotation, fill, grout,
              grout_w):
    outer = star_verts(cx, cy, r_out + grout_w, r_in + grout_w, points,
                       rotation)
    inner = star_verts(cx, cy, r_out, r_in, points, rotation)
    poly(draw, outer, grout)
    poly(draw, inner, fill)


def draw_diamond(draw, cx, cy, r, fill, grout, grout_w, rotation=0.0):
    outer = diamond_verts(cx, cy, r + grout_w, rotation)
    inner = diamond_verts(cx, cy, r, rotation)
    poly(draw, outer, grout)
    poly(draw, inner, fill)


def tile_field(g, star_palette, cross_palette, bg, grout, seed=7,
               star_out=0.47, star_in=0.235, cross=0.19, star_points=8,
               center_color=None):
    img = Image.new("RGBA", (CW, CH), rgba(bg))
    draw = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    cols = int(W / g) + 3
    rows = int(H / g) + 3
    for j in range(-1, rows):
        for i in range(-1, cols):
            x = i * g
            y = j * g
            index = (i * 2 + j * 3 + (i * j) % 5) % len(star_palette)
            fill = shade(star_palette[index], rnd.uniform(-0.04, 0.04))
            draw_star(draw, x, y, g * star_out, g * star_in, star_points,
                      -math.pi / 2, rgba(fill), rgba(grout), g * 0.012)
            center = center_color or shade(fill, 0.20)
            draw_diamond(draw, x, y, g * 0.052, rgba(center), rgba(grout),
                         g * 0.006, rotation=math.pi / 4)
    for j in range(-1, rows):
        for i in range(-1, cols):
            x = (i + 0.5) * g
            y = (j + 0.5) * g
            index = (i * 3 + j * 2 + 1) % len(cross_palette)
            fill = shade(cross_palette[index], rnd.uniform(-0.03, 0.03))
            draw_diamond(draw, x, y, g * cross, rgba(fill), rgba(grout),
                         g * 0.010, rotation=math.pi / 4)
    return img


def medallion(draw, cx, cy, scale, outer, inner, heart, ring, grout, dark=False):
    # brass border band, then the layered rosette
    circle(draw, cx, cy, 722 * scale, rgba(ring), fill=rgba(ring))
    circle(draw, cx, cy, 700 * scale, rgba(grout), fill=rgba(grout))
    draw_star(draw, cx, cy, 658 * scale, 478 * scale, 16, -math.pi / 2,
              rgba(outer), rgba(grout), 8 * scale)
    draw_star(draw, cx, cy, 448 * scale, 258 * scale, 8, -math.pi / 2,
              rgba(inner), rgba(grout), 7 * scale)
    draw_star(draw, cx, cy, 232 * scale, 118 * scale, 8,
              -math.pi / 2 + math.pi / 8, rgba(heart), rgba(ring), 6 * scale)
    circle(draw, cx, cy, 60 * scale, rgba(ring), fill=rgba(ring))
    circle(draw, cx, cy, 26 * scale, rgba(grout), fill=rgba(grout))
    for k in range(16):
        a = -math.pi / 2 + k * math.pi / 8
        x = cx + 572 * scale * math.cos(a)
        y = cy + 572 * scale * math.sin(a)
        draw_diamond(draw, x, y, 15 * scale, rgba(ring), rgba(grout),
                     4 * scale, rotation=math.pi / 4)


def caption(draw, left, right, ink, accent, alpha=210):
    line(draw, 120, H - 128, 120, H - 104, rgba(accent, 170), 1.5)
    text(draw, 140, H - 126, left, 21, rgba(ink, alpha), spacing=5)
    text(draw, W - 140, H - 126, right, 19, rgba(ink, alpha - 30),
         anchor="rt", spacing=5)


def border(draw, outer, inner):
    rect(draw, 64, 64, W - 64, H - 64, rgba(outer, 200), 2)
    rect(draw, 78, 78, W - 78, H - 78, rgba(inner, 150), 1)


# ---------------------------------------------------------------------------
# Sheets


def light_field():
    star_palette = [COBALT, COBALT_DEEP, COBALT, EMERALD, COBALT_DEEP,
                    TERRACOTTA]
    cross_palette = [SAFFRON, CREAM, MINT, BRASS, CREAM]
    img = tile_field(258, star_palette, cross_palette, CREAM, PLASTER_LIGHT,
                     seed=11, star_out=0.47, star_in=0.235, cross=0.19,
                     center_color=SAFFRON)
    draw = ImageDraw.Draw(img)
    medallion(draw, W / 2, H / 2 + 10, 1.0, COBALT, EMERALD, TERRACOTTA,
              BRASS, CREAM)
    border(draw, BRASS, COBALT)
    caption(draw, "ZELLIGE  /  COURTYARD TILES", "FEZ  /  PLATE I", INK,
            BRASS)
    img = top_sheen(img, (255, 252, 242), 0.10)
    img = vignette(img, 28)
    return grain(img, 6)


def plaster_bg():
    img = gradient(PLASTER_LIGHT, PLASTER_DEEP).convert("RGBA")
    blobs = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blobs)
    rnd = random.Random(5)
    for _ in range(28):
        x = rnd.uniform(0, W)
        y = rnd.uniform(0, H)
        r = rnd.uniform(120, 380)
        color = PLASTER_DEEP if rnd.random() < 0.5 else PLASTER_LIGHT
        bd.ellipse([(px(x - r), px(y - r)), (px(x + r), px(y + r))],
                   fill=rgba(color, rnd.randint(10, 22)))
    blobs = blobs.filter(ImageFilter.GaussianBlur(px(90)))
    img = Image.alpha_composite(img, blobs)
    return vignette(img, 22)


def quad(p0, p1, p2, n=120):
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def arch_points(cx, base_y, width, spring_y, apex_y, n=140):
    left = quad((cx - width / 2, spring_y),
                (cx - width / 2, apex_y + (spring_y - apex_y) * 0.12),
                (cx, apex_y), n)
    right = quad((cx, apex_y),
                 (cx + width / 2, apex_y + (spring_y - apex_y) * 0.12),
                 (cx + width / 2, spring_y), n)
    return [(cx - width / 2, base_y)] + left + right + [(cx + width / 2, base_y)]


def lantern(img, cx, cy, height, body_color=BRASS, light_color=PALE_GOLD,
            shade_color=BRASS_DEEP, bright=BRASS_LIGHT, chain=True):
    draw = ImageDraw.Draw(img)
    w = height * 0.44
    top = cy - height * 0.42
    bottom = cy + height * 0.40
    # body outline: a bulged hexagon
    body = [
        (cx - w * 0.34, top),
        (cx + w * 0.34, top),
        (cx + w * 0.52, cy - height * 0.04),
        (cx + w * 0.38, bottom),
        (cx - w * 0.38, bottom),
        (cx - w * 0.52, cy - height * 0.04),
    ]
    mask = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(mask).polygon([(px(x), px(y)) for x, y in body], fill=255)
    body_grad = gradient(bright, shade_color)
    img.paste(body_grad, (0, 0), mask)

    # ribs
    for t in (-0.34, -0.17, 0.0, 0.17, 0.34):
        x_top = cx + w * t
        x_bot = cx + w * t * 0.92
        line(draw, x_top, top + height * 0.01, x_bot, bottom - height * 0.01,
             rgba(shade_color, 170), 2)
    for t in (0.16, 0.52, 0.84):
        y = top + (bottom - top) * t
        line(draw, cx - w * 0.44, y, cx + w * 0.44, y,
             rgba(shade_color, 150), 2)

    # pierced stars with a soft glow
    glow = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    cols, rows = 5, 7
    for j in range(rows):
        for i in range(cols):
            fx = (i + 0.5) / cols - 0.5
            fy = (j + 0.5) / rows
            x = cx + fx * w * 0.72
            y = top + fy * (bottom - top)
            r = height * 0.030 * (0.85 + 0.3 * math.sin(i * 2.1 + j))
            draw_star(gd, x, y, r, r * 0.44, 8, -math.pi / 2,
                      rgba(light_color, 210), rgba(shade_color, 180), 1)
    glow = glow.filter(ImageFilter.GaussianBlur(px(7)))
    img = Image.alpha_composite(img, glow)
    draw = ImageDraw.Draw(img)
    for j in range(rows):
        for i in range(cols):
            fx = (i + 0.5) / cols - 0.5
            fy = (j + 0.5) / rows
            x = cx + fx * w * 0.72
            y = top + fy * (bottom - top)
            r = height * 0.030 * (0.85 + 0.3 * math.sin(i * 2.1 + j))
            draw_star(draw, x, y, r, r * 0.44, 8, -math.pi / 2,
                      rgba(light_color, 235), rgba(shade_color, 200), 0.8)

    # outline
    poly(draw, body, (0, 0, 0, 0), rgba(bright, 230), 4)
    # top cap
    cap = [
        (cx - w * 0.40, top),
        (cx + w * 0.40, top),
        (cx + w * 0.28, top - height * 0.07),
        (cx - w * 0.28, top - height * 0.07),
    ]
    poly(draw, cap, rgba(shade_color), rgba(bright, 220), 3)
    line(draw, cx - w * 0.28, top - height * 0.07, cx + w * 0.28,
         top - height * 0.07, rgba(bright, 220), 3)
    # base
    base = [
        (cx - w * 0.38, bottom),
        (cx + w * 0.38, bottom),
        (cx + w * 0.27, bottom + height * 0.055),
        (cx - w * 0.27, bottom + height * 0.055),
    ]
    poly(draw, base, rgba(shade_color), rgba(bright, 220), 3)
    # finials
    circle(draw, cx, top - height * 0.075, height * 0.026, rgba(bright, 230),
           width=2, fill=rgba(shade_color))
    circle(draw, cx, bottom + height * 0.068, height * 0.022, rgba(bright, 230),
           width=2, fill=rgba(shade_color))
    if chain:
        y = top - height * 0.075
        while y > -height * 0.1:
            circle(draw, cx, y, height * 0.011, rgba(bright, 190), width=1)
            y -= height * 0.032
    return img


def light_arch():
    img = plaster_bg()
    star_palette = [COBALT, EMERALD, COBALT_DEEP, TERRACOTTA, COBALT,
                    EMERALD_DEEP]
    cross_palette = [CREAM, SAFFRON, MINT, CREAM, BRASS]
    tiles = tile_field(156, star_palette, cross_palette, CREAM, PLASTER_LIGHT,
                       seed=23, star_out=0.47, star_in=0.235, cross=0.19,
                       center_color=SAFFRON)
    cx, width = W / 2, W * 0.46
    spring_y, base_y, apex_y = H * 0.44, H - 250, H * 0.13
    pts = arch_points(cx, base_y, width, spring_y, apex_y)

    # cast shadow onto the plaster so the niche sits in the wall
    sm = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(sm).polygon([(px(x), px(y + 30)) for x, y in pts],
                               fill=255)
    sm = sm.filter(ImageFilter.GaussianBlur(px(24)))
    shadow = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    shadow.putalpha(sm.point(lambda v: int(v * 0.38)))
    img = Image.alpha_composite(img, shadow)

    mask = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(mask).polygon([(px(x), px(y)) for x, y in pts], fill=255)
    img = Image.composite(tiles, img, mask)

    draw = ImageDraw.Draw(img)
    # double arch frame
    poly(draw, pts, (0, 0, 0, 0), rgba(BRASS, 235), 5)
    inner = arch_points(cx, base_y - 18, width - 30, spring_y, apex_y + 12)
    poly(draw, inner, (0, 0, 0, 0), rgba(COBALT, 210), 3)
    inner2 = arch_points(cx, base_y - 30, width - 48, spring_y,
                         apex_y + 24)
    poly(draw, inner2, (0, 0, 0, 0), rgba(CREAM, 220), 2)

    # tiled spring band
    band_top, band_bottom = spring_y - 26, spring_y + 26
    fill_rect(draw, 0, band_top, W, band_bottom, rgba(COBALT, 210))
    for i in range(-1, int(W / 70) + 2):
        draw_diamond(draw, i * 70, (band_top + band_bottom) / 2, 24,
                     rgba(SAFFRON), rgba(COBALT_DEEP), 2, rotation=math.pi / 4)
    line(draw, 0, band_top, W, band_top, rgba(BRASS, 220), 2)
    line(draw, 0, band_bottom, W, band_bottom, rgba(BRASS, 220), 2)

    # hanging lantern in the arch
    img = lantern(img, cx, H * 0.40, H * 0.22, body_color=BRASS,
                  light_color=(255, 226, 150), shade_color=BRASS_DEEP,
                  bright=BRASS_LIGHT, chain=True)
    draw = ImageDraw.Draw(img)
    caption(draw, "ZELLIGE  /  RIAD ARCH", "FEZ  /  PLATE II", INK,
            BRASS)
    img = top_sheen(img, (255, 252, 244), 0.08)
    img = vignette(img, 30)
    return grain(img, 6)


def dark_field():
    img = tile_field(258, [SKY, TEAL_DEEP, SKY, TEAL_MID, SKY, NIGHT_TERRA],
                     [NIGHT_BRASS_DEEP, TEAL_DEEP, (56, 80, 110),
                      NIGHT_BRASS],
                     NIGHT, INDIGO_DEEP, seed=31, star_out=0.47,
                     star_in=0.235, cross=0.19, center_color=NIGHT_BRASS)
    img = radial_glow(img, W / 2, H / 2, 1150, NIGHT_BRASS, 0.22)
    draw = ImageDraw.Draw(img)
    medallion(draw, W / 2, H / 2 + 10, 1.0, SKY, TEAL, NIGHT_TERRA,
              NIGHT_BRASS, NIGHT)
    border(draw, NIGHT_BRASS, TEAL_DEEP)
    caption(draw, "ZELLIGE  /  NIGHT TILES", "FEZ  /  PLATE IV", PARCHMENT,
            NIGHT_BRASS)
    img = radial_glow(img, W / 2, H * 0.5, 900, NIGHT_BRASS, 0.10)
    img = bottom_glow(img, NIGHT_BRASS, 0.10)
    img = vignette(img, 34)
    return grain(img, 6)


def dark_lantern():
    img = gradient(NIGHT, INDIGO_DEEP).convert("RGBA")
    faint = tile_field(300, [INDIGO, (24, 34, 52), (28, 36, 56)],
                       [INDIGO_DEEP, (18, 26, 40), INDIGO],
                       NIGHT, INDIGO_DEEP, seed=41, star_out=0.47,
                       star_in=0.235, cross=0.19)
    img = Image.blend(img, faint, 0.32)
    img = radial_glow(img, W / 2, H * 0.47, 1250, NIGHT_BRASS, 0.34)
    img = radial_glow(img, W / 2, H * 0.47, 700, PALE_GOLD, 0.30)
    img = lantern(img, W / 2, H * 0.47, H * 0.66, body_color=BRASS,
                  light_color=PALE_GOLD, shade_color=BRASS_DEEP,
                  bright=BRASS_LIGHT, chain=True)
    draw = ImageDraw.Draw(img)
    # drifting sparks
    rnd = random.Random(9)
    for _ in range(90):
        x = W / 2 + rnd.uniform(-W * 0.42, W * 0.42)
        y = rnd.uniform(H * 0.12, H * 0.9)
        r = rnd.uniform(1.0, 3.4)
        circle(draw, x, y, r, rgba(PALE_GOLD, rnd.randint(50, 150)),
               fill=rgba(PALE_GOLD, rnd.randint(40, 120)))
    # wordmark
    text(draw, W / 2, H - 236, "ZELLIGE", 76, rgba(PARCHMENT, 235),
         anchor="mt", style="bold", spacing=16)
    text(draw, W / 2, H - 142, "BRASS  &  GLAZE", 22,
         rgba(NIGHT_BRASS, 210), anchor="mt", spacing=9)
    line(draw, W / 2 - 150, H - 172, W / 2 + 150, H - 172,
         rgba(NIGHT_BRASS, 150), 1.5)
    text(draw, W - 140, H - 112, "FEZ  /  PLATE III", 19,
         rgba(PARCHMENT, 170), anchor="rt", spacing=5)
    img = bottom_glow(img, NIGHT_BRASS, 0.10)
    img = vignette(img, 40)
    return grain(img, 6)


SHEETS = {
    "field": light_field,
    "arch": light_arch,
    "night": dark_field,
    "lantern": dark_lantern,
}


def main():
    out = Path.home() / "Pictures" / "walls" / "zellige"
    (out / "light").mkdir(parents=True, exist_ok=True)
    (out / "dark").mkdir(parents=True, exist_ok=True)
    targets = {
        "field": out / "light" / "01-zellige-tiles.jpg",
        "arch": out / "light" / "02-zellige-arch.jpg",
        "lantern": out / "dark" / "01-zellige-lantern.jpg",
        "night": out / "dark" / "02-zellige-night.jpg",
    }
    wanted = [a for a in sys.argv[1:] if a in SHEETS] or list(SHEETS)
    for name in wanted:
        img = SHEETS[name]().convert("RGB")
        img.save(targets[name], quality=92, subsampling=1, optimize=True)
        print(targets[name])


if __name__ == "__main__":
    main()
