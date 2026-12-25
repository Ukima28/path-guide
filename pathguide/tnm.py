"""tnm 9th.pdf -> site/data/tnm.json: systems -> sites -> parts -> p category blocks.

Rules (SPEC "TNM viewer", "Data"):
- Sites and their page ranges come from the book's contents.
- A site page shows: Anatomical Sites and Subsites (as printed), then for each part of the site
  pT, pN, pM with their notes and the lymph node requirement text.
- p categories: a separate pT/pN list printed in the Pathological section is taken as is.
  "The pT ... categories correspond to the cT ..." -> the clinical list is copied and only the
  category labels are renamed c -> p (also inside that block's notes and definitions).
  pM = pM1 from page 8 with its note; sub-categories of cM1 (M1a, M1b...) become pM1a, pM1b.
  No pM0 / pMX.
- Print layout is undone (tnm_pdf); words broken at a line end are joined; nothing is reworded.
- Every line of a Pathological section must be placed, or the build fails.
- The official UICC errata are applied to the finished site pages (tnm_errata).
"""

import re
from dataclasses import dataclass, field
from pathlib import Path

import pdfplumber

from pathguide import tnm_errata
from pathguide import tnm_overrides as ov
from pathguide.icdo import SourceError
from pathguide.tnm_figure import read_figure
from pathguide.tnm_pdf import PAGE_OFFSET, Line, join_words, page_lines, read_pages

# Category labels as printed: cTX, cTis, cTa, pT1a, cT1a1, pN1mi, pN1a(sn), M1c1, M1a: ...
LABEL = re.compile(r"^[cCp]?([TNM])(?:X|is|a|\d[a-z]{0,2}\d?)?(?:\((?:sn|i\+|mol\+)\))?:?$")
ANAT_LABEL = re.compile(r"^(?:\d+\.|[a-z]\)|▪)$")
LABEL_IN_TEXT = re.compile(r"\bc([TNM](?:X|is|\d[a-z]{0,2}\d?)?)\b")
M1_SUB = re.compile(r"^c?M1[a-z]")
MARK = re.compile(r"^(\*+|<sup>)")
CORRESPOND = re.compile(
    r"^The (p[TNM][^.]*?) categor(?:y|ies) corresponds? to the ([^.]*?) categor(?:y|ies)"
)
OWN_LINE = "\x00"  # marks a definition line kept on its own line (list items)
PM_RULE = re.compile(r"\s*For pM(?: categories)?, see page 8\.")

# Section headings as the book prints them ("Clinical TNM Classification", "TNM Clinical
# Classification", "pTNM Pathological Classification", "Anatomical Subsites", ...)
PATH_HEADING = re.compile(r"^(?:p?T?N?M )?Pathological (?:TNM )?Classification$")
CLIN_HEADING = re.compile(r"^(?:c?T?N?M )?Clinical (?:TNM )?Classification$")
ANAT_HEADING = re.compile(r"^Anatomical (?:Sites?|Subsites)\b")
# words of a printed column header row ("TNM categories | FIGO stage | Definition")
HEADER_WORDS = ("TNM", "cTNM", "TM", "FIGO", "Categories", "categories", "Chang", "Definition")
EXTRA_COLUMN = ("FIGO", "Chang")


def is_extra(name: str) -> bool:
    return any(k in name for k in EXTRA_COLUMN)


# headings that end the anatomical sites block (others inside it are its sub-headings)
ANAT_END = ("Regional Lymph Nodes", "Rules for Classification", "Histological Types of Tumour")
CAT_HEADING = re.compile(r"^([cp]?)([TNM]) – ")
PM_PAGE = 8  # general pM rule


@dataclass
class Block:
    kind: str  # T, N, M, or "anat"
    path: bool
    h: str = ""
    items: list = field(default_factory=list)  # rows, sub-headings, paragraphs, notes
    page: int = 0
    pages: set = field(default_factory=set)
    table: dict | None = None  # printed columns: {"names": [...], "xs": {page: [x...]}}


@dataclass
class Row:
    c: str
    lines: list[str]
    level: int
    x0: float  # label position
    def_x0: float | None  # where the definition text starts
    x: list[str] = field(default_factory=list)  # second column (anatomical sites)
    last: Line | None = None  # last printed line of the definition
    xcol: list[str] = field(default_factory=list)  # extra table column (FIGO stage...)
    top: float = 0.0  # of the label line (anatomical sites)
    joined: int = 0  # rows joined by the bracket that `x` names, this one included


# --- text joining -----------------------------------------------------------------------------


class Joiner:
    """Joins printed lines into one text: words broken at a line end are put back together."""

    def __init__(self, vocab: set[str]):
        self.vocab = vocab
        self.log: list[str] = []

    def join(self, lines: list[str]) -> str:
        out = ""
        for line in lines:
            line = line.strip()
            if not out:
                out = line
                continue
            m = re.search(r"(\w+)-$", out)
            if m and not out.endswith("--"):
                a = m.group(1)
                b = re.match(r"[\w]+", line)
                b = b.group(0) if b else ""
                plain, hyph = (a + b).lower(), f"{a}-{b}".lower()
                if a[-1].isupper() or (hyph in self.vocab and plain not in self.vocab):
                    out = out + line  # a real hyphen: "HPV-related", "imaging-detected"
                    self.log.append(f"kept hyphen: {a}-{b}")
                else:
                    out = out[:-1] + line  # "dimen-" + "sion"
                    if plain not in self.vocab:
                        self.log.append(f"joined (not seen elsewhere): {a}-{b} -> {a}{b}")
            elif out.endswith("/"):
                out += line  # "and/" + "or lateral"
            else:
                out += " " + line
        return out

    def definition(self, lines: list[str]) -> str:
        """Category definition: "or", bullet lines and list items stay on their own lines."""
        parts: list[list[str]] = [[]]
        for k, raw in enumerate(lines):
            line = raw.removeprefix(OWN_LINE)
            nxt = lines[k + 1].removeprefix(OWN_LINE) if k + 1 < len(lines) else ""
            if line.strip() == "or":
                parts += [["or"], []]
                continue
            if raw.startswith(OWN_LINE) or line.startswith(("•", "▪")):
                parts.append([])
            if line.endswith(" or") and nxt[:1].isupper():
                # "... depth of invasion or" + "Tumour more than ...": the "or" between two
                # alternatives, printed at the end of the line
                parts[-1].append(line[: -len(" or")])
                parts += [["or"], []]
            else:
                parts[-1].append(line)
        return "\n".join(self.join(p) for p in parts if p)


def vocabulary(lines: list[Line]) -> set[str]:
    words = set()
    for ln in lines:
        for w in ln.words[:-1]:  # the last word may be broken
            t = re.sub(r"^[^\w]+|[^\w]+$", "", w.text).lower()
            if t:
                words.add(t)
    return words


# --- contents -----------------------------------------------------------------------------------


def read_contents(pdf) -> list[dict]:
    """[{name, page, sites: [{name, page}]}] from the contents pages (bold = system)."""
    systems: list[dict] = []
    pending = ""
    for i in range(8, 11):  # PDF pages vii-ix
        for ln in page_lines(pdf.pages[i], 0):
            text = (pending + " " + ln.text).strip() if pending else ln.text
            m = re.match(r"^(.*\S)\s+(\d+)$", text)
            if not m:
                pending = text if not ln.bold else ""
                continue
            pending = ""
            name, page = m.group(1), int(m.group(2))
            if ln.bold:
                systems.append({"name": name, "page": page, "sites": []})
            elif systems:
                systems[-1]["sites"].append({"name": name, "page": page})
    return systems


# --- one site -------------------------------------------------------------------------------------


class SiteParser:
    def __init__(self, name: str, lines: list[Line], joiner: Joiner, pm: dict):
        self.name = name
        self.lines = lines
        self.j = joiner
        self.pm = pm
        self.part_map = ov.PARTS.get(name, {})
        self.parts: list[str] = [] if self.part_map else [""]
        self.ctx: list[str] = [""] if not self.part_map else []
        self.state = "skip"
        self.kind = ""  # T/N/M of the current category heading
        self.blocks: dict[tuple[str, bool, str], Block] = {}
        self.heads: dict[tuple[str, bool, str], str] = {}
        self.anat: Block | None = None
        self.corr: dict[tuple[str, str], str] = {}  # (part, kind) -> source sentence
        self.intros: dict[tuple[str, str], list[str]] = {}  # (part, "T"/"N"/"") -> texts
        self.notes_target: list[Block] = []
        self.in_notes = False
        self.para: list[Line] = []
        self.para_kind = ""  # "N": a hanging paragraph that starts with the label pN0
        self.cur_row: Row | None = None
        self.prev_right_row: Row | None = None
        self.prev_right = False
        self.note_lines: list[Line] = []
        self.fresh = ""  # kind of a p heading with no rows yet (its text goes on top)
        self.figure = False  # inside a figure caption
        self.note_body = False
        self.yp = False  # Breast "Post-treatment yp Classification" text
        self.active: tuple[str, dict] | None = None  # (kind, table) of the printed table
        self.unplaced: list[str] = []
        self.hidden: list[tuple[str, str]] = []  # (part, review line) of texts not shown
        self.margins = {}
        self.right = {}
        for ln in lines:
            if ln.size >= 7:
                self.margins[ln.page] = min(self.margins.get(ln.page, 999), ln.x0)
                self.right[ln.page] = max(self.right.get(ln.page, 0), ln.x1)

    # helpers
    def margin(self, ln: Line) -> float:
        return self.margins[ln.page]

    def short(self, ln: Line) -> bool:
        # justified lines end at the right margin; the last line of a paragraph is shorter
        return ln.x1 < self.right[ln.page] - 5

    def ctx_blocks(self, path: bool, kind: str, page: int) -> list[Block]:
        """Blocks of the current part(s); a heading naming several parts is one shared block."""
        found = [self.blocks.get((p, path, kind)) for p in self.ctx]
        if len(self.ctx) > 1 and (None in found or len({id(b) for b in found}) > 1):
            shared = Block(kind, path, page=page)
            for p in self.ctx:
                self.blocks[(p, path, kind)] = shared
        out: list[Block] = []
        for p in self.ctx:
            b = self.blocks.setdefault((p, path, kind), Block(kind, path, page=page))
            b.pages.add(page)
            if b not in out:
                out.append(b)
        return out

    def is_heading(self, ln: Line) -> bool:
        return (ln.bold and ln.font.startswith("MyriadPro")) or (
            self.state != "anat" and bool(ANAT_HEADING.match(ln.text))
        )

    # main loop
    def run(self):
        lines = self.lines
        i = 0
        while i < len(lines):
            ln = lines[i]
            if ln.size < 7.2 or ln.text == "(Continued)":  # footer; table continued
                i += 1
                continue
            if self.is_heading(ln):
                text = ln.text
                # multi-line heading: same size, next line close below
                while (
                    i + 1 < len(lines)
                    and self.is_heading(lines[i + 1])
                    and lines[i + 1].size == ln.size
                    and lines[i + 1].page == ln.page
                    and 0 < lines[i + 1].top - lines[i].top < 14
                    and not CAT_HEADING.match(lines[i + 1].text)
                    and (text.count("(") > text.count(")") or text.endswith((",", "–", "/")))
                ):
                    i += 1
                    text += " " + lines[i].text
                self.flush()
                self.pos = i
                self.heading(text, ln)
            elif ln.bold and ln.text in ("Notes", "Note"):
                self.flush()
                self.start_notes(ln)
            elif ln.bold and ln.text == ov.H_HEADINGS.get(self.name):
                self.flush()
                self.cur_row = None
                self.state, self.kind = "path", "H"
                for p in self.ctx:
                    self.heads[(p, True, "H")] = ln.text
            else:
                self.text_line(ln)
            i += 1
        self.flush()
        for b in {id(b): b for b in [*self.blocks.values(), self.anat] if b}.values():
            assign_levels(b.items, self.margins)

    def heading(self, text: str, ln: Line):
        self.in_notes = False
        self.cur_row = None
        self.active = None
        self.figure = self.yp = False
        self.fresh = ""
        if text.startswith("Figure "):
            self.figure = True  # caption lines that follow are not text of the site
            return
        if text == ov.EXTRA_BLOCKS.get(self.name):
            self.state, self.kind = "path", "S"
            for p in self.ctx:
                self.heads[(p, True, "S")] = text
            return
        if text == ov.YP_HEADINGS.get(self.name):
            self.state, self.kind, self.yp = "path", "N", True
            return
        if ln.size >= 11.5:
            self.state = "skip"  # site title and its ICD-O line
            return
        if ANAT_HEADING.match(text):
            self.state = "anat"
            self.anat = Block("anat", False, h=text, page=ln.page)
            self.prev_right, self.prev_right_row = False, None
            return
        if CLIN_HEADING.match(text):
            self.state = "clin"
            return
        if PATH_HEADING.match(text):
            self.state = "path"
            return
        m = CAT_HEADING.match(text)
        if m:
            # "T – ..." inside a Pathological section is pathological when its list is
            # (Retinoblastoma: pT1...); a clinical list may follow it (EBV Positive: cM0)
            prefix = m.group(1)
            path = prefix == "p" or (not prefix and self.state == "path" and self.next_label_p())
            self.state = "path" if path else "clin"
            self.kind = m.group(2)
            self.fresh = self.kind if path else ""
            if self.kind == ov.SHARED_FROM.get(self.name):
                self.ctx = list(self.parts)  # from here on the lists belong to all parts
            for p in self.ctx:
                self.heads[(p, self.state == "path", self.kind)] = text
            return
        if self.state == "anat" and ln.size <= 10.5 and text not in ANAT_END:
            self.anat.items.append({"sub": text})
            return
        if text in self.part_map and self.state != "anat":
            self.ctx = self.part_map[text]
            for p in self.ctx:
                if p not in self.parts:
                    self.parts.append(p)
            return
        if self.state in ("clin", "path") and self.kind == "T" and ln.size < 9.5:
            # sub-lists of T (Larynx: Supraglottis, Glottis...)
            for b in self.ctx_blocks(self.state == "path", "T", ln.page):
                b.items.append({"sub": text})
            return
        self.state = "skip"

    # printed tables
    def table_header(self, ln: Line):
        """A bold column header row: "TNM | FIGO | Definition" + "categories | stage", repeated
        after a page break. Columns are found by the gaps between header words."""
        groups: list[list] = []  # words of each column
        for w in ln.words:
            if groups and w.x0 - groups[-1][-1].x1 < 12:
                groups[-1].append(w)
            else:
                groups.append([w])
        cols = [[g[0].x0, g[-1].x1, _text(g)] for g in groups]  # [x0, x1, text with marks]
        blocks = self.ctx_blocks(self.state == "path", self.kind, ln.page)
        t = blocks[0].table
        if t is None:
            t = {"names": [c[2] for c in cols], "xs": {ln.page: [c[0] for c in cols]}, "n": {}}
            for b in blocks:
                b.table = t
        elif ln.page not in t["xs"]:
            t["xs"][ln.page] = [c[0] for c in cols]  # header repeated after a page break
        elif t["n"].get(ln.page) == 1 and ln.page == min(t["xs"]):
            # second header line: each word under the column it starts in
            xs = t["xs"][ln.page]
            for c in cols:
                k = min(range(len(xs)), key=lambda i: abs(xs[i] - c[0]))
                if abs(xs[k] - c[0]) > 20 and c[0] > xs[-1]:
                    xs.append(c[0])  # a column named only on the second line
                    t["names"].append(c[2])
                else:
                    t["names"][k] += " " + c[2]
        t["n"][ln.page] = t["n"].get(ln.page, 0) + 1  # header lines seen on this page
        self.active = (self.kind, t)
        self.cur_row = None

    def current_table(self) -> dict | None:
        """The printed table being read, if it has an extra column (FIGO, Chang)."""
        t = self.active[1] if self.active else None
        if not t or not any(is_extra(n) for n in t["names"]):
            return None
        return t

    def label_x(self, t: dict, page: int) -> float | None:
        """x of the table's label column on a page (None if the header has no label column)."""
        if is_extra(t["names"][0]):
            return None
        if page in t["xs"]:
            return t["xs"][page][0]
        hp = min(t["xs"])
        return t["xs"][hp][0] - self.margins[hp] + self.margins[page]

    def table_x(self, t: dict, page: int) -> tuple[float, float | None]:
        """x of the extra column and of the definition column on a page."""
        names = t["names"]
        k = next(i for i, n in enumerate(names) if is_extra(n))
        if page in t["xs"]:
            xs = t["xs"][page]
        else:  # header not repeated: same place relative to the page margin
            hp = min(t["xs"])
            xs = [x - self.margins[hp] + self.margins[page] for x in t["xs"][hp]]
        d = next((xs[i] for i, n in enumerate(names) if n.lower().startswith("definition")), None)
        return xs[k], d

    def split_table_row(self, t: dict, ln: Line, words: list, cont: bool = False):
        """(footnote mark after the label, extra column words, definition words)."""
        xc, xd = self.table_x(t, ln.page)
        end = xd - 4 if xd else xc + 40
        mark = [] if cont else [w for w in words if w.x1 < xc - 2]
        rest = [w for w in words if w not in mark]
        xcol = [w for w in rest if xc - 4 <= w.x0 < end]
        defn = [w for w in rest if w not in xcol]
        return mark, xcol, defn

    def s_row(self, ln: Line):
        """Testis S block: SX, S0 as rows; S1-S3 as rows of the LDH / hCG / AFP table."""
        self.flush()
        b = self.ctx_blocks(True, "S", ln.page)[0]
        t = b.table
        if not t:
            words = ln.words[1:]
            row = Row(ln.words[0].text, [_text(words)], 0.0, ln.x0, words[0].x0 if words else None)
            b.items.append(row)
            self.cur_row = row
            return
        xs = t["xs"][min(t["xs"])]
        cells = [[] for _ in xs]
        for w in ln.words[1:]:
            k = max([i for i, x in enumerate(xs) if w.x0 >= x - 4] or [0])
            cells[k].append(w)
        if not t.get("rows"):
            t["rows"] = []
            b.items.append({"table": t})
        t["rows"].append([ln.words[0].text] + [_text(c) for c in cells])
        self.cur_row = None

    def h_row(self, ln: Line):
        """Retinoblastoma H block: HX, H0, H1."""
        self.flush()
        words = ln.words[1:]
        row = Row(ln.words[0].text, [_text(words)], 0.0, ln.x0, words[0].x0, last=ln)
        for b in self.ctx_blocks(True, "H", ln.page):
            b.items.append(row)
        self.cur_row = row

    def next_label_p(self) -> bool:
        for ln in self.lines[self.pos + 1 :]:
            if self.is_heading(ln):
                return False
            if LABEL.match(ln.words[0].text):
                return ln.words[0].text.startswith("p")
        return False

    def start_notes(self, ln: Line):
        if self.state == "anat":
            self.anat.items.append({"notes": []})
            self.notes_target = [self.anat]
        elif self.state in ("clin", "path"):
            self.notes_target = self.ctx_blocks(self.state == "path", self.kind, ln.page)
            for b in self.notes_target:
                b.items.append({"notes": []})
        else:
            self.notes_target = []
        self.in_notes = True
        self.active = None
        self.note_body = False
        self.yp = False
        self.cur_row = None
        self.note_lines = []

    def text_line(self, ln: Line):
        if self.state == "skip":
            return
        if self.in_notes:
            if ln.text.startswith(ov.NOTE_CONTINUES.get(self.name, ("\0",))):
                self.note_body = True  # a note paragraph printed in body size
            if ln.size < 8.8 or self.note_body:
                self.note_line(ln)
                return
            self.flush_notes()
            self.in_notes = False
        if (
            self.state in ("clin", "path")
            and ln.bold
            and ln.size > 8.8
            and (self.kind == "S" or any(w.text in HEADER_WORDS for w in ln.words))
        ):
            self.flush()
            self.table_header(ln)
            return
        first = ln.words[0].text
        label = self.state in ("clin", "path") and not self.yp and LABEL.match(first)
        if self.kind == "S" and re.fullmatch(r"S[X0-9]", first):
            self.s_row(ln)
            return
        if self.kind == "H" and re.fullmatch(r"H[X0-9]", first):
            self.h_row(ln)
            return
        if self.figure and not label:
            return
        self.figure = False
        if self.para_kind == "N":  # hanging lines of "pN0 Histological examination ..."
            if ln.x0 > self.margin(ln) + 3:
                self.para.append(ln)
                return
            self.flush()
        if self.state == "anat" and ANAT_LABEL.match(first):
            self.flush()
            self.anat_row(ln)
            return
        if label:
            kind = label.group(1)
            words = ln.words[1:]
            if words and re.fullmatch(r"\([A-Z][A-Za-z]+\)", words[0].text):
                first += " " + words[0].text  # "cTis (LAMN)"
                words = words[1:]
            table = self.current_table()
            xcol: list = []
            if table:
                kind = self.active[0]  # rows of a table belong to it ("cN1 IIIA1" in the T table)
                extra, xcol, words = self.split_table_row(table, ln, words)
                for w in extra:  # more of the category cell: "T3 and/or cN1", a mark "b"
                    if w.sup or re.fullmatch(r"[a-z]", w.text):
                        first += f"<sup>{w.text}</sup>"
                    else:
                        first += " " + w.text
            rest = _text(words)
            if self.state == "path" and kind == "N" and rest.startswith("Histological examination"):
                self.flush()
                self.para = [ln]
                self.para_kind = "N"
                return
            self.flush()
            self.kind = kind
            self.fresh = ""
            level = ln.x0 - self.margin(ln)  # offset; levels are assigned per block
            lx = self.label_x(table, ln.page) if table else None
            if lx is not None:
                level = ln.x0 - lx  # tables: indent from the label column of that page
            text_words = [w for w in words if not w.sup]  # a footnote mark may come first
            def_x0 = text_words[0].x0 if text_words else None
            row = Row(first, [rest] if rest else [], level, ln.x0, def_x0, last=ln)
            if xcol:
                row.xcol.append(_text(xcol))
            for b in self.ctx_blocks(self.state == "path", kind, ln.page):
                b.items.append(row)
            self.cur_row = row
            return
        # continuation of the current row?
        if self.cur_row is not None:
            row = self.cur_row
            limit = (row.def_x0 - 4) if row.def_x0 else row.x0 + 15
            table = self.current_table() if self.state != "anat" else None
            if table and ln.x0 < limit:
                _, xcol, words = self.split_table_row(table, ln, ln.words, cont=True)
                if xcol and not words:
                    row.xcol.append(_text(xcol))
                    return
            # a wrapped line printed too far left, under the label (Colon pM1c: "... other organ"
            # + "involvement"): it goes on in lower case right below the row
            prev = row.last
            shifted = (
                self.state != "anat"
                and prev is not None
                and prev.page == ln.page
                and ln.top - prev.top < 14
                and ln.text[0].islower()
            )
            if ln.x0 >= limit or ln.text == "or" or shifted:
                if self.state == "anat":
                    self.anat_words(ln, row)
                elif self.kind == "H":
                    # the findings of H1 are printed one under another, without marks
                    row.lines.append((OWN_LINE if self.short(row.last) else "") + ln.text)
                elif row.def_x0 and ln.x0 > row.def_x0 + 6:
                    # a list item printed further in; a wrapped item continues on the next
                    # line at the same indent after a full line
                    deep_prev = prev is not None and prev.x0 > row.def_x0 + 6
                    new_item = not deep_prev or self.short(prev)
                    row.lines.append((OWN_LINE if new_item else "") + ln.text)
                else:
                    row.lines.append(ln.text)
                row.last = ln
                return
        # paragraph text
        self.cur_row = None
        if self.yp:  # bullet paragraphs with hanging lines
            if self.para and first in ("▪", "•"):
                self.flush()
        elif self.para and (ln.x0 > self.margin(ln) + 3 or self.short(self.para[-1])):
            self.flush()
        self.para.append(ln)

    # anatomical sites
    def anat_words(self, ln: Line, row: Row):
        left, right = self.split_columns(ln)
        if left:
            row.lines.append(left)
        if right:
            if self.prev_right and self.prev_right_row is not None:
                self.prev_right_row.x.append(right)
            else:
                row.x.append(right)
                self.prev_right_row = row
        self.prev_right = bool(right)

    def split_columns(self, ln: Line) -> tuple[str, str]:
        words = ln.words
        for k in range(1, len(words)):
            if words[k].x0 - words[k - 1].x1 > 12 and words[k].x0 > ov.SECOND_COLUMN_X:
                return _text(words[:k]), _text(words[k:])
        if words[0].x0 > ov.SECOND_COLUMN_X:
            return "", _text(words)
        return _text(words), ""

    def anat_row(self, ln: Line):
        level = ln.x0 - self.margin(ln)
        row = Row(ln.words[0].text, [], level, ln.x0, ln.words[1].x0 if len(ln.words) > 1 else None)
        row.top = ln.top
        self.cur_row = row
        self.anat.items.append(row)
        sub = Line(ln.page, ln.top, ln.words[1].x0, ln.size, ln.bold, ln.font, ln.words[1:])
        self.anat_words(sub, row)

    def join_rows(self, brackets: list[tuple[float, float]]):
        """Give the text right of a bracket the number of rows the bracket joins (Larynx)."""
        rows = [x for x in self.anat.items if isinstance(x, Row)] if self.anat else []
        for top, bottom in brackets:
            inside = [r for r in rows if top - 2 <= r.top < bottom - 2]
            if not inside or [bool(r.x) for r in inside] != [True] + [False] * (len(inside) - 1):
                raise SourceError(f"{self.name}: bracket without its text or rows")
            inside[0].joined = len(inside)
        if any(r.x and not r.joined for r in rows):
            raise SourceError(f"{self.name}: second column without a bracket")

    # notes
    def note_line(self, ln: Line):
        nl = self.note_lines
        # an indented line starts a paragraph, unless the line above has the same indent
        # (Melanoma of Skin: a whole note is indented)
        indented = ln.x0 > self.margin(ln) + 3 and nl and abs(ln.x0 - nl[-1].x0) > 1
        if nl and (MARK.match(ln.text) or indented or self.short(nl[-1])):
            self.flush_notes()
        self.note_lines.append(ln)

    def flush_notes(self):
        if self.note_lines:
            text = self.j.join([x.text for x in self.note_lines])
            for b in self.notes_target:
                b.items[-1]["notes"].append(text)
            if not self.notes_target:
                self.unplaced += [x.text for x in self.note_lines]
        self.note_lines = []

    # paragraphs
    def flush(self):
        if self.note_lines:
            self.flush_notes()
        if not self.para:
            return
        lines, self.para = self.para, []
        text = self.j.join([x.text for x in lines])
        # "For pM, see page 8." is the general pM rule, applied to every site
        text = PM_RULE.sub("", text).strip()
        if not text:
            return
        if self.in_notes or text.startswith(ov.NOTE_CONTINUES.get(self.name, ("\0",))):
            for b in self.notes_target:
                b.items[-1]["notes"].append(text)
            return
        if self.yp:
            for b in self.ctx_blocks(True, "N", lines[0].page):
                b.items.append({"p": text})
            return
        kind_hint, self.para_kind = self.para_kind, ""
        if self.state == "anat":
            self.anat.items.append({"p": text})
            return
        m = CORRESPOND.match(text)
        if m:
            self.correspondence(text, m)
            return
        if text.startswith("Histological examination") or kind_hint == "N":
            for p in self.ctx:
                self.intros.setdefault((p, "N"), []).append(text)
            return
        if text.startswith("See ") and self.state == "path":
            kind = "N" if " pN" in text else "T" if " pT" in text else ""
            for p in self.ctx:
                if (self.name, p, kind) not in ov.REFERENCES:
                    raise SourceError(f"{self.name}/{p}: reference without a map: {text}")
                self.intros.setdefault((p, kind), []).append(text)
                self.corr[(p, kind)] = "ref"
            return
        if self.kind == "H":
            for b in self.ctx_blocks(True, "H", lines[0].page):
                b.items.append({"p": text})
            return
        if self.state == "clin" and self.kind:
            if text.startswith(ov.CLINICAL_TEXTS.get(self.name, ("\0",))):
                for b in self.ctx_blocks(False, self.kind, lines[0].page):
                    b.items.append({"p": text})
                return
            where = f"c{self.kind} list, p. {lines[0].page}"
            self.hidden += [(p, f"text not shown ({where}): {text}") for p in self.ctx]
            return
        if self.state == "path":
            kind = self.fresh or mentioned(text)
            if kind:
                for p in self.ctx:
                    self.intros.setdefault((p, kind), []).append(text)
                return
            self.unplaced.append(text)

    def correspondence(self, text: str, m: re.Match):
        kinds = re.findall(r"p([TNM])", m.group(1))
        sentence_end = text.index(".", m.end()) + 1
        rest = text[sentence_end:].strip()
        rest = PM_RULE.sub("", rest).strip()
        cross = "nasopharynx" in m.group(2) or "except" in text[:sentence_end]
        for p in self.ctx:
            for k in kinds:
                if cross:
                    if (self.name, p, k) not in ov.REFERENCES:
                        raise SourceError(f"{self.name}/{p}: reference without a map: {text}")
                    self.corr[(p, k)] = "ref"
                    self.intros.setdefault((p, k), []).append(text[:sentence_end])
                else:
                    self.corr[(p, k)] = text[:sentence_end]
            if rest:
                # one category named: the text goes to that block ("The pN categories are
                # based on ..." after a pT sentence goes to pN); several: above the part
                target = (mentioned(rest) or kinds[0]) if len(kinds) == 1 else ""
                self.intros.setdefault((p, target), []).append(rest)


def _text(words) -> str:
    return join_words(words)


def mentioned(text: str) -> str:
    """The one category (T/N/M) a text names as pT/pN/pM, or ""."""
    kinds = set(re.findall(r"\bp([TNM])\b", text))
    return kinds.pop() if len(kinds) == 1 else ""


def assign_levels(items: list, margins: dict) -> None:
    """Rows carry their indent (offset from the page margin); turn indents into levels 0..n.
    Indents within 5pt are one level (pages and tables differ by up to 4pt; levels are 9pt or
    more apart)."""
    rows = [it for it in items if isinstance(it, Row) and isinstance(it.level, float)]
    steps: list[float] = []
    for off in sorted(r.level for r in rows):
        if not steps or off - steps[-1] > 5:
            steps.append(off)
    for r in rows:
        # each step is the smallest indent of its level: a row is at the last step it reaches
        r.level = max(k for k, st in enumerate(steps) if r.level >= st - 0.5)


# --- p blocks ---------------------------------------------------------------------------------------


def rename_label(label: str) -> str:
    label = label.rstrip(":")
    if label[0] in "cC":
        return "p" + label[1:]
    if label[0] == "p":
        return label
    return "p" + label


def rename_text(text: str, log: list[str]) -> str:
    new = LABEL_IN_TEXT.sub(r"p\1", text)
    if new != text:
        log.append(f"renamed in text: {text!r} -> {new!r}")
    return new


def finish_items(items: list, j: Joiner, rename: bool, log: list[str]) -> list:
    out = []
    for it in items:
        if isinstance(it, Row):
            d = j.definition(it.lines)
            row = {"c": it.c, "d": d, "l": it.level}
            if it.x:
                row["x"] = j.join(it.x)
                row["n"] = it.joined
            if it.xcol:
                row["x"] = j.join(it.xcol)
            if rename:
                new = LABEL_IN_TEXT.sub(r"p\1", rename_label(it.c))  # "T3 and/or cN1"
                if not re.match(r"^c[TNM]", it.c) or it.c.endswith(":"):
                    log.append(f"label printed without c: {it.c} -> {new}")
                row["c"] = new
                row["d"] = rename_text(d, log)
            out.append(row)
        elif "notes" in it:
            notes = [rename_text(n, log) if rename else n for n in it["notes"]]
            if notes:
                out.append({"notes": notes})
        elif "table" in it:
            t = it["table"]
            out.append({"table": {"cols": ["", *t["names"]], "rows": t["rows"]}})
        else:
            out.append(dict(it))
    return out


def table_cols(t: dict | None) -> list[str] | None:
    """Column headers of a category table with an extra column: [label, extra, definition]."""
    if not t or not any(is_extra(n) for n in t["names"]):
        return None
    names = t["names"]
    extra = next(n for n in names if is_extra(n))
    first = names[0] if not is_extra(names[0]) else ""
    last = next((n for n in names if n.lower().startswith("definition")), "")
    return [first, extra, last]


def rename_heading(h: str) -> str:
    return re.sub(r"^c?([TNM]) – ", r"p\1 – ", h)


def notes_in(block: Block) -> list[str]:
    return [n for it in block.items if isinstance(it, dict) for n in it.get("notes", [])]


def clinical_m_notes(sp: SiteParser, part: str, log: list[str]) -> dict[str, list[str]]:
    """Notes printed after the clinical M list, by the p block they are shown under."""
    out: dict[str, list[str]] = {"T": [], "M": []}
    block = sp.blocks.get((part, False, "M"))
    kind = "M"
    for note in notes_in(block) if block else []:
        mark = re.match(r"<sup>(\w)</sup>", note)
        if mark:  # a paragraph without a mark belongs to the note above it
            kind = "T" if mark[1] in ov.M_NOTES_OF_T.get(sp.name, ()) else "M"
        out[kind].append(rename_text(note, log))
    return out


def hidden_notes(sp: SiteParser, part: str, used: set) -> list[str]:
    """Review lines for the notes of the part's blocks that are not shown on the site."""
    return [
        f"note not shown ({'p' if path else 'c'}{kind} list, p. {min(block.pages)}): {note}"
        for (p, path, kind), block in sp.blocks.items()
        if p == part and (path, kind) not in used
        for note in notes_in(block)
    ]


def build_site(sp: SiteParser, built: dict, review: list[str]) -> dict:
    j = sp.j
    site = {"name": sp.name, "page": sp.lines[0].page if sp.lines else 0, "blocks": [], "parts": []}
    if sp.anat:
        site["blocks"].append({"h": sp.anat.h, "items": finish_items(sp.anat.items, j, False, [])})
    review.append(f"== {sp.name}")
    for part in sp.parts:
        log: list[str] = []
        blocks = []
        name = part or "(whole site)"
        used: set[tuple[bool, str]] = set()  # (pathological, kind) of the blocks shown
        own_m = sp.blocks.get((part, True, "M"))
        own_m = own_m if own_m and any(isinstance(x, Row) for x in own_m.items) else None
        m_notes = {} if own_m else clinical_m_notes(sp, part, log)
        for kind in "TN":
            sep = sp.blocks.get((part, True, kind))
            intro = sp.intros.get((part, kind), [])
            how = ""
            if sep and any(isinstance(x, Row) for x in sep.items):
                h = sp.heads.get((part, True, kind)) or rename_heading(
                    sp.heads.get((part, False, kind), "")
                )
                items = finish_items(sep.items, j, False, log)
                used.add((True, kind))
                cols = table_cols(sep.table)
                how = f"separate p list (p. {min(sep.pages)})"
            elif sp.corr.get((part, kind)) == "ref":
                ref_site, ref_part = ov.REFERENCES[(sp.name, part, kind)]
                ref = built[(ref_site, ref_part)]
                src = next(b for b in ref if b["h"].startswith("p" + kind))
                h = (
                    sp.heads.get((part, True, kind))
                    or rename_heading(sp.heads.get((part, False, kind), ""))
                    or src["h"]
                )
                items = [dict(x) for x in src["items"] if "p" not in x]
                cols = src.get("cols")
                how = f"list of {ref_site} / {ref_part} (book reference)"
            elif (part, kind) in sp.corr:
                clin = sp.blocks.get((part, False, kind))
                if not clin:
                    raise SourceError(f"{sp.name}/{name}: p{kind} corresponds but no c{kind} list")
                h = rename_heading(sp.heads.get((part, False, kind), ""))
                items = finish_items(clin.items, j, True, log)
                used.add((False, kind))
                if sep and notes_in(sep):  # Breast: a note under the pT heading, no pT list
                    items.append({"notes": notes_in(sep)})
                    used.add((True, kind))
                cols = table_cols(clin.table)
                how = f"renamed from c{kind} (p. {min(clin.pages)}): {sp.corr[(part, kind)]}"
            elif intro and sp.heads.get((part, True, kind)):
                # "Not applicable for brain and spinal cord tumours." under its own heading
                h, items, cols = sp.heads[(part, True, kind)], [], None
                how = "text only, no categories"
            else:
                if intro:
                    raise SourceError(f"{sp.name}/{name}: text for p{kind} but no list: {intro}")
                review.append(f"  {name}: no p{kind} in the book")
                continue
            if not h:
                raise SourceError(f"{sp.name}/{name}: no heading for p{kind}")
            items = [{"p": t} for t in intro] + items
            if m_notes.get(kind):
                items.append({"notes": m_notes[kind]})
            blocks.append({"h": h, **({"cols": cols} if cols else {}), "items": items})
            review.append(f"  {name}: {h}: {how}")
        # pM: the site's own pM list, else page 8 + sub-categories of cM1
        if own_m:
            used.add((True, "M"))
            h = sp.heads.get((part, True, "M")) or rename_heading(
                sp.heads.get((part, False, "M"), "")
            )
            items = [{"p": t} for t in sp.intros.get((part, "M"), [])]
            items += finish_items(own_m.items, j, False, log)
            cols = table_cols(own_m.table)
            blocks.append({"h": h, **({"cols": cols} if cols else {}), "items": items})
            review.append(f"  {name}: {h}: separate p list (p. {min(own_m.pages)})")
        else:
            if sp.intros.get((part, "M")):
                raise SourceError(f"{sp.name}/{name}: text for pM: {sp.intros[(part, 'M')]}")
            clin_m = sp.blocks.get((part, False, "M"))
            subs = []
            if clin_m:
                # by label: some sites print them without an indent (Ovary, Urinary Bladder)
                subs = [x for x in clin_m.items if isinstance(x, Row) and M1_SUB.match(x.c)]
            items = [dict(x) for x in sp.pm["items"] if "notes" not in x]
            cols = None
            m1 = (
                next((x for x in clin_m.items if isinstance(x, Row) and x.c in ("cM1", "M1")), None)
                if clin_m
                else None
            )
            m1_text = j.definition(m1.lines) if m1 else ""
            if sp.name in ov.M1_TEXTS:
                if m1_text in ("", "Distant metastasis"):
                    raise SourceError(f"{sp.name}/{name}: no text of its own under cM1")
                items[0]["d"] += "\n" + m1_text
                cols = table_cols(clin_m.table)
                if cols:
                    items[0]["x"] = j.join(m1.xcol)
                log.append(f"cM1 text shown under pM1: {m1_text}")
            elif m1_text and m1_text != "Distant metastasis":
                log.append(f"cM1 text not shown (p. {min(clin_m.pages)}): {m1_text}")
            for s in subs:
                new = rename_label(s.c)
                items.append({"c": new, "d": j.definition(s.lines), "l": max(s.level, 1)})
                log.append(f"pM sub-category {s.c} -> {new}")
            items += [dict(x) for x in sp.pm["items"] if "notes" in x]
            used.add((False, "M"))
            if m_notes["M"]:
                items.append({"notes": m_notes["M"]})
            blocks.append({"h": sp.pm["h"], **({"cols": cols} if cols else {}), "items": items})
            review.append(
                f"  {name}: {sp.pm['h']}: page 8"
                + (f" + {len(subs)} sub-categories of cM1" if subs else "")
            )
        # user decisions: Testis S – Serum Tumour Markers, Retinoblastoma H classification
        for kind in "SH":
            extra = sp.blocks.get((part, True, kind))
            if extra:
                used.add((True, kind))
                h = sp.heads[(part, True, kind)]
                blocks.append({"h": h, "items": finish_items(extra.items, j, False, log)})
                review.append(f"  {name}: {h}: as printed")
        intro = sp.intros.get((part, ""), [])
        entry = {"name": part, "intro": intro, "blocks": blocks}
        if not intro:
            del entry["intro"]
        site["parts"].append(entry)
        built[(sp.name, part)] = blocks
        texts = [text for p, text in sp.hidden if p == part]
        for x in log + texts + hidden_notes(sp, part, used):
            review.append(f"    {x}")
    return site


def add_figure(site: dict, name: str, figure: dict, review: list[str]) -> None:
    """Put the figure after the text that names it: "... in this section (Figure 1)."."""
    found = [
        (b["items"], i)
        for p in site["parts"]
        for b in p["blocks"]
        for i, it in enumerate(b["items"])
        if f"({name})" in it.get("p", "")
    ]
    if len(found) != 1:
        raise SourceError(f"{site['name']}: {name} is named in {len(found)} texts, not in one")
    items, i = found[0]
    items.insert(i + 1, {"grid": figure})
    review.append(f"    {name}: shown as a table")


def read_brackets(page) -> list[tuple[float, float]]:
    """(top, bottom) of the brackets drawn left of the second column of anatomical sites."""
    return sorted(
        (c["top"], c["bottom"])
        for c in page.curves
        if not c["fill"] and c["x0"] > ov.SECOND_COLUMN_X and c["x1"] - c["x0"] < 20
    )


def read_pm(pdf, j: Joiner) -> dict:
    lines = page_lines(pdf.pages[PM_PAGE + PAGE_OFFSET - 1], PM_PAGE)
    i = next(k for k, ln in enumerate(lines) if ln.text.startswith("pM – "))
    h = lines[i].text
    row = lines[i + 1]
    note = next(ln for ln in lines[i + 2 : i + 5] if ln.text.startswith("* pM0"))
    if not (row.words[0].text == "pM1" and note.text.startswith("* pM0 and pMX")):
        raise SourceError("page 8: pM rule not found where expected")
    return {
        "h": h,
        "items": [
            {"c": "pM1", "d": j.join([_text(row.words[1:])]), "l": 0},
            {"notes": [note.text]},
        ],
    }


def read_tnm(pdf_path: Path, errata_path: Path | None = None) -> tuple[dict, list[str]]:
    """Return (tnm.json data, review list lines). Without the errata PDF: the book as printed."""
    errata = tnm_errata.Errata(errata_path) if errata_path else None
    with pdfplumber.open(pdf_path) as pdf:
        contents = read_contents(pdf)
    all_lines = read_pages(pdf_path, 1, 252)
    j = Joiner(vocabulary(all_lines))
    with pdfplumber.open(pdf_path) as pdf:
        pm = read_pm(pdf, j)
        figures = {
            site: (name, read_figure(pdf.pages[p + PAGE_OFFSET - 1], p, name))
            for site, (p, name) in ov.FIGURES.items()
        }
        brackets = {
            site: read_brackets(pdf.pages[p + PAGE_OFFSET - 1])
            for site, p in ov.BRACKET_PAGES.items()
        }
    by_page: dict[int, list[Line]] = {}
    for ln in all_lines:
        by_page.setdefault(ln.page, []).append(ln)
    systems = []
    review: list[str] = []
    built: dict = {}
    unplaced: list[str] = []
    for si, system in enumerate(contents):
        if system["name"] not in ov.SYSTEMS:
            continue
        nxt = contents[si + 1]["page"] if si + 1 < len(contents) else 253
        # a system without sites in the contents (Breast Tumours, Brain...) is one site
        sites = system["sites"] or [{"name": system["name"], "page": system["page"]}]
        out_sites = []
        for k, site in enumerate(sites):
            last = (sites[k + 1]["page"] if k + 1 < len(sites) else nxt) - 1
            lines = [ln for p in range(site["page"], last + 1) for ln in by_page.get(p, [])]
            sp = SiteParser(site["name"], lines, j, pm)
            sp.run()
            sp.join_rows(brackets.get(site["name"], []))
            unplaced += [f"{site['name']}: {t}" for t in sp.unplaced]
            out_sites.append(build_site(sp, built, review))
            if site["name"] in figures:
                add_figure(out_sites[-1], *figures[site["name"]], review)
            if errata:  # in place: a list that another site points to is corrected there too
                errata.apply(out_sites[-1])
        systems.append({"name": system["name"], "sites": out_sites})
    if unplaced:
        raise SourceError("unplaced lines in Pathological sections:\n  " + "\n  ".join(unplaced))
    if errata:
        review += errata.finish(systems)
    review.append("== line-end hyphens")
    review += [f"  {x}" for x in sorted(set(j.log))]
    return {"systems": systems}, review
