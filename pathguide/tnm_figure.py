"""Figure 1 of the TNM book (Melanoma of Uvea: tumour size category by thickness and diameter)
read as a table: the numbers and labels from its text, the shade of each cell from the filled
shapes under it. Some cells have a shade but no number: they stay without one.

The build stops when the figure does not read as one clear table: every shade must belong to one
number, and a cell without a number must have a shade that is numbered elsewhere."""

from pathguide.icdo import SourceError
from pathguide.tnm_pdf import FIGURE_FONTS, page_lines


def inside(x: float, y: float, points: list[tuple[float, float]]) -> bool:
    """Is the point inside the closed shape? (counts the edges a ray to the right crosses)"""
    hit = False
    for (x1, y1), (x2, y2) in zip(points, [*points[1:], points[0]]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def read_figure(page, book_page: int, name: str) -> dict:
    """{"caption", "y" and "x" (axis titles), "cols", "rows": [[label, cell...]], "shade"}."""
    chars = page.filter(
        lambda o: o["object_type"] != "char" or any(f in o["fontname"] for f in FIGURE_FONTS)
    )
    by_top: dict[int, list[dict]] = {}
    for w in chars.extract_words(x_tolerance=1.5):
        by_top.setdefault(round(w["top"]), []).append(w)
    lines = [by_top[t] for t in sorted(by_top)]
    if len(lines) < 4:
        raise SourceError(f"{name}: not found on page {book_page}")

    def text(words: list[dict]) -> str:
        return " ".join(w["text"] for w in words)

    fills = [c for c in page.curves if c["fill"]]
    left = min(x for c in fills for x, _ in c["pts"])  # the row labels stand left of the shapes
    # first line: title of the vertical axis; last two: column labels, title of the other axis
    y_title, *body, col_words, x_title = lines
    cols: list[list[dict]] = []
    for w in col_words:
        if cols and w["x0"] - cols[-1][-1]["x1"] < 4:
            cols[-1].append(w)  # "≤" + "3.0"
        else:
            cols.append([w])
    centres = [(c[0]["x0"] + c[-1]["x1"]) / 2 for c in cols]

    rows, shade, number_of = [], [], {}
    colours = []
    for words in body:
        cells = [""] * len(cols)
        for w in (w for w in words if w["x0"] > left):
            mid = (w["x0"] + w["x1"]) / 2
            k = min(range(len(cols)), key=lambda i: abs(centres[i] - mid))
            if cells[k] or abs(centres[k] - mid) > 5:
                raise SourceError(f"{name}: number not in a column: {w['text']!r}")
            cells[k] = w["text"]
        y = (words[0]["top"] + words[0]["bottom"]) / 2
        under = []
        for x in centres:
            found = {tuple(c["non_stroking_color"]) for c in fills if inside(x, y, c["pts"])}
            if len(found) > 1:
                raise SourceError(f"{name}: two shades in one cell")
            under.append(found.pop() if found else ())
        for cell, colour in zip(cells, under):
            if cell and number_of.setdefault(colour, cell) != cell:
                raise SourceError(f"{name}: one shade, two numbers: {cell}, {number_of[colour]}")
        rows.append([text([w for w in words if w["x0"] < left]), *cells])
        colours.append(under)
    if len(set(number_of.values())) != len(number_of):
        raise SourceError(f"{name}: one number, two shades: {number_of}")
    for under in colours:
        if any(colour not in number_of for colour in under):
            raise SourceError(f"{name}: a shade without a number")
        shade.append([int(number_of[colour]) for colour in under])

    caption: list[str] = []
    for ln in page_lines(page, book_page):
        if ln.text.startswith(name + " ") or caption:
            caption.append(ln.text)
    if not caption:
        raise SourceError(f"{name}: no caption on page {book_page}")
    return {
        "caption": " ".join(caption),
        "y": text(y_title),
        "x": text(x_title),
        "cols": [text(c) for c in cols],
        "rows": rows,
        "shade": shade,
    }
