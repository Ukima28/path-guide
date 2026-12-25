"""Read text lines of the TNM PDF with their position, size and font.

Only the print layout is undone here (nothing is reworded):
- running heads (top of the page), the side tab ("Head & Neck") and figure text are dropped;
- words are rebuilt from characters (the PDF stores some letters out of order, so the text of
  pdfplumber's own lines has stray spaces, e.g. "M  etastasis");
- footnote marks printed small and raised become `<sup>…</sup>`;
- non-breaking spaces and soft hyphens become plain spaces / nothing.
"""

from dataclasses import dataclass, field
from pathlib import Path

import pdfplumber

PAGE_OFFSET = 22  # PDF page number = book page number + 22
HEAD_BOTTOM = 45  # running heads ("18 Head and Neck Tumours") sit above this line
SIDE_TAB_X = 370  # the vertical side tab ("Head & Neck") is right of this
FIGURE_FONTS = ("Helvetica",)  # figure labels and captions inside drawings
SUP_RATIO = 0.7  # a word this much smaller than the line is a footnote mark
BULLETS = "▪•"  # list bullets are printed small too, but they are not footnote marks
SMALL_SIZE = 6.5  # footnote marks are 4.8-5.4pt; text is 7.5pt or more


@dataclass
class Word:
    text: str
    x0: float
    x1: float
    size: float
    sup: bool = False


@dataclass
class Line:
    page: int  # book page
    top: float
    x0: float
    size: float  # main font size of the line
    bold: bool
    font: str
    words: list[Word] = field(default_factory=list)

    @property
    def x1(self) -> float:
        return self.words[-1].x1

    @property
    def text(self) -> str:
        return join_words(self.words)


def join_words(words: list[Word]) -> str:
    out = ""
    for w in words:
        if w.sup:
            # "invasion 1,2" -> "invasion <sup>1,2</sup>"; neighbouring marks merge
            if out.endswith("</sup>"):
                out = out[: -len("</sup>")] + w.text + "</sup>"
            else:
                out += (" " if out else "") + f"<sup>{w.text}</sup>"
        elif out.endswith("</sup>") and w.text[:1] in ",.;:)":
            out += w.text  # "vein <sup>d</sup>, thoracic": punctuation after a mark
        else:
            out += (" " if out else "") + w.text
    return out


def page_lines(page, book_page: int, right: float = SIDE_TAB_X) -> list[Line]:
    """Lines of one page; text from `right` on is dropped (the errata PDF has no side tab)."""
    chars = [
        c
        for c in page.chars
        if c["top"] >= HEAD_BOTTOM
        and c["x0"] < right
        and not any(f in c["fontname"] for f in FIGURE_FONTS)
    ]
    # Rows of normal-size characters by their baseline; small raised marks join the row they
    # overlap (they sit ~3pt higher than the text they belong to).
    small = [c for c in chars if c["size"] < SMALL_SIZE and c["text"].strip()]
    rows: list[list[dict]] = []
    for c in sorted((c for c in chars if c["size"] >= SMALL_SIZE), key=lambda c: c["bottom"]):
        if rows and abs(c["bottom"] - rows[-1][0]["bottom"]) < 2.5:
            rows[-1].append(c)
        else:
            rows.append([c])
    for c in small:
        mid = (c["top"] + c["bottom"]) / 2
        near = [r for r in rows if r[0]["top"] - 3 <= mid <= r[0]["bottom"] + 1]
        if near:
            min(near, key=lambda r: abs(r[0]["top"] - c["top"])).append(c)
        else:
            rows.append([c])
    lines = [_line(row, book_page) for row in rows]
    lines = [ln for ln in lines if ln is not None]
    lines.sort(key=lambda ln: ln.top)
    return lines


def _line(row: list[dict], book_page: int) -> Line | None:
    row.sort(key=lambda c: c["x0"])
    printed = [c for c in row if c["text"].strip()]
    if not printed:
        return None
    main = max(c["size"] for c in printed)
    words: list[Word] = []
    prev = None  # last printed character
    space = None  # a space character standing after prev
    for c in row:
        t = c["text"]
        if not t.strip():
            # Some spaces are stored on top of the next letter ("M  etastasis", "ICD- O- 4"):
            # only a space that starts after the previous letter can separate words.
            if prev is not None and c["x0"] >= prev["x1"] - 0.5:
                space = c
            continue
        sup = c["size"] < main * SUP_RATIO and t not in BULLETS
        gap = c["x0"] - prev["x1"] if prev is not None else 0
        # a space stored exactly at the next letter's position is not a word break
        spaced = space is not None and abs(c["x0"] - space["x0"]) > 0.3
        if words and not spaced and gap < 0.9 and words[-1].sup == sup:
            words[-1].text += t
            words[-1].x1 = c["x1"]
        else:
            words.append(Word(t, c["x0"], c["x1"], c["size"], sup))
        prev, space = c, None
    if not words:
        return None
    big = [c for c in row if c["size"] == main and c["text"].strip()]
    font = big[0]["fontname"].split("+")[-1]
    return Line(
        page=book_page,
        top=min(c["top"] for c in big),
        x0=words[0].x0,
        size=round(main, 1),
        bold="Bold" in font,
        font=font,
        words=words,
    )


def read_pages(pdf_path: Path, first: int, last: int) -> list[Line]:
    """Lines of book pages first..last (inclusive), in reading order."""
    out: list[Line] = []
    with pdfplumber.open(pdf_path) as pdf:
        for bp in range(first, last + 1):
            out += page_lines(pdf.pages[bp + PAGE_OFFSET - 1], bp)
    return out
