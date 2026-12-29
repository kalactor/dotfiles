#!/usr/bin/env python3
"""Draw the Cape Meridian prints. Build-time only: Pillow and NumPy."""

import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1] / "rice/.config/rice"
sys.path.insert(0, str(ROOT))
from atmosphere_data import PHASES, SKY, WEATHER, scenes

W, H, SEA = 2560, 1440, 887


def mix(a, b, f):
    return tuple(round(x + (y - x) * f) for x, y in zip(a, b))


def colors(letters):
    return [tuple(bytes.fromhex(x)) for x in letters.split()]


def noise(w, h, seed, aspect=2):
    rng = np.random.default_rng(seed)
    result = np.zeros((h, w), dtype=np.float32)
    for step in (4, 8, 16, 32, 64, 128, 256, 512):
        layer = rng.normal(size=(step, int(step * aspect))).astype("f")
        result += (
            np.asarray(Image.fromarray(layer).resize((w, h), Image.Resampling.BICUBIC))
            * (4 / step) ** 0.62
        )
    return result


def render(job):
    mode, (file, sky, phase) = job
    rng = random.Random(5972)
    dark = mode == "dark"
    snow = sky == "snow"
    sun = phase != "night"
    blend, weather = WEATHER[sky]
    palette = colors(SKY[phase])
    if blend:
        shade = {"night": 0.71, "twilight": 0.49, "sunset": 0.26, "dawn": 0.16}.get(phase, 0)
        palette = [mix(a, mix(b, (7, 11, 32), shade), blend) for a, b in zip(palette, colors(weather))]
    high, low, light, far, ridge, water, ink, gold = palette
    white = (255, 249, 219) if sun else (198, 232, 244)
    sunx, suny = {
        "day": (1540, 335),
        "night": (1570, 314),
        "dawn": (1430, 687),
        "sunset": (1660, 699),
        "twilight": (1640, 520),
    }[phase]
    y, x = np.mgrid[:H, :W].astype("f")
    rad = np.hypot(x - sunx, y - suny)
    canvas = np.empty((H, W, 3), "f")
    glow = np.exp(-rad / 255) * (0.3 if blend > 0.65 else 0.9)
    for k in range(3):
        canvas[:, :, k] = np.interp(
            y,
            [0, 580, SEA, SEA + 1, H],
            [high[k], low[k], light[k], mix(water, light, 0.55)[k], water[k]],
        )
        canvas[:, :, k] += (white[k] - canvas[:, :, k]) * glow
    img = Image.fromarray(canvas.astype("uint8"))
    del canvas, rad, glow
    draw = ImageDraw.Draw(img, "RGBA")
    if dark:
        for _ in range(700):
            xx, yy = rng.randrange(W), rng.randrange(720)
            size = rng.choice([1, 1, 1, 2])
            draw.ellipse((xx, yy, xx + size, yy + size), fill=white + (rng.randrange(35, 215),))
            if size == 2 and rng.random() < 0.12:
                draw.line((xx - 4, yy + 1, xx + 6, yy + 1), white + (160,))
                draw.line((xx + 1, yy - 5, xx + 1, yy + 7), white + (180,))
    if sky in ("clear", "fair", "showers", "fog", "snow"):
        radius = 84 if not sun else 109
        for r in (radius + 31, radius + 15, radius):
            draw.ellipse(
                (sunx - r, suny - r, sunx + r, suny + r), fill=white + (245 if r == radius else 30,)
            )
        if not sun:
            for _ in range(86):
                a, b = rng.uniform(-70, 70), rng.uniform(-70, 70)
                if a * a + b * b < 4450:
                    r = rng.randrange(2, 15)
                    draw.ellipse(
                        (sunx + a - r, suny + b - r, sunx + a + r, suny + b + r), fill=water + (16,)
                    )
    # Broken layers of watercolor clouds, with light along the windward edge.
    field = noise(W, SEA, 38 + list(WEATHER).index(sky) * 7, 1.65)
    threshold = dict(
        clear=1.65, fair=0.51, cloudy=-0.43, fog=-1.35, rain=-0.86, storm=-1.28, snow=-0.4, showers=0.08
    )[sky]
    field += np.sin(x[:SEA] / 245 + y[:SEA] / 92) * 0.26 + 0.44 - y[:SEA] / 850
    if sky in ("clear", "fair"):
        field -= np.exp(-((x[:SEA] - sunx) ** 2 + (y[:SEA] - suny) ** 2) / 80000)
    shade = sky in ("cloudy", "rain", "storm", "showers")
    cloud = mix(high, ink, 0.38) if shade else mix(low, white, 0.6 if sun else 0.12)
    data = np.array(img)
    for cutoff, color, alpha in (
        (-0.18, light, 0.32),
        (0, mix(light, white, 0.19), 0.72),
        (0.11, mix(low, cloud, 0.28), 0.95),
        (0.48, cloud, 0.73),
        (1.09, high, 0.36),
    ):
        mask = np.clip((field - threshold - cutoff) * 6, 0, 1) * alpha
        for k in range(3):
            c = data[:SEA, :, k]
            c[:] = c * (1 - mask) + color[k] * mask
    img = Image.fromarray(data)
    draw = ImageDraw.Draw(img, "RGBA")
    if sky == "storm":
        a, b = 1390, 260
        for _ in range(27):
            u, v = a + rng.randint(-44, 32), b + rng.randint(9, 28)
            for t, o in [(18, 11), (9, 40), (3, 230)]:
                draw.line((a, b, u, v), (246, 222, 255, o), t)
            a, b = u, v

    def poly(points, color):
        draw.polygon(points, fill=color)

    def box(x1, y1, x2, y2, c):
        draw.rectangle((x1, y1, x2, y2), fill=c)

    def line(points, c, w=2):
        draw.line(points, fill=c, width=w)

    # Mountains retain the same silhouettes across the full collection.
    def profile(nodes, seed, roughness):
        gen = np.random.default_rng(seed)
        z = np.arange(W)
        edge = np.interp(z, *zip(*nodes))
        for n in (24, 56, 121, 227, 491, 1100):
            edge += np.interp(z, np.linspace(0, W, n), gen.normal(size=n)) * roughness * (24 / n) ** 0.7
        return edge

    def land(edge, floor, color):
        poly([(0, floor), *enumerate(edge), (W, floor)], color)

    ranges = [
        [
            (0, 420),
            (390, 451),
            (589, 589),
            (831, 439),
            (907, 523),
            (955, 491),
            (1210, 692),
            (1360, 631),
            (1650, 817),
            (2110, 602),
            (2560, 544),
        ],
        [
            (0, 489),
            (546, 680),
            (674, 613),
            (958, 749),
            (1093, 700),
            (1341, 840),
            (1565, 862),
            (2000, 724),
            (2560, 598),
        ],
        [
            (0, 578),
            (420, 711),
            (572, 715),
            (682, 816),
            (950, 847),
            (1120, 886),
            (1650, 902),
            (2210, 754),
            (2560, 751),
        ],
    ]
    for i, nodes in enumerate(ranges):
        edge = profile(nodes, 178 + i, 16 - i * 5)
        tone = mix(far, ridge, i * 0.38)
        land(np.minimum(edge, SEA), SEA, tone)
        gen = random.Random(i)
        for start in range(0, W - 35, 12):
            height = SEA - edge[start]
            if height < 32:
                continue
            span = gen.randrange(16, 93)
            end = min(W - 1, start + span)
            depth = height * gen.uniform(0.08, 0.95)
            f = 0.26 if edge[end] > edge[start] else 0.08
            color = mix(tone, gold, f) if sun else mix(tone, light, f * 0.74)
            poly(
                [
                    (start, edge[start]),
                    *[(k, edge[k]) for k in range(start, end, 3)],
                    (end + depth * 0.35, edge[start] + depth),
                ],
                color + (gen.randint(60, 165),),
            )
            if i == 0 and edge[start] < (620 if snow else 498):
                poly(
                    [
                        (start, edge[start]),
                        (start + 14, edge[start + 14]),
                        (start + gen.randint(-14, 54), edge[start] + depth * 0.24),
                    ],
                    mix(light, white, 0.5 if sun else 0.09) + (165,),
                )
        veil = Image.new("RGB", (W, H), light)
        mask = np.clip((y - 520) / 370, 0, 1) ** 3 * (135 if sky == "fog" else 54)
        mask[y > SEA] = 0
        img = Image.composite(veil, img, Image.fromarray(mask.astype("uint8")))
        draw = ImageDraw.Draw(img, "RGBA")
    # Distant lights and the reflected path across the bay.
    for _ in range(135):
        u = rng.randint(270, 1020)
        box(u, 882 - rng.randrange(7), u + rng.randint(1, 6), 884, gold + (190,))
    box(0, SEA, W, SEA + 3, light)
    for _ in range(4800):
        v = rng.random()
        xx = rng.randrange(W)
        yy = SEA + 6 + v * 547
        length = rng.random() * (13 + 80 * v)
        a = int(rng.uniform(12, 85))
        line(
            [(xx, yy), (xx + length, yy)],
            rng.choice([light, water, ridge]) + (a,),
            rng.choice([1, 2, 3]),
        )
    if sky in ("clear", "fair", "showers", "snow", "fog"):
        for _ in range(460):
            t = rng.random()
            xx = rng.gauss(sunx, 33 + 155 * t)
            yy = SEA + 4 + t * 508
            line(
                [(xx, yy), (xx + rng.uniform(4, 66), yy)],
                white + (int((1 - t) * rng.randint(42, 244)),),
                rng.randrange(1, 5),
            )
    # Lighthouse, lantern gallery, keeper's cottage and exposed headland.
    stone = mix(light, white, 0.67 if sun else 0.19)
    shadow = mix(ridge, low, 0.41)
    paint = mix((207, 61, 39), ink, 0.16 if sun else 0.58)
    lamp = (255, 194, 78)
    if dark or sky in ("storm", "fog", "rain"):
        for i in range(42):
            u = 45 * i
            v = 45 * (i + 1)
            poly(
                [
                    (1914 - u, 508 - u * 0.047),
                    (1914 - v, 508 - v * 0.047),
                    (1914 - v, 508 + v * 0.067),
                    (1914 - u, 508 + u * 0.067),
                ],
                lamp + (round(36 * (1 - i / 42)),),
            )
    poly([(1851, 877), (1887, 549), (1948, 549), (1980, 877)], stone)
    poly([(1930, 549), (1948, 549), (1980, 877), (1935, 877)], shadow)
    poly([(1880, 615), (1955, 615), (1962, 679), (1873, 679)], paint)
    poly([(1866, 743), (1968, 743), (1974, 806), (1858, 806)], paint)
    for v in (589, 708, 824):
        box(1902, v, 1912, v + 21, ink)
        box(1903, v, 1909, v + 16, lamp if dark else shadow)
    box(1863, 536, 1971, 548, ink)
    poly([(1865, 548), (1970, 548), (1948, 562), (1887, 562)], ink)
    box(1887, 485, 1947, 535, ink)
    box(1894, 492, 1940, 529, lamp)
    box(1902, 493, 1929, 527, white)
    for xx in range(1865, 1972, 13):
        line([(xx, 516), (xx, 538)], ink, 3)
    line([(1863, 516), (1970, 516)], ink, 3)
    poly([(1877, 484), (1917, 452), (1958, 484)], paint)
    box(1875, 481, 1959, 488, ink)
    line([(1917, 461), (1917, 410)], ink, 4)
    poly([(1917, 411), (1862, 421), (1917, 432)], paint)
    for r in range(130, 20, -9):
        draw.ellipse((1917 - r, 510 - r, 1917 + r, 510 + r), fill=lamp + (6 if dark else 2,))
    box(1989, 819, 2180, 906, stone)
    box(2110, 759, 2130, 818, ink)
    poly([(1966, 825), (2012, 771), (2165, 771), (2204, 825)], paint if not snow else stone)
    poly([(1988, 825), (2024, 781), (2059, 825), (2059, 906), (1988, 906)], shadow)
    for xx in (2011, 2082, 2113, 2144):
        box(xx, 842, xx + 15, 868, ink)
        box(xx + 2, 844, xx + 11, 864, lamp if dark or shade else gold)

    def pine(xx, yy, h, c):
        line([(xx, yy), (xx, yy - h)], c, max(1, int(h / 31)))
        for k in range(10):
            v = yy - h + k * 0.081 * h
            w = h * (0.031 + 0.013 * k)
            poly([(xx, v), (xx - w, v + h * 0.18), (xx, v + h * 0.16), (xx + w, v + h * 0.2)], c)
            if snow:
                line([(xx - w, v + h * 0.18), (xx, v + h * 0.05)], stone + (153,), max(1, int(h / 40)))

    inlet = img.copy()
    edge = profile(
        [
            (0, 1199),
            (1450, 1150),
            (1645, 1004),
            (1715, 999),
            (1789, 886),
            (1887, 861),
            (2110, 890),
            (2350, 854),
            (2560, 780),
        ],
        82,
        8,
    )
    land(edge, H, mix(ink, ridge, 0.35))
    for u in range(2201, W, 8):
        pine(u, edge[u] + 20, rng.randint(35, 135) + (u - 2201) * 0.24, ridge)
    for start in range(1540, W - 51, 19):
        poly(
            [(u, edge[u]) for u in range(start, start + 51, 5)]
            + [(start - 25, edge[start] + rng.randrange(40, 176))],
            mix(ridge, ink, rng.random()) + (182,),
        )
    # Return the inlet to the foreground, leaving a few low rocks.
    edge = profile(
        [(0, 1114), (1520, 1114), (1610, 1114), (1650, 1128), (2010, 1155), (2180, 1270), (2560, 1330)],
        98,
        4,
    )
    mask = Image.new("L", (W, H))
    ImageDraw.Draw(mask).polygon([(0, H), *enumerate(edge), (W, H)], fill=255)
    img.paste(inlet, mask=mask)
    draw = ImageDraw.Draw(img, "RGBA")
    for u, v, w in [(1290, 1112, 66), (1210, 1137, 34), (1580, 1154, 83), (807, 1050, 36)]:
        poly([(u - w, v), (u - w * 0.25, v - w * 0.26), (u + w * 0.44, v - w * 0.18), (u + w, v)], ridge)
    if sky == "fog":
        for v in (735, 928, 1075):
            a = np.clip((1 - abs(y - v - 25 * np.sin(x / 310)) / 112), 0, 1) ** 2
            img = Image.composite(
                Image.new("RGB", img.size, light), img, Image.fromarray((a * 148).astype("uint8"))
            )
        draw = ImageDraw.Draw(img, "RGBA")
    for i in range(2):
        edge = profile(
            [
                (0, 869 + 135 * i),
                (390, 1022 + 47 * i),
                (850, 1218),
                (1400, 1294 + 65 * i),
                (1760, 1205 + 71 * i),
                (2350, 990 + 159 * i),
                (2560, 927 + 186 * i),
            ],
            93 + i,
            13,
        )
        c = mix(ink, ridge, 0.44 if not i else 0)
        land(edge, H, c)
        for u in range(0, W, 6 if i == 0 else 12):
            pine(u, edge[u] + 8, rng.uniform(0.45, 1.25) * (18 + max(0, abs(u - 1320) - 340) * 0.23), c)
    if sky in ("clear", "fair", "cloudy", "showers") and sun:
        for u, v, s in [
            (1205, 489, 23),
            (1260, 473, 16),
            (1140, 525, 11),
            (1295, 524, 9),
            (1332, 493, 7),
        ]:
            line([(u - s, v - 6), (u - 6, v - 4), (u, v), (u + s * 0.3, v - 7), (u + s, v - 12)], ink, 3)
    if sky in ("rain", "storm", "showers", "snow"):
        for _ in range(2450 if sky != "showers" else 780):
            u, v = rng.randrange(W), rng.randrange(H)
            if snow:
                r = rng.choice([1, 2, 2, 3, 4])
                draw.ellipse((u, v, u + r, v + r), fill=white + (rng.randint(45, 203),))
            else:
                line([(u, v), (u - 10, v + 27)], light + (rng.randint(14, 69),), 1)
    grain = np.random.default_rng(10).normal(0, 3, (H, W, 1))
    img = Image.fromarray(np.clip(np.asarray(img) + grain, 0, 255).astype("uint8"))
    dest = ROOT / "themes/atmosphere/wallpapers" / mode / file
    img.save(dest, quality=90, method=5)
    print(file, flush=True)


if __name__ == "__main__":
    jobs = [(m, s) for m in PHASES for s in scenes(m) if not sys.argv[1:] or s[0] in sys.argv[1:]]
    with ProcessPoolExecutor(3) as pool:
        list(pool.map(render, jobs))
