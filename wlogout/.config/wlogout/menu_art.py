"""Scalable artwork shared by native wlogout buttons and the layout picker."""

from html import escape
from math import cos, radians, sin

# A 32-unit, round-ended stroke alphabet. No font or icon theme dependency.
PATHS = {
    "lock": "M9 14V10a7 7 0 0 1 14 0v4 M8 14h16q3 0 3 3v9q0 3-3 3H8q-3 0-3-3v-9q0-3 3-3 M16 20v3",
    "suspend": "M28 20A13 13 0 0 1 12 4a13 13 0 1 0 16 16Z M22 4v7m-3.5-3.5h7",
    "logout": "M14 4H7q-3 0-3 3v18q0 3 3 3h7 M13 16h16m-6-6 6 6-6 6",
    "shutdown": "M16 3v13 M9 7a12 12 0 1 0 14 0",
    "reboot": "M5 13a11.7 11.7 0 1 1 1 10 M5 5v8h8",
    "hibernate": "M16 2v28M4 9l24 14M4 23 28 9M12 5l4 4 4-4M12 27l4-4 4 4",
    "cancel": "M7 7l18 18M25 7 7 25",
}


def corners(name, spec, index):
    """Corner radii in GTK order. Buttons arrive in row-major visual order."""
    r = spec["radius"]
    if name == "attached":
        return tuple(r if index == i else 2 for i in (0, 1, 3, 2))
    if name == "bloom":
        return (r, 14, r, 14) if index % 2 == 0 else (14, r, 14, r)
    if name == "pitlane":
        return (r, 32, r, 32)
    return (r,) * 4


def art(name, spec, item, index, palette, active=False):
    w, h = spec["size"]
    x, y, size = w/2, h*.40, 39
    label = item["label"]
    fg = palette["selection_fg" if active else "surface_fg"]
    accent = fg if active else palette["danger" if label == "shutdown" else "accent"]
    key = item["keybind"].upper()
    kx, ky = w-23, 22
    out = []
    add = out.append
    if name == "switches":
        x, y, size = w/2, 77, 31
        lamp = "#ffbb59" if active else accent
        add(f'<rect x="15" y="17" width="22" height="7" rx="3" fill="{lamp}"/>')
        add(f'<rect x="27" y="38" width="104" height="81" rx="8" fill="#100b07" opacity=".65"/>')
        add(f'<rect x="30" y="41" width="98" height="75" rx="5" fill="{palette["surface"]}"/>')
        add(f'<path d="M31 44h96v68H31Z" fill="{palette["surface_fg"]}" opacity=".08"/>')
        stripe = 108 if active else 48
        for i in range(3):
            add(f'<path d="M42 {stripe+(i-1)*3}h74" stroke="{palette["surface_fg"]}" opacity=".38"/>')
        accent = palette["accent"]
    elif name == "orbit":
        x, y, size = w/2, 73, 41
        kx, ky = x, 144
        for j in range(48):
            a = radians(j * 7.5)
            r = 71 if not j % 6 else 77
            if 64 < j * 7.5 < 116:
                continue
            add(f'<path d="M{x+r*cos(a):.2f} {x+r*sin(a):.2f} L{x+81*cos(a):.2f} {x+81*sin(a):.2f}" '
                f'stroke="{fg}" opacity="{.52 if not j % 6 else .22}" stroke-width="1.3"/>')
        angle = radians(211 + 31 * index)
        add(f'<circle cx="{x}" cy="92" r="66" fill="none" stroke="{fg}" opacity=".18"/>')
        add(f'<circle cx="{x+66*cos(angle):.2f}" cy="{92+66*sin(angle):.2f}" r="5" fill="{accent}"/>')
    elif name == "ledger":
        x, y, size = 41, 38, 26
        kx, ky = w-38, y
        add(f'<circle cx="41" cy="38" r="23" fill="{accent}" opacity=".1"/>')
        add(f'<path d="M78 24v28" stroke="{fg}" opacity=".16"/>')
    elif name == "bloom":
        x, y, size = w/2, 52, 32
        kx = w-28 if not index % 2 else 28
        for angle in range(0, 360, 60):
            add(f'<ellipse cx="{x}" cy="{y-18}" rx="13" ry="21" fill="{accent}" opacity=".095" '
                f'transform="rotate({angle+index*10} {x} {y})"/>')
    elif name == "pitlane":
        x, y, size = 43, 57, 38
        kx, ky = w-29, 112
        add(f'<text x="151" y="73" font-family="Inter" font-weight="900" font-style="italic" '
            f'text-anchor="end" font-size="49" fill="{fg}" opacity=".16">0{index+1}</text>')
        for n in range(3):
            add(f'<path d="M{20+10*n} 8h7l-6 12h-7z" fill="{accent}" opacity="{1-n*.24}"/>')
    elif name == "cards":
        y, size = 89, 38
        add(f'<circle cx="{x}" cy="{y}" r="43" fill="{accent}" opacity=".1"/>')
        add(f'<circle cx="{x}" cy="{y}" r="38" fill="none" stroke="{accent}" opacity=".23"/>')
    elif name == "grid":
        size = 35
        for dx in (18, w-18):
            add(f'<path d="M{dx-4} {h-17}h8m-4-4v8" stroke="{fg}" stroke-width="1.2" opacity=".42"/>')
        add(f'<path d="M15 15h22" stroke="{accent}" stroke-width="3"/>')
    else:
        size = 38
        kx = 24 if index % 2 == 0 else w-24
        ky = 24

    add(f'<g transform="translate({x-size/2} {y-size/2}) scale({size/32})">'
        f'<path d="{PATHS[label]}" fill="none" stroke="{accent}" stroke-width="2.35" '
        'stroke-linecap="round" stroke-linejoin="round"/></g>')
    add(f'<rect x="{kx-11}" y="{ky-10}" width="22" height="20" rx="6" fill="{fg}" opacity=".08"/>'
        f'<text x="{kx}" y="{ky+4}" font-family="Inter" text-anchor="middle" '
        f'font-weight="600" font-size="12" fill="{fg}">{key}</text>')
    tx, ty = spec["label"]
    anchor = "middle" if tx == .5 else "start"
    font = 'font-weight="800" font-style="italic"' if name == "pitlane" else 'font-weight="600"'
    add(f'<text x="{w*tx}" y="{h*ty+5}" text-anchor="{anchor}" font-family="Inter" '
        f'{font} font-size="16" fill="{fg}">{escape(item["text"])}</text>')
    return "".join(out)


def svg(width, height, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}">{body}</svg>')


def preview(name, spec, items, palette):
    """A non-interactive contact print. No power commands in the preview."""
    cols, gap = spec["columns"], spec["gap"]
    rows = len(items) // cols
    w, h = spec["size"]
    width, height = cols * (w + gap) - gap, rows * (h + gap) - gap
    out = []
    for i, item in enumerate(items):
        x, y = i % cols * (w+gap), i // cols * (h+gap)
        a, b, c, d = corners(name, spec, i)
        out.append(f'<g transform="translate({x+1} {y+1})"><path d="M{a} 0 H{w-b} A{b} {b} 0 0 1 {w} {b} '
                   f'V{h-c} A{c} {c} 0 0 1 {w-c} {h} H{d} A{d} {d} 0 0 1 0 {h-d} V{a} A{a} {a} 0 0 1 {a} 0Z" '
                   f'fill="{palette["surface"]}" stroke="{palette["accent"]}" stroke-opacity="{1 if i==0 else .24}" stroke-width="2"/>')
        out.append(art(name, spec, item, i, palette))
        out.append('</g>')
    return svg(width+2, height+2, "".join(out))
