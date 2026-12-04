"""Draw the app icons (site/icons/*.png): a pixel cell in a Pixel GBA window, drawn on a
32 x 32 grid and scaled up without smoothing. Colours are Pixel GBA tokens (day theme).

Run: uv run python tools/make_icons.py
"""

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "icons"

GROUND = "#f0f0e0"
SURFACE = "#f8f8f8"
FRAME = "#6c6488"
FRAME_INNER = "#d8d0e8"
OUTLINE = "#404040"
ACCENT_SOFT = "#f8b070"
ACCENT_EDGE = "#803010"
ACCENT = "#f87830"

GRID = 32


def disc(d: ImageDraw.ImageDraw, cx: float, cy: float, r: float, fill: str) -> None:
    """A pixel disc: every grid cell whose centre is inside the circle."""
    for y in range(GRID):
        for x in range(GRID):
            if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r:
                d.point((x, y), fill=fill)


def cell(d: ImageDraw.ImageDraw, c: float, r: float) -> None:
    disc(d, c, c, r + 1, OUTLINE)
    disc(d, c, c, r, ACCENT_SOFT)
    nuc = round(r * 0.45)
    disc(d, c, c, nuc + 1, OUTLINE)
    disc(d, c, c, nuc, ACCENT_EDGE)
    # highlight on the cytoplasm and on the nucleus
    d.rectangle(
        (int(c - r * 0.6), int(c - r * 0.6), int(c - r * 0.6) + 1, int(c - r * 0.6)), fill=SURFACE
    )
    d.point((int(c - r * 0.1), int(c - r * 0.1)), fill=ACCENT)


def window_icon() -> Image.Image:
    """Normal icon: a framed window (rounded by cut corners) with the cell inside."""
    im = Image.new("RGBA", (GRID, GRID), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((1, 0, GRID - 2, GRID - 1), fill=OUTLINE)
    d.rectangle((0, 1, GRID - 1, GRID - 2), fill=OUTLINE)
    d.rectangle((1, 1, GRID - 2, GRID - 2), fill=FRAME)
    d.rectangle((3, 3, GRID - 4, GRID - 4), fill=FRAME_INNER)
    d.rectangle((4, 4, GRID - 5, GRID - 5), fill=SURFACE)
    cell(d, GRID / 2, 9)
    return im


def maskable_icon() -> Image.Image:
    """Maskable icon: full-bleed ground colour, the cell inside the central safe zone."""
    im = Image.new("RGBA", (GRID, GRID), GROUND)
    cell(ImageDraw.Draw(im), GRID / 2, 7.5)
    return im


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    w, m = window_icon(), maskable_icon()
    for name, img, size in [
        ("icon-192.png", w, 192),
        ("icon-512.png", w, 512),
        ("icon-maskable-512.png", m, 512),
        ("apple-touch-icon.png", m, 180),
    ]:
        img.resize((size, size), Image.Resampling.NEAREST).save(OUT / name, optimize=True)
        print(f"{name}: {size}x{size}")


if __name__ == "__main__":
    main()
