#!/usr/bin/env python3
"""Generate original high-alpine wallpapers for the Alpenglow theme.

Four sheets: a granite ridgeline at dawn and a glacier-ice study (light),
a moonlit ridgeline and aurora ribbons over a dark ridge (dark). Everything
is drawn from vectors, fractal ridgelines and hand-picked pigments; nothing
is sampled from a photograph.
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

# Dawn: glacier sky, rose-gold light, granite, snow, pine
SKY_TOP = (108, 142, 170)
SKY_MID = (186, 199, 205)
SKY_LOW = (244, 226, 212)
SUN = (255, 234, 208)
SUN_CORE = (255, 249, 240)
FAR_ROCK = (168, 184, 194)
FAR_LIGHT = (198, 209, 214)
FAR_DARK = (146, 164, 176)
MID_ROCK = (110, 130, 146)
MID_LIGHT = (140, 158, 172)
MID_DARK = (78, 94, 110)
NEAR_ROCK = (62, 76, 90)
NEAR_LIGHT = (88, 104, 118)
NEAR_DARK = (36, 46, 58)
SNOW = (250, 250, 248)
SNOW_SHADE = (210, 219, 226)
MIST = (236, 238, 238)
PINE = (38, 56, 48)
PINE_DARK = (26, 40, 34)

# Ice study
ICE_SKY = (225, 237, 243)
ICE_DEEP = (150, 190, 212)
ICE_BANDS = [
    (238, 246, 250),
    (222, 238, 246),
    (204, 228, 240),
    (184, 214, 232),
    (166, 201, 224),
    (148, 187, 214),
    (176, 210, 230),
    (210, 232, 243),
]
CREVASSE = (46, 82, 110)
CREVASSE_LIGHT = (232, 244, 250)
MELT = (196, 226, 238)

# Night: deep alpine sky, moonlit snow, aurora
NSKY_TOP = (7, 12, 23)
NSKY_LOW = (23, 35, 54)
MOON = (236, 241, 247)
MOON_GLOW = (170, 200, 230)
NFAR = (38, 52, 72)
NFAR_LIGHT = (58, 74, 96)
NFAR_DARK = (28, 40, 58)
NMID = (24, 35, 50)
NMID_LIGHT = (40, 54, 74)
NMID_DARK = (16, 24, 36)
NNEAR = (11, 17, 27)
NNEAR_LIGHT = (22, 31, 45)
NNEAR_DARK = (6, 10, 17)
NSNOW = (198, 216, 232)
NSNOW_SHADE = (120, 144, 170)
AURORA_GREEN = (116, 232, 178)
AURORA_TEAL = (86, 202, 214)
AURORA_ROSE = (218, 148, 170)
AURORA_VIOLET = (146, 138, 212)
PALE = (236, 242, 248)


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


def line(draw, x1, y1, x2, y2, color, width=1.0):
    draw.line([(px(x1), px(y1)), (px(x2), px(y2))], fill=color,
              width=max(1, px(width)))


def caption(draw, left, right, ink, accent, alpha=180):
    line(draw, 120, H - 128, 120, H - 104, rgba(accent, 150), 1.5)
    text(draw, 140, H - 126, left, 20, rgba(ink, alpha), spacing=5)
    text(draw, W - 140, H - 126, right, 18, rgba(ink, alpha - 30),
         anchor="rt", spacing=5)


def border(draw, color):
    draw.rectangle([(px(64), px(64)), (px(W - 64), px(H - 64))],
                   outline=rgba(color, 110), width=max(1, px(1.5)))


# ---------------------------------------------------------------------------
# Ridgelines


def ridge_profile(seed, n=1025):
    """A fractal ridgeline from midpoint displacement, normalised to 0..1."""
    rnd = random.Random(seed)
    vals = [0.0] * n
    vals[0] = rnd.uniform(-0.4, 0.4)
    vals[-1] = rnd.uniform(-0.4, 0.4)
    step = n - 1
    scale = 1.0
    while step > 1:
        half = step // 2
        for i in range(half, n - 1, step):
            vals[i] = ((vals[i - half] + vals[i + half]) / 2
                       + rnd.uniform(-1.0, 1.0) * scale)
        step = half
        scale *= 0.58
    lo, hi = min(vals), max(vals)
    span = max(1e-6, hi - lo)
    return [(k / (n - 1), ((v - lo) / span) ** 1.30)
            for k, v in enumerate(vals)]


def _ridge_pts(profile, base, amp):
    return [(x * W, base - amp * v) for x, v in profile]


def _mask_from_pts(pts):
    mask = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(mask).polygon([(px(x), px(y)) for x, y in pts]
                                 + [(CW, CH), (0, CH)], fill=255)
    return mask


def speckle(img, mask, light, dark, count, seed, rmin=1.0, rmax=3.2,
            amin=30, amax=90):
    layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    rnd = random.Random(seed)
    for _ in range(count):
        x = rnd.uniform(0, W)
        y = rnd.uniform(0, H)
        r = rnd.uniform(rmin, rmax)
        tone = light if rnd.random() < 0.5 else dark
        draw.ellipse([(px(x - r), px(y - r)), (px(x + r), px(y + r))],
                     fill=rgba(tone, rnd.randint(amin, amax)))
    alpha = ImageChops.multiply(layer.getchannel("A"),
                                mask.point(lambda v: int(v * 0.9)))
    layer.putalpha(alpha)
    return Image.alpha_composite(img, layer)


def snow_cap(img, mask, profile, base, amp, snowline, snow, snow_shade,
             seed, strength=1.0, gullies=0):
    """Lay snow along the crest with variable depth, clipped to the ridge."""
    top_pts = []
    bottom_pts = []
    for x, v in profile:
        top_y = base - amp * v
        high = max(0.0, v - 0.42)
        depth = 0.012 + 0.55 * (high ** 1.5)
        wobble = (0.06 * math.sin(x * math.tau * 6.0 + seed)
                  + 0.035 * math.sin(x * math.tau * 15.0 + seed * 2))
        depth = max(0.008, depth * (1.0 + wobble))
        top_pts.append((px(x * W), px(top_y)))
        bottom_pts.append((px(x * W), px(top_y + amp * depth)))
    poly = top_pts + bottom_pts[::-1]
    region = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(region).polygon(poly, fill=255)
    cap = ImageChops.multiply(mask, region)
    cap = cap.point(lambda v: int(v * strength))
    body = area_gradient(snow, snow_shade, base - amp * 1.02,
                         base - amp * 0.78)
    img.paste(body, (0, 0), cap)
    if gullies:
        layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        gd = ImageDraw.Draw(layer)
        rnd = random.Random(seed + 7)
        for _ in range(gullies):
            u = rnd.uniform(0.03, 0.97)
            idx = int(u * (len(profile) - 1))
            x0 = profile[idx][0] * W
            v = profile[idx][1]
            top = base - amp * v + 8
            length = amp * rnd.uniform(0.06, 0.20) * (0.4 + v)
            x1 = x0 + rnd.uniform(-46, 46)
            gd.line([(px(x0), px(top)), (px(x1), px(top + length))],
                    fill=rgba(snow, rnd.randint(60, 120)),
                    width=max(1, px(rnd.uniform(2, 5))))
        alpha = ImageChops.multiply(layer.getchannel("A"), mask)
        layer.putalpha(alpha)
        img = Image.alpha_composite(img, layer)
    return img


def crest_light(img, pts, color, width=2.0, alpha=95):
    draw = ImageDraw.Draw(img)
    draw.line([(px(x), px(y)) for x, y in pts], fill=rgba(color, alpha),
              width=max(1, px(width)))
    offset = [(x, y + 2.4) for x, y in pts]
    draw.line([(px(x), px(y)) for x, y in offset],
              fill=rgba(color, int(alpha * 0.35)), width=max(1, px(1.2)))
    return img


def ridge_layer(img, base, amp, seed, top, bottom, crest, snow=None,
                snow_shade=SNOW_SHADE, snowline=None, texture=0.0,
                gullies=0):
    profile = ridge_profile(seed)
    pts = _ridge_pts(profile, base, amp)
    mask = _mask_from_pts(pts)
    body = area_gradient(top, bottom, base - amp * 1.05, base + amp * 0.75)
    img.paste(body, (0, 0), mask)
    if snow is not None and snowline is not None:
        img = snow_cap(img, mask, profile, base, amp, snowline, snow,
                       snow_shade, seed, gullies=gullies)
    if texture:
        img = speckle(img, mask, shade(top, 0.22), shade(bottom, -0.18),
                      int(texture), seed + 3)
    if crest is not None:
        img = crest_light(img, pts, crest)
    return img


def pines(img, base_y, count, height, seed, color, alpha=255, spread=0.5):
    """A cluster of conifers along a low foreground ridge."""
    draw = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    for _ in range(count):
        x = W * (0.5 - spread / 2 + rnd.random() * spread)
        if rnd.random() < 0.45:
            continue
        h = height * rnd.uniform(0.55, 1.15)
        w = h * rnd.uniform(0.16, 0.24)
        y = base_y + rnd.uniform(-8, 22)
        tiers = rnd.randint(4, 7)
        for i in range(tiers):
            t = i / max(1, tiers - 1)
            tier_w = w * (1.0 - 0.78 * t)
            tier_y = y - h * (0.18 + 0.82 * t)
            tier_h = h * 0.26
            draw.polygon([(px(x - tier_w), px(tier_y)),
                          (px(x + tier_w), px(tier_y)),
                          (px(x), px(tier_y - tier_h))],
                         fill=rgba(color, alpha))
        draw.rectangle([(px(x - w * 0.06), px(y - h * 0.05)),
                        (px(x + w * 0.06), px(y + h * 0.12))],
                       fill=rgba(color, alpha))
    return img


def lowres_mask(paint, scale=8, blur=7):
    w, h = CW // scale, CH // scale
    mask = Image.new("L", (w, h), 0)
    paint(ImageDraw.Draw(mask), w, h)
    mask = mask.filter(ImageFilter.GaussianBlur(blur))
    return mask.resize((CW, CH), Image.BICUBIC)


def cirrus(img, seed=2, color=(255, 251, 246), strength=46):
    def paint(d, w, h):
        rnd = random.Random(seed)
        for _ in range(11):
            cx = rnd.uniform(0, w)
            cy = rnd.uniform(0.07, 0.30) * h
            ww = rnd.uniform(0.10, 0.26) * w
            hh = rnd.uniform(0.003, 0.010) * h
            d.ellipse([(cx - ww, cy - hh), (cx + ww, cy + hh)],
                      fill=rnd.randint(40, 90))
            d.ellipse([(cx - ww * 0.6, cy - hh * 2.2),
                       (cx + ww * 0.7, cy + hh * 0.4)],
                      fill=rnd.randint(18, 44))
    mask = lowres_mask(paint, scale=8, blur=9)
    layer = Image.new("RGBA", (CW, CH), rgba(color, 0))
    layer.putalpha(mask.point(lambda v: int(v * strength / 255)))
    return Image.alpha_composite(img, layer)


def mist_band(img, y, thickness, seed, color=MIST, strength=90):
    def paint(d, w, h):
        rnd = random.Random(seed)
        for _ in range(7):
            cy = y / H * h + rnd.uniform(-thickness, thickness) / H * h
            hh = thickness / H * h * rnd.uniform(0.5, 1.2)
            ww = w * rnd.uniform(0.5, 1.2)
            cx = w * rnd.uniform(0.05, 0.95)
            d.ellipse([(cx - ww, cy - hh), (cx + ww, cy + hh)],
                      fill=rnd.randint(60, 130))
    mask = lowres_mask(paint, scale=10, blur=12)
    layer = Image.new("RGBA", (CW, CH), rgba(color, 0))
    layer.putalpha(mask.point(lambda v: int(v * strength / 255)))
    return Image.alpha_composite(img, layer)


# ---------------------------------------------------------------------------
# Dawn ridge


def dawn_ridge():
    img = gradient(SKY_TOP, SKY_MID).convert("RGBA")
    # warm lower sky
    low = gradient(SKY_MID, SKY_LOW).convert("RGBA")
    blend = Image.new("L", (1, CH))
    for y in range(CH):
        t = max(0.0, min(1.0, (y / S - H * 0.22) / (H * 0.52)))
        blend.putpixel((0, y), int(255 * (t * t * (3 - 2 * t))))
    img = Image.composite(low, img, blend.resize((CW, CH)))

    img = radial_glow(img, W * 0.63, H * 0.60, 2000, SUN, 0.36)
    img = radial_glow(img, W * 0.63, H * 0.61, 700, SUN_CORE, 0.46)
    img = cirrus(img, seed=4)

    # far ridges, hazed into the sky
    img = ridge_layer(img, H * 0.735, H * 0.30, 21,
                      FAR_LIGHT, FAR_DARK, shade(FAR_LIGHT, 0.18),
                      snow=(246, 247, 247), snow_shade=(198, 208, 214),
                      snowline=0.74, texture=240)
    img = mist_band(img, H * 0.735, 70, 3, strength=120)
    img = ridge_layer(img, H * 0.80, H * 0.27, 33,
                      MID_LIGHT, MID_DARK, shade(MID_LIGHT, 0.20),
                      snow=(248, 249, 248), snow_shade=(206, 214, 220),
                      snowline=0.70, texture=420, gullies=16)
    img = mist_band(img, H * 0.815, 56, 5, strength=100)

    # a lake of cloud in the valley
    img = mist_band(img, H * 0.88, 48, 7, color=(244, 240, 236), strength=80)
    img = mist_band(img, H * 0.70, 34, 8, color=(250, 231, 214), strength=54)

    # near granite wall
    img = ridge_layer(img, H * 0.985, H * 0.34, 47,
                      NEAR_LIGHT, NEAR_DARK, shade(NEAR_LIGHT, 0.26),
                      snow=(251, 251, 249), snow_shade=(212, 220, 226),
                      snowline=0.72, texture=900, gullies=34)

    # rose light rakes the near crest
    img = radial_glow(img, W * 0.62, H * 0.66, 1700, (255, 224, 204), 0.12)

    # foreground pines on a dark shoulder
    shoulder = Image.new("L", (CW, CH), 0)
    sd = ImageDraw.Draw(shoulder)
    sd.polygon([(0, px(H * 0.955)), (px(W * 0.30), px(H * 0.915)),
                (px(W * 0.62), px(H * 0.965)), (CW, px(H * 0.93)),
                (CW, CH), (0, CH)], fill=255)
    body = area_gradient(PINE, PINE_DARK, H * 0.90, H)
    img.paste(body, (0, 0), shoulder)
    img = pines(img, H * 0.935, 26, H * 0.10, 12, PINE_DARK, spread=0.66)
    img = pines(img, H * 0.975, 18, H * 0.13, 18, (18, 30, 26), spread=0.9)

    draw = ImageDraw.Draw(img)
    caption(draw, "ALPENGLOW  /  FIRST LIGHT", "HIGH ALPINE  /  PLATE I",
            (44, 54, 62), (120, 140, 152))
    border(draw, (196, 204, 208))
    img = vignette(img, 30)
    return grain(img, 5)


# ---------------------------------------------------------------------------
# Glacier ice


def flow_y(x, y0, slope, amp, freq, phase):
    return (y0 + slope * (x / W - 0.5)
            + amp * math.sin(x / W * math.tau * freq + phase))


def ice_drift(img, cx, cy, rx, ry, seed=0, alpha=95):
    rnd = random.Random(seed)
    mask = Image.new("L", (CW, CH), 0)
    md = ImageDraw.Draw(mask)
    for _ in range(16):
        a = rnd.uniform(0, math.tau)
        d = rnd.uniform(0, 0.5)
        rr = rnd.uniform(0.3, 0.6)
        x = cx + d * rx * math.cos(a)
        y = cy + d * ry * math.sin(a)
        md.ellipse([(px(x - rx * rr), px(y - ry * rr)),
                    (px(x + rx * rr), px(y + ry * rr))],
                   fill=rnd.randint(60, 130))
    mask = mask.filter(ImageFilter.GaussianBlur(px(26)))
    layer = Image.new("RGBA", (CW, CH), rgba((252, 253, 255), 0))
    layer.putalpha(mask.point(lambda v: int(v * alpha / 255)))
    return Image.alpha_composite(img, layer)


def crevasse_pts(x0, y0, angle, length, steps, seed):
    rnd = random.Random(seed)
    pts = [(x0, y0)]
    x, y, a = x0, y0, angle
    for _ in range(steps):
        a += rnd.uniform(-0.24, 0.24)
        x += math.cos(a) * length / steps
        y += math.sin(a) * length / steps
        pts.append((x, y))
    return pts


def draw_crevasse(img, pts, width, seed=0, rim=CREVASSE_LIGHT,
                  dark=CREVASSE):
    shadow = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).line(
        [(px(x), px(y)) for x, y in pts],
        fill=rgba((18, 44, 64), 120), width=max(1, px(width * 3.4)))
    shadow = shadow.filter(ImageFilter.GaussianBlur(px(width * 1.1)))
    img = Image.alpha_composite(img, shadow)

    body = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    n = len(pts) - 1
    for i in range(n):
        t = (i + 0.5) / n
        bulge = (1.0 + 1.1 * math.exp(-(((t - 0.52) / 0.11) ** 2))
                 + 0.55 * math.exp(-(((t - 0.80) / 0.08) ** 2)))
        taper = 0.30 + 0.70 * math.sin(math.pi * t) ** 0.45
        bd.line([(px(pts[i][0]), px(pts[i][1])),
                 (px(pts[i + 1][0]), px(pts[i + 1][1]))],
                fill=rgba(dark, 236),
                width=max(1, px(width * taper * bulge)))
    bd.line([(px(x), px(y)) for x, y in pts],
            fill=rgba(shade(dark, 0.10), 150),
            width=max(1, px(width * 0.34)))
    img = Image.alpha_composite(img, body)

    # sunlit lip on the upper side of the fracture, fading at the tips
    lip = []
    for i, (x, y) in enumerate(pts):
        j = min(len(pts) - 1, i + 1)
        dx, dy = pts[j][0] - x, pts[j][1] - y
        d = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / d, dx / d
        if ny > 0:
            nx, ny = -nx, -ny
        lip.append((x + nx * width * 1.05, y + ny * width * 1.05))
    rim_layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rim_layer)
    for i in range(n):
        t = (i + 0.5) / n
        if t < 0.10 or t > 0.88:
            continue
        rd.line([(px(lip[i][0]), px(lip[i][1])),
                 (px(lip[i + 1][0]), px(lip[i + 1][1]))],
                fill=rgba(rim, int(170 * math.sin(math.pi * t))),
                width=max(1, px(1.8)))
    img = Image.alpha_composite(img, rim_layer)

    # small cross-fractures along the wall
    rnd = random.Random(seed + 5)
    ticks = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    td = ImageDraw.Draw(ticks)
    for i in range(2, len(pts) - 2, 3):
        if rnd.random() < 0.45:
            continue
        x, y = pts[i]
        j = min(len(pts) - 1, i + 1)
        dx, dy = pts[j][0] - x, pts[j][1] - y
        d = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / d, dx / d
        ln = width * rnd.uniform(1.2, 2.6)
        sgn = 1 if rnd.random() < 0.5 else -1
        td.line([(px(x), px(y)),
                 (px(x + nx * ln * sgn), px(y + ny * ln * sgn))],
                fill=rgba(dark, 150), width=max(1, px(1.4)))
    img = Image.alpha_composite(img, ticks)
    return img


def glacier_sheet():
    img = gradient(ICE_SKY, ICE_DEEP).convert("RGBA")
    img = mottle(img, (244, 250, 252), (176, 210, 228), seed=4, count=24,
                 blur=90, low=10, high=22)

    # flowing strata
    rnd = random.Random(8)
    n_bands = 34
    phase = rnd.uniform(0, math.tau)
    freq = 1.35
    amp = H * 0.035
    slope = H * 0.30
    top0 = -H * 0.10
    step = H * 1.24 / n_bands
    for i in range(n_bands):
        y_top = top0 + i * step
        wob = rnd.uniform(-0.16, 0.16) * step
        phase_i = phase + rnd.uniform(-0.35, 0.35)
        upper = []
        for k in range(41):
            x = k / 40 * W
            upper.append((x, flow_y(x, y_top + wob, slope, amp, freq,
                                    phase_i)))
        lower = [(x, flow_y(x, y_top + step + wob * 0.4, slope, amp,
                            freq, phase_i)) for x, _ in upper]
        color = ICE_BANDS[i % len(ICE_BANDS)]
        alpha = rnd.randint(120, 210)
        ImageDraw.Draw(img).polygon(
            [(px(x), px(y)) for x, y in upper]
            + [(px(x), px(y)) for x, y in reversed(lower)],
            fill=rgba(color, alpha))
        # seam shadow and lit edge
        draw = ImageDraw.Draw(img)
        draw.line([(px(x), px(y)) for x, y in upper],
                  fill=rgba(shade(color, -0.22), 70), width=max(1, px(1.6)))
        lit = [(x, y + 3.0) for x, y in upper]
        draw.line([(px(x), px(y)) for x, y in lit],
                  fill=rgba(shade(color, 0.35), 50), width=max(1, px(1.2)))

    # deep crevasse field
    for cx, cy, ang, ln, w, sd in (
        (W * 0.16, H * 0.30, 1.18, H * 0.62, 7, 101),
        (W * 0.42, H * 0.10, 1.34, H * 0.70, 9, 103),
        (W * 0.66, H * 0.46, 1.05, H * 0.55, 6, 107),
        (W * 0.84, H * 0.22, 1.42, H * 0.66, 8, 109),
        (W * 0.30, H * 0.70, 0.92, H * 0.46, 5, 113),
    ):
        pts = crevasse_pts(cx, cy, ang, ln, 22, sd)
        img = draw_crevasse(img, pts, w, seed=sd)
        for frac, off in ((0.36, -0.95), (0.64, 0.85)):
            if (sd + int(frac * 100)) % 2:
                continue
            bx, by = pts[int(frac * (len(pts) - 1))]
            bpts = crevasse_pts(bx, by, ang + off, ln * 0.34, 9, sd + 7)
            img = draw_crevasse(img, bpts, max(1.6, w * 0.55), seed=sd + 7)

    # wind-blown snow patches
    img = ice_drift(img, W * 0.21, H * 0.57, 430, 150, seed=211)
    img = ice_drift(img, W * 0.73, H * 0.73, 390, 140, seed=213)
    img = ice_drift(img, W * 0.55, H * 0.30, 300, 110, seed=217)

    # a meltwater channel
    draw = ImageDraw.Draw(img)
    ch = []
    for k in range(80):
        t = k / 79
        x = W * (0.06 + 0.88 * t)
        y = H * (0.94 - 0.10 * math.sin(t * 3.1) - 0.03 * math.sin(t * 9))
        ch.append((x, y))
    draw.line([(px(x), px(y)) for x, y in ch],
              fill=rgba(MELT, 150), width=max(1, px(10)))
    draw.line([(px(x), px(y)) for x, y in ch],
              fill=rgba((240, 250, 253), 170), width=max(1, px(3)))

    # bubbles and crystal speckle
    def bubble_mask(d, w, h):
        rnd = random.Random(19)
        for _ in range(340):
            x = rnd.uniform(0, w)
            y = rnd.uniform(0, h)
            r = rnd.uniform(0.5, 2.4) / 8 * 8
            d.ellipse([(x - r, y - r), (x + r, y + r)],
                      fill=rnd.randint(40, 120))
    mask = lowres_mask(bubble_mask, scale=8, blur=3)
    layer = Image.new("RGBA", (CW, CH), rgba((250, 253, 255), 0))
    layer.putalpha(mask)
    img = Image.alpha_composite(img, layer)

    # low cold sun and haze
    img = radial_glow(img, W * 0.80, H * 0.14, 1600, (255, 252, 244), 0.22)
    img = mist_band(img, H * 0.52, 30, 23, color=(236, 246, 250), strength=40)

    draw = ImageDraw.Draw(img)
    caption(draw, "ALPENGLOW  /  GLACIER ICE", "HIGH ALPINE  /  PLATE II",
            (34, 62, 82), (86, 120, 142))
    border(draw, (150, 186, 204))
    img = vignette(img, 26)
    return grain(img, 5)


# ---------------------------------------------------------------------------
# Night ridge


def stars(img, count, seed, max_y, alpha=200):
    draw = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    for _ in range(count):
        x = rnd.uniform(0, W)
        y = rnd.uniform(0, max_y)
        r = rnd.uniform(0.7, 2.3)
        a = rnd.randint(30, alpha) * (1.0 - 0.5 * y / max_y)
        draw.ellipse([(px(x - r), px(y - r)), (px(x + r), px(y + r))],
                     fill=rgba((226, 236, 248), int(a)))
        if rnd.random() < 0.05:
            draw.line([(px(x - r * 4), px(y)), (px(x + r * 4), px(y))],
                      fill=rgba((220, 232, 246), int(a * 0.6)),
                      width=max(1, px(0.8)))
            draw.line([(px(x), px(y - r * 4)), (px(x), px(y + r * 4))],
                      fill=rgba((220, 232, 246), int(a * 0.6)),
                      width=max(1, px(0.8)))
    return img


def moon(img, cx, cy, r):
    img = radial_glow(img, cx, cy, r * 7.0, MOON_GLOW, 0.16)
    img = radial_glow(img, cx, cy, r * 2.6, MOON, 0.18)
    draw = ImageDraw.Draw(img)
    draw.ellipse([(px(cx - r), px(cy - r)), (px(cx + r), px(cy + r))],
                 fill=rgba(MOON, 245))
    rnd = random.Random(5)
    for _ in range(14):
        a = rnd.uniform(0, math.tau)
        d = r * rnd.uniform(0, 0.66)
        rr = r * rnd.uniform(0.06, 0.19)
        mx = cx + d * math.cos(a)
        my = cy + d * math.sin(a)
        draw.ellipse([(px(mx - rr), px(my - rr)), (px(mx + rr), px(my + rr))],
                     fill=rgba((214, 222, 232), rnd.randint(30, 70)))
    return img


def moon_ridge():
    img = gradient(NSKY_TOP, NSKY_LOW).convert("RGBA")
    img = mottle(img, (40, 58, 86), (8, 14, 26), seed=6, count=22,
                 blur=100, low=6, high=16)
    img = stars(img, 620, 31, H * 0.78)
    img = moon(img, W * 0.76, H * 0.19, 108)

    img = ridge_layer(img, H * 0.74, H * 0.30, 61,
                      NFAR_LIGHT, NFAR_DARK, shade(NFAR_LIGHT, 0.10),
                      snow=NSNOW, snow_shade=NSNOW_SHADE, snowline=0.66,
                      texture=260)
    img = mist_band(img, H * 0.755, 74, 9, color=(90, 112, 140),
                    strength=80)

    img = ridge_layer(img, H * 0.82, H * 0.29, 63,
                      NMID_LIGHT, NMID_DARK, shade(NMID_LIGHT, 0.14),
                      snow=NSNOW, snow_shade=NSNOW_SHADE, snowline=0.62,
                      texture=420, gullies=22)
    img = mist_band(img, H * 0.85, 46, 11, color=(74, 96, 124),
                    strength=64)

    img = ridge_layer(img, H * 0.99, H * 0.33, 67,
                      NNEAR_LIGHT, NNEAR_DARK, shade(NNEAR_LIGHT, 0.20),
                      snow=(206, 222, 236), snow_shade=(110, 136, 162),
                      snowline=0.60, texture=880, gullies=40)

    # moonlight rakes the near snow
    img = radial_glow(img, W * 0.74, H * 0.30, 2200, MOON_GLOW, 0.10)

    shoulder = Image.new("L", (CW, CH), 0)
    sd = ImageDraw.Draw(shoulder)
    sd.polygon([(0, px(H * 0.965)), (px(W * 0.34), px(H * 0.925)),
                (px(W * 0.68), px(H * 0.975)), (CW, px(H * 0.94)),
                (CW, CH), (0, CH)], fill=255)
    body = area_gradient((10, 20, 30), (4, 8, 14), H * 0.91, H)
    img.paste(body, (0, 0), shoulder)
    img = pines(img, H * 0.95, 24, H * 0.10, 14, (4, 9, 14), spread=0.7)
    img = pines(img, H * 0.985, 16, H * 0.13, 22, (2, 6, 10), spread=0.92)

    draw = ImageDraw.Draw(img)
    caption(draw, "ALPENGLOW  /  MOONRISE", "HIGH ALPINE  /  PLATE III",
            PALE, (150, 176, 202), alpha=180)
    border(draw, (110, 134, 160))
    img = vignette(img, 44)
    return grain(img, 4)


# ---------------------------------------------------------------------------
# Aurora


def aurora_band(img, top_color, bottom_color, u0, u1, lower_y, thickness,
                slope=0.0, sway=0.0, strength=0.9, seed=3, blur=4,
                scale=8):
    """A vertical aurora curtain: soft top, bright lower edge, ray striations."""
    w, h = CW // scale, CH // scale
    mask = Image.new("L", (w, h), 0)
    pix = mask.load()
    for x in range(w):
        u = x / (w - 1)
        if u < u0 or u > u1:
            continue
        s = (u - u0) / max(1e-6, (u1 - u0))
        edge = math.sin(math.pi * s) ** 0.55
        lower = (lower_y + slope * (u - 0.5)
                 + sway * math.sin(u * math.tau * 1.6 + seed)) / H * h
        thick = (thickness
                 * (0.62 + 0.38 * math.sin(u * math.tau * 2.2 + seed * 1.7))
                 / H * h)
        top = lower - thick
        stri = (0.52 + 0.48 * math.sin(u * math.tau * 47 + seed * 3)
                * (0.6 + 0.4 * math.sin(u * math.tau * 13 + seed)))
        y0 = max(0, int(top))
        y1 = min(h - 1, int(lower))
        for y in range(y0, y1 + 1):
            t = max(0.0, (y - top) / max(1.0, thick))
            v = t ** 1.7
            val = int(255 * edge * stri * strength * v)
            if val > pix[x, y]:
                pix[x, y] = val
        # a thin, brighter lip at the lower edge
        lip_top = y1 - max(1, int(thick * 0.14))
        for y in range(max(0, lip_top), y1 + 1):
            val = int(255 * edge * (0.55 + 0.45 * stri) * strength)
            if val > pix[x, y]:
                pix[x, y] = val
        # a little spill below the curtain
        for y in range(y1 + 1, min(h, y1 + int(thick * 0.16) + 1)):
            t = (y - y1) / max(1.0, thick * 0.16)
            val = int(255 * edge * stri * strength * 0.35 * (1 - t))
            if val > pix[x, y]:
                pix[x, y] = val
    mask = mask.filter(ImageFilter.GaussianBlur(blur))
    mask = mask.resize((CW, CH), Image.BICUBIC)
    colors = gradient(top_color, bottom_color).convert("RGBA")
    colors.putalpha(mask)
    return Image.alpha_composite(img, colors)


def aurora_sheet():
    img = gradient((6, 10, 20), (18, 30, 48)).convert("RGBA")
    img = mottle(img, (30, 56, 70), (6, 12, 24), seed=12, count=20,
                 blur=110, low=6, high=14)
    img = stars(img, 520, 41, H * 0.70, alpha=170)

    # broad glow first, then the bright curtain cores
    img = aurora_band(img, (110, 96, 160), AURORA_GREEN, 0.02, 0.92,
                      H * 0.40, H * 0.40, sway=H * 0.04, strength=0.32,
                      seed=3, blur=14)
    img = aurora_band(img, (70, 150, 170), (150, 240, 190), 0.08, 0.62,
                      H * 0.42, H * 0.30, slope=H * 0.05, sway=H * 0.03,
                      strength=0.85, seed=5, blur=4)
    img = aurora_band(img, (110, 100, 170), AURORA_TEAL, 0.42, 0.90,
                      H * 0.38, H * 0.26, slope=-H * 0.04, sway=H * 0.035,
                      strength=0.70, seed=7, blur=4)
    img = aurora_band(img, AURORA_GREEN, (206, 250, 210), 0.14, 0.56,
                      H * 0.44, H * 0.07, slope=H * 0.05, sway=H * 0.02,
                      strength=0.95, seed=9, blur=2)
    img = aurora_band(img, AURORA_ROSE, AURORA_VIOLET, 0.54, 0.92,
                      H * 0.31, H * 0.13, slope=-H * 0.03, sway=H * 0.02,
                      strength=0.34, seed=11, blur=7)

    # a faint moon behind the curtain
    img = radial_glow(img, W * 0.20, H * 0.16, 700, (210, 226, 240), 0.10)

    img = ridge_layer(img, H * 0.80, H * 0.26, 71,
                      (30, 42, 60), (14, 22, 36), (74, 96, 122),
                      snow=(120, 150, 178), snow_shade=(56, 76, 100),
                      snowline=0.70, texture=220)
    img = mist_band(img, H * 0.805, 60, 17, color=(52, 76, 92), strength=60)
    img = ridge_layer(img, H * 0.90, H * 0.27, 73,
                      (20, 30, 44), (8, 13, 22), (58, 78, 102),
                      snow=(104, 132, 160), snow_shade=(44, 62, 84),
                      snowline=0.66, texture=460, gullies=20)

    shoulder = Image.new("L", (CW, CH), 0)
    sd = ImageDraw.Draw(shoulder)
    sd.polygon([(0, px(H * 0.95)), (px(W * 0.40), px(H * 0.91)),
                (px(W * 0.72), px(H * 0.96)), (CW, px(H * 0.92)),
                (CW, CH), (0, CH)], fill=255)
    body = area_gradient((10, 20, 28), (3, 7, 12), H * 0.90, H)
    img.paste(body, (0, 0), shoulder)
    img = pines(img, H * 0.94, 30, H * 0.11, 26, (3, 8, 12), spread=0.8)

    # aurora light spills onto the snow
    img = radial_glow(img, W * 0.46, H * 0.86, 2200, AURORA_GREEN, 0.05)

    draw = ImageDraw.Draw(img)
    caption(draw, "ALPENGLOW  /  AURORA", "HIGH ALPINE  /  PLATE IV",
            PALE, (120, 200, 180), alpha=180)
    border(draw, (86, 128, 132))
    img = vignette(img, 46)
    return grain(img, 4)


# ---------------------------------------------------------------------------

SHEETS = {
    "ridge": dawn_ridge,
    "glacier": glacier_sheet,
    "moon": moon_ridge,
    "aurora": aurora_sheet,
}


def main():
    out = Path.home() / "Pictures" / "walls" / "alpenglow"
    (out / "light").mkdir(parents=True, exist_ok=True)
    (out / "dark").mkdir(parents=True, exist_ok=True)
    targets = {
        "ridge": out / "light" / "01-alpenglow-ridge.jpg",
        "glacier": out / "light" / "02-alpenglow-glacier.jpg",
        "moon": out / "dark" / "01-alpenglow-moon.jpg",
        "aurora": out / "dark" / "02-alpenglow-aurora.jpg",
    }
    wanted = [a for a in sys.argv[1:] if a in SHEETS] or list(SHEETS)
    for name in wanted:
        img = SHEETS[name]().convert("RGB")
        img.save(targets[name], quality=92, subsampling=1, optimize=True)
        print(targets[name])


if __name__ == "__main__":
    main()
