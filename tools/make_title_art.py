"""Generate the pixel art of the home start screen and write it into site/index.html.

Run: `uv run python tools/make_title_art.py`. It replaces the contents of
<template id="title-tpl">...</template> in site/index.html. Colours are CSS classes
(see "Start screen" in site/css/app.css), all from Pixel GBA tokens. Original art.
"""

import math
import re
from pathlib import Path

INDEX = Path(__file__).resolve().parent.parent / "site" / "index.html"
W, H = 192, 108  # background, 16:9


def path(cls, rects, extra=""):
    d = "".join(f"M{x} {y}h{w}v{h}h{-w}z" for x, y, w, h in rects)
    return f'<path class="{cls}"{extra} d="{d}"/>' if rects else ""


def runs(cells):
    """Set of (x, y) -> row runs (x, y, w, 1)."""
    out = []
    for y in sorted({y for _, y in cells}):
        xs = sorted(x for x, yy in cells if yy == y)
        start = prev = xs[0]
        for x in xs[1:] + [None]:
            if x is not None and x == prev + 1:
                prev = x
                continue
            out.append((start, y, prev - start + 1, 1))
            if x is not None:
                start = prev = x
    return out


def sprite(rows, x0, y0, palette):
    by = {}
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch in palette:
                by.setdefault(palette[ch], set()).add((x0 + dx, y0 + dy))
    return "".join(path(cls, runs(cells)) for cls, cells in by.items())


# ---------------------------------------------------------------- background
def background():
    out = [
        (
            f'<svg class="title-bg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMax slice"'
            ' aria-hidden="true" focusable="false">'
        )
    ]
    # Sky bands, each joined to the next by two checkerboard rows (16-bit dithering).
    bands = [
        ("t-sky1", 0, 26),
        ("t-sky2", 26, 46),
        ("t-sky3", 46, 62),
        ("t-sky4", 62, 72),
        ("t-sky5", 72, 108),
    ]
    defs = []
    for i, (cls, y0, y1) in enumerate(bands):
        out.append(path(cls, [(0, y0, W, y1 - y0)]))
        if i + 1 < len(bands):
            nxt = bands[i + 1][0]
            pid = f"dither{i}"
            defs.append(
                f'<pattern id="{pid}" width="2" height="2" patternUnits="userSpaceOnUse">'
                f'<rect class="{nxt}" width="1" height="1"/>'
                f'<rect class="{nxt}" x="1" y="1" width="1" height="1"/></pattern>'
            )
            out.append(f'<rect fill="url(#{pid})" x="0" y="{y1 - 2}" width="{W}" height="2"/>')
    out.insert(1, "<defs>" + "".join(defs) + "</defs>")

    # Stars: single pixels and small crosses, three twinkle rhythms.
    stars = [
        (12, 6),
        (31, 15),
        (47, 4),
        (63, 21),
        (78, 9),
        (96, 3),
        (113, 17),
        (129, 7),
        (146, 13),
        (161, 4),
        (178, 19),
        (186, 8),
        (22, 28),
        (88, 30),
        (140, 33),
        (170, 36),
        (6, 40),
        (56, 38),
    ]
    for i, (x, y) in enumerate(stars):
        cls = f"t-star t-tw{i % 3}"
        if i % 4 == 0:
            out.append(path(cls, [(x, y - 1, 1, 3), (x - 1, y, 3, 1)]))
        else:
            out.append(path(cls, [(x, y, 1, 1)]))

    # Setting sun behind the hills.
    sun = {
        (x, y)
        for x in range(130, 160)
        for y in range(60, 90)
        if (x + 0.5 - 145) ** 2 + (y + 0.5 - 76) ** 2 <= 14**2
    }
    rim = {
        (x, y)
        for x in range(128, 162)
        for y in range(58, 92)
        if (x + 0.5 - 145) ** 2 + (y + 0.5 - 76) ** 2 <= 16**2
    } - sun
    out.append(path("t-sunrim", runs(rim)) + path("t-sun", runs(sun)))

    # Clouds drifting (two copies side by side so the loop is seamless).
    cloud = ["...##.....", ".######...", "##########", ".####ss###", "..ssssss.."]
    c_pal = {"#": "t-cloud", "s": "t-cloud-sh"}
    clouds = "".join(
        sprite(cloud, x, y, c_pal) for x, y in [(14, 18), (70, 30), (120, 12), (165, 34)]
    )
    out.append(f'<g class="t-drift">{clouds}<g transform="translate({W} 0)">{clouds}</g></g>')

    # Cells floating up like bubbles (cytoplasm + nucleus), each on its own timing.
    cell = [".###.", "#####", "##NN#", "##NN#", ".###."]
    cell_pal = {"#": "t-cyto", "N": "t-nuc"}
    for i, x in enumerate((20, 52, 98, 134, 176)):
        out.append(
            f'<g class="t-rise t-rise{i}"><g transform="translate({x} {H})">'
            f"{sprite(cell, 0, 0, cell_pal)}</g></g>"
        )

    # Far hills (purple) and near hills (teal): column height maps.
    def hills(cls, base, amp, f1, f2, phase):
        rects = []
        for x in range(W):
            h = base - round(amp * (math.sin(x * f1 + phase) + 0.5 * math.sin(x * f2)))
            rects.append((x, h, 1, H - h))
        return path(cls, rects)

    out.append(hills("t-hill-far", 78, 6, 0.045, 0.13, 1.0))
    out.append(hills("t-hill-near", 92, 4, 0.06, 0.17, 3.0))

    # The small lab on the near hill.
    lab = [
        "..oooooooooo..",
        ".oRRRRRRRRRRo.",
        "oRrrrrrrrrrrRo",
        "oooooooooooooo",
        ".oWWWWWWWWWWo.",
        ".oWgWWddWWgWo.",
        ".oWWWWddWWWWo.",
        ".oooooooooooo.",
    ]
    out.append(
        sprite(
            lab,
            26,
            81,
            {
                "o": "t-ol",
                "R": "t-roof",
                "r": "t-roof-dk",
                "W": "t-wall",
                "g": "t-glass",
                "d": "t-door",
            },
        )
    )
    # Ground strip with tufts and flowers.
    out.append(path("t-ground", [(0, 100, W, 8)]))
    tufts = [(x, 102 + (x * 7) % 4) for x in range(5, W, 13)]
    out.append(
        path(
            "t-tuft",
            [r for x, y in tufts for r in ((x, y, 1, 1), (x + 2, y, 1, 1), (x + 1, y + 1, 1, 1))],
        )
    )
    flowers = [(x, 103 + (x * 5) % 3) for x in range(11, W, 23)]
    out.append(
        path(
            "t-flower",
            [
                r
                for x, y in flowers
                for r in (
                    (x + 1, y, 1, 1),
                    (x, y + 1, 1, 1),
                    (x + 2, y + 1, 1, 1),
                    (x + 1, y + 2, 1, 1),
                )
            ],
        )
    )
    out.append(path("t-flower-c", [(x + 1, y + 1, 1, 1) for x, y in flowers]))
    out.append("</svg>")
    return "".join(out)


# ---------------------------------------------------------------- logo
GLYPHS = {
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
}


def dilate(cells, r=1):
    return {
        (x + dx, y + dy) for x, y in cells for dx in range(-r, r + 1) for dy in range(-r, r + 1)
    }


def logo(text="PATH GUIDE", scale=2, gap=2, space=6, pad=3):
    letters, boxes, x = set(), [], pad
    for ch in text:
        if ch == " ":
            x += space
            continue
        for gy, row in enumerate(GLYPHS[ch]):
            for gx, c in enumerate(row):
                if c == "#":
                    for sx in range(scale):
                        for sy in range(scale):
                            letters.add((x + gx * scale + sx, pad + gy * scale + sy))
        boxes.append((x, pad, 5 * scale, 7 * scale))
        x += 5 * scale + gap
    width = x - gap + pad
    glyph_h = 7 * scale
    # Each letter sits on a dark plate (its box + 1px, corners cut), 16-bit logo style:
    # counters and open sides of G, U... stay dark, so every letter reads clearly.
    plate = set()
    for bx, by, bw, bh in boxes:
        for px in range(bx - 1, bx + bw + 1):
            for py in range(by - 1, by + bh + 1):
                corner = px in (bx - 1, bx + bw) and py in (by - 1, by + bh)
                if not corner:
                    plate.add((px, py))
    inner = plate - letters
    outer = dilate(plate, 1) - plate
    depth = {(x, y + d) for x, y in plate | outer for d in (1, 2)} - plate - outer
    hi = {(x, y) for x, y in letters if y < pad + 4}
    lo = {(x, y) for x, y in letters if y >= pad + glyph_h - 3}
    mid = letters - hi - lo
    height = pad + glyph_h + pad + 2
    parts = [
        f'<svg class="title-logo" viewBox="0 0 {width} {height}" role="img" aria-label="Path Guide">',
        path("t-logo-depth", runs(depth)),
        path("t-logo-outer", runs(outer)),
        path("t-logo-inner", runs(inner)),
        path("t-logo-hi", runs(hi)),
        path("t-logo-mid", runs(mid)),
        path("t-logo-lo", runs(lo)),
    ]
    # Sparkles that flash on the letters.
    for i, (sx, sy) in enumerate([(4, 3), (width // 2 + 4, 2), (width - 5, pad + glyph_h)]):
        parts.append(path(f"t-spark t-spark{i}", [(sx, sy - 2, 1, 5), (sx - 2, sy, 5, 1)]))
    parts.append("</svg>")
    return "".join(parts)


def main():
    tpl = (
        '<div class="title-screen">'
        + background()
        + '<div class="title-content">'
        + '<h1 class="vh">PATH GUIDE</h1>'
        + logo()
        + '<p class="title-sub">ICD-O-4 · WHO BLUE BOOKS · TNM 9</p>'
        + '<nav class="title-menu" aria-label="Reference books"><ul id="title-menu"></ul></nav>'
        + '<p class="title-hint">▲▼ SELECT · ENTER OPEN</p>'
        + "</div></div>"
    )
    html = INDEX.read_text(encoding="utf-8")
    new, n = re.subn(
        r'(<template id="title-tpl">).*?(</template>)',
        lambda m: m.group(1) + tpl + m.group(2),
        html,
        flags=re.DOTALL,
    )
    if n != 1:
        raise SystemExit('site/index.html: <template id="title-tpl"> not found')
    INDEX.write_text(new, encoding="utf-8")
    print(f"title art written to {INDEX.relative_to(INDEX.parent.parent)} ({len(tpl)} bytes)")


if __name__ == "__main__":
    main()
