"""Official UICC errata for the TNM 9th edition, applied to the built site pages (SPEC "Data").

The table below says, for every item of the errata PDF, what it changes on the site, or why it
changes nothing there. No wording can come from anywhere but the two UICC documents:
- `old` must stand in the book's text at that place exactly once, and in the item's "Currently";
- the corrected text must stand in the item's "Correction" (without its crossed-out words);
- an item of the PDF that is not in the table, or a "not shown" item whose text is on the site
  after all, stops the build.
Texts are compared without spaces, hyphens and footnote marks: the errata prints "2cm" for the
book's "2 cm" and leaves the marks out. Only the corrected words are replaced, so the book's
marks and spacing stay.

Category labels are shown as p, like everywhere (cT4a -> pT4a). A c label written inside a
corrected sentence is kept: the errata puts it there on purpose ("considered cN0 instead of
NX", "ground glass nodule for cTis (AIS). For pTis (AIS), ...").
"""

import re
from dataclasses import dataclass
from pathlib import Path

import pdfplumber

from pathguide.icdo import SourceError
from pathguide.tnm_pdf import page_lines


@dataclass(frozen=True)
class Edit:
    site: str
    block: str  # "pT", "pN": the block with this category heading; or its whole heading
    place: str  # a category label, or "note"
    old: str = ""  # words of the book to replace; "" = something is added
    new: str = ""  # "" = the whole note `old` is removed
    part: str = ""  # part of the site
    before: str = ""  # added note: goes before the note that starts so
    after: str = ""  # added category: goes after this one
    column: str = ""  # added category: its FIGO stage
    quoted: str = ""  # what the errata quotes as "Currently" where the book prints `old`


NET = "Well-Differentiated Neuroendocrine Tumours of the Gastrointestinal Tract"
NET_COLON = "Colon and Rectum (C18-C20 excluding C18.1)"
NET_PANCREAS = "Pancreas (C25)"
SKIN = "Carcinoma of Skin (excluding eyelid, head and neck, perianal, vulva and penis)"
SKIN_HN = "Carcinoma of Skin of the Head and Neck Region"
GIST = "Gastrointestinal Stromal Tumour (GIST)"
LUNG_A = "<sup>a</sup> "

# Errata item (book page, line as printed) -> its corrections on the site.
APPLIED: dict[str, list[Edit]] = {
    "p 19 line 20": [
        Edit(
            "Oral Cavity and Mucosal Lip",
            "pT",
            "pT4a",
            "cortical bone (with involvement of spongiosa/spongy bone) of the",
            "cortical bone of the",
        )
    ],
    "page 50, line 23": [
        Edit(
            "Salivary Glands",
            "pT",
            "pT3",
            # The book and the errata's "Currently" differ here: both are checked, each in its
            # own document. The errata's mark 1 is the book's *: the same note.
            "gross extraparenchymal or adjacent site mucosal/soft tissue extension beyond site"
            " without structural involvement",
            "gross extraparenchymal extension in major salivary glands*.",
            quoted="gross extraparenchymal extension in major salivary glands, or adjacent soft"
            " tissue extension beyond the site without structural involvement.",
        ),
        Edit(
            "Salivary Glands",
            "pT",
            "note",
            "does not constitute extraparenchymal extension for classification purposes.",
            "does not constitute extraparenchymal extension for classification purposes."
            " Extraparenchymal extension only applies to major salivary glands, as minor salivary"
            " glands do not arise in parenchymous organs or organs with parenchymous tissue.",
        ),
    ],
    "page 53, line 27": [  # the errata strikes out "capsule"
        Edit(
            "Thyroid Gland",
            "pT",
            "pT4a",
            "beyond the thyroid capsule and",
            "beyond the thyroid and",
        )
    ],
    "P 103 line 13": [
        Edit(
            NET,
            "pT",
            "pT1",
            "no greater than 2 cm in size",
            "less than or equal to 2 cm in greatest dimension",
            part=NET_COLON,
        ),
        Edit(
            NET,
            "pT",
            "pT1a",
            "less than 1 cm in size",
            "less than or equal to 1 cm in greatest dimension",
            part=NET_COLON,
        ),
        Edit(
            NET,
            "pT",
            "pT1b",
            "1 or 2 cm in size",
            "more than 1 cm but less than or equal to 2 cm in greatest dimension",
            part=NET_COLON,
        ),
        Edit(
            NET,
            "pT",
            "pT2",
            "greater than 2 cm in size",
            "greater than 2 cm in greatest dimension",
            part=NET_COLON,
        ),
    ],
    "p 104 line 25": [
        Edit(
            NET,
            "pT",
            "pT2",
            "but less than 4 cm",
            "but less than or equal to 4 cm",
            part=NET_PANCREAS,
        ),
        Edit(
            NET,
            "pT",
            "pT3",
            "or tumour invading duodenum or bile duct.",
            "or invading duodenum, ampulla of Vater or bile duct",
            part=NET_PANCREAS,
        ),
    ],
    "p 111 line 13": [
        Edit("Lung", "pT", "note", new="General", before=LUNG_A),
        Edit(
            "Lung",
            "pT",
            "note",
            new="For non-mucinous lung adenocarcinomas, tumour size for the clinical T category is"
            " based on the size of the solid component seen on CT at lung windows (continuous thin"
            " section thickness, ≤1.5 mm) for part-solid nodules. At pathological assessment, if a"
            " nonmucinous adenocarcinoma has both lepidic and invasive components, the size of the"
            " invasive part is used for determining the pathological T category. For other tumour"
            " types, including invasive mucinous adenocarcinomas, the total tumour size is used"
            " both radiologically and pathologically in determination of the size descriptor of"
            " the T category.",
            before=LUNG_A,
        ),
        Edit("Lung", "pT", "note", new="Specific", before=LUNG_A),
        Edit(
            "Lung",
            "pT",
            "note",
            "squamous carcinoma in situ – Tis (SCIS).",
            "squamous carcinoma in situ – Tis (SCIS). Adenocarcinoma in situ by CT imaging should"
            " show a pure ground glass nodule ≤3.0 cm for cTis (AIS). For pTis (AIS), the tumor"
            " should be of pure lepidic growth without any invasion with a total size ≤3.0 cm,"
            " thus having an invasive size of 0 cm.",
        ),
        Edit(
            "Lung",
            "pT",
            "note",
            "not more than 5 mm invasion in greatest dimension in any one focus.",
            "not more than 0.5 cm invasion in greatest dimension.",
        ),
        Edit(
            "Lung",
            "pT",
            "note",
            "Invasive mucinous adenocarcinomas should be staged as other invasive adenocarcinomas,"
            " i.e., only the invasive size being used as the T descriptor (regardless of the"
            " extent of the lepidic component).",
        ),
    ],
    "p 130 line 7": [
        Edit(
            GIST, "pN", "note", "could be considered N0 instead", "could be considered cN0 instead"
        )
    ],
    "p 135 line 29": [Edit(SKIN, "pT", "note", "caliber", "calibre")],
    "p 140 - line 10": [
        Edit(
            SKIN_HN,
            "pN",
            "note",
            new="Pathological extranodal extension (pENE) should only be diagnosed when tumour that"
            " is present within the confines of a lymph node definitively transgresses through the"
            " entire thickness of the lymph node capsule into the surrounding connective tissue,"
            " with or without stromal reaction.",
            before="* Reference",
        ),
        Edit(
            SKIN_HN,
            "pN",
            "note",
            new="A soft tissue deposit should be considered as at least one lymph node with"
            " extranodal extension if it occurs at a site where a regional lymph node would be"
            " expected",
            before="* Reference",
        ),
    ],
    "p 155 line 17": [
        Edit(
            "Breast Tumours",
            "pN",
            "pN3b",
            "internal ipsilateral mammary lymph",
            "ipsilateral internal mammary lymph",
        )
    ],
    "p 161 line 14": [
        Edit(
            "Vulva",
            "pN",
            "pN1b",
            "regional lymph nodes N1c; tumour involvement of regional lymph nodes with extranodal"
            " extension (ENE)",
            "regional lymph nodes",
        ),
        Edit(
            "Vulva",
            "pN",
            "pN1c",
            new="Tumour involvement of regional lymph nodes with extranodal extension",
            after="pN1b",
            column="IIIC",
        ),
    ],
    "p 217 line 18": [
        Edit("Retinoblastoma", "Heritable Trait Classification (H)", "HX", "RB!", "RB1")
    ],
}

STAGES = "stage table"
LYMPHOMA = "lymphomas are not on the site"

# Errata item -> (why it changes nothing on the site, words of the item that must not be there).
NOT_SHOWN: dict[str, tuple[str, str]] = {
    "Throughout": ("the prefix c of clinical categories; the site shows p labels", ""),
    "p 7 line 14 & 15": ("introduction", "Sentinel lymph node metastasis"),
    "p 19 line 32": ("figure", "Red solid arrow"),
    "p 27 line 29": (STAGES, "Stage I T0"),
    "p 28 line 30": (STAGES, "Stage I T0"),
    "p 46 line 19": (STAGES, "Stage II T0"),
    "p 48 line 2": ("ICD-O line under the site title", "ICD-O-4 C00-06"),
    "p 50 line 2": ("ICD-O line under the site title", "ICD-O-4 C00-C14"),
    "p 51 line 5": (
        "clinical N list; the site shows the separate pN list",
        "ipsilateral lymph node(s) without unequivocal imaging-detected",
    ),
    "p 64, line 9": (STAGES, "Stage III a"),
    "p 114 line 8": ("introductory text", "Staging Project"),
    "p 126 line 28": ("Regional Lymph Nodes text", "either clinically or pathologically"),
    # "missing the black line": the bar in the margin that marks what is new in the 9th edition
    "p 133 line 7": ("change bar in the margin", ""),
    "p 138 - lines 11 and 12": ("change bar in the margin", ""),
    "p 141 line 8": ("Rules of Classification", "Melanoma of the eyelid"),
    "p 162": ("reference", "Olawaiye"),
    "p 167 line 15": (STAGES, "Stage IIIB"),
    "p 189 line 3": (STAGES, "Clinical Stage"),
    "p 206 line 6&7": ("clinical M list; pM1 is from page 8", "distance metastasis"),
    "p 232 line 15": (LYMPHOMA, "Cutaneous Lymphoma"),
    "p 234 line 16": (LYMPHOMA, "Clone negative"),
    "p 235 line 11": (LYMPHOMA, "imaging criteria"),
    "p 236 line 14": (LYMPHOMA, "Any T N3 M0 Any B"),
}

ITEM = re.compile(
    r"^(Throughout(?=:)|(?:page|[pP]) \d+(?:,? (?:- )?lines? \d+(?: ?(?:&|and) ?\d+)?)?)(.*)$"
)
SEGMENT = re.compile(r"^(Currently|Correction|Correct|Clarification)\b:?(.*)$")
HEADER = re.compile(r"^(?:Errata August 21, 2026|\d{1,2})$")


def norm(text: str) -> str:
    """Compare without spaces, hyphens and footnote marks ("pancreas, <sup>b</sup> more")."""
    text = re.sub(r",?\s*<sup>.*?</sup>", "", text)
    return re.sub(r"[\s\-\u2010\u2011\u00ad*]+", "", text)


def without_struck_text(page):
    """The page without its crossed-out words ("thyroid ~~capsule~~"): the PDF keeps their
    letters and draws a thin bar through the middle of them (an underline is lower)."""
    bars = [r for r in page.rects + page.lines if r["width"] > 2 and r["height"] < 1.5]

    def struck(c: dict) -> bool:
        middle = (c["x0"] + c["x1"]) / 2
        height = c["bottom"] - c["top"]
        return any(
            b["x0"] <= middle <= b["x1"]
            and 0.3 < ((b["top"] + b["bottom"]) / 2 - c["top"]) / height < 0.7
            for b in bars
        )

    return page.filter(lambda o: o["object_type"] != "char" or not struck(o))


def read_items(path: Path) -> dict[str, dict[str, str]]:
    """{item: {"all": ..., "old": "Currently" text, "new": "Correction" text, "page": errata page}}."""
    items: dict[str, dict[str, list[str]]] = {}
    pages: dict[str, int] = {}
    item, segment = None, ""
    with pdfplumber.open(path) as pdf:
        for n, page in enumerate(pdf.pages, start=1):
            for line in page_lines(without_struck_text(page), n, right=float(page.width)):
                text = line.text
                if HEADER.match(text):
                    continue
                if m := ITEM.match(text):
                    if m[1] in items:
                        raise SourceError(f"errata: two items named {m[1]!r}")
                    item = items[m[1]] = {"all": [m[2]], "old": [], "new": []}
                    pages[m[1]] = n
                    segment = ""
                    continue
                if item is None or line.bold:
                    continue  # the list of versions on the first page; a section heading
                if m := SEGMENT.match(text):
                    segment = "old" if m[1] == "Currently" else "new"
                    text = m[2]
                item["all"].append(text)
                if segment:
                    item[segment].append(text)
    out = {}
    for name, texts in items.items():
        if not texts["old"] and not texts["new"]:  # "Add Note as below": all of it is new
            texts["new"] = texts["all"]
        out[name] = {k: norm(" ".join(v)) for k, v in texts.items()}
        out[name]["page"] = str(pages[name])
    return out


class Errata:
    """The errata PDF with the table: apply() per site, then finish() for the whole book."""

    def __init__(self, path: Path):
        self.items = read_items(path)
        known = [*APPLIED, *NOT_SHOWN]
        if sorted(known) != sorted(self.items):
            extra = sorted(set(self.items) - set(known))
            gone = sorted(set(known) - set(self.items))
            raise SourceError(f"errata: not in the table: {extra}; not in the PDF: {gone}")
        self.log: dict[str, list[str]] = {}
        self.done: set[Edit] = set()

    def apply(self, site: dict) -> None:
        for item, edits in APPLIED.items():
            for e in edits:
                if e.site == site["name"]:
                    self._edit(item, e, site)
                    self.done.add(e)

    def _edit(self, item: str, e: Edit, site: dict) -> None:
        where = " | ".join(x for x in (e.site, e.part, e.block, e.place) if x)
        parts = [p for p in site["parts"] if p["name"] == e.part]
        blocks = [
            b
            for p in parts
            for b in p["blocks"]
            if b["h"] == e.block or b["h"].startswith(e.block + " – ")
        ]
        if len(blocks) != 1:
            raise SourceError(f"errata {item}: place not found: {where}")
        rows = blocks[0]["items"]
        note_lists = [it["notes"] for it in rows if "notes" in it]

        if not e.old and e.place == "note":
            at = [(ns, i) for ns in note_lists for i, n in enumerate(ns) if n.startswith(e.before)]
            self._one(item, where, e.before, len(at))
            self._corrected(item, where, e.new, e.new)
            at[0][0].insert(at[0][1], e.new)
            self._note(item, where, f"added: {e.new}")
            return
        if not e.old:
            at = [i for i, it in enumerate(rows) if it.get("c") == e.after]
            self._one(item, where, e.after, len(at))
            printed = f"c{e.place[1:]} {e.column} {e.new}"  # the errata's row, label with c
            self._corrected(item, where, printed, printed)
            row = {"c": e.place, "d": e.new, "l": rows[at[0]]["l"]}
            rows.insert(at[0] + 1, {**row, "x": e.column} if e.column else row)
            self._note(item, where, f"added: {e.new}")
            return

        # where the text stands: (container, key)
        if e.place == "note":
            spots = [(ns, i) for ns in note_lists for i in range(len(ns))]
        else:
            spots = [(it, "d") for it in rows if it.get("c") == e.place]
        found = [(box, key) for box, key in spots for _ in range(box[key].count(e.old))]
        self._one(item, where, e.old, len(found))
        if norm(e.quoted or e.old) not in self.items[item]["old"]:
            raise SourceError(f'errata {item}: not in its "Currently": {e.quoted or e.old!r}')
        box, key = found[0]
        if not e.new:
            if box[key] != e.old:
                raise SourceError(f"errata {item}: not a whole note ({where}): {e.old!r}")
            if norm(e.old) in self.items[item]["new"]:
                raise SourceError(f'errata {item}: still in its "Correction": {e.old!r}')
            del box[key]
            self._note(item, where, f"removed: {e.old}")
            return
        text = box[key].replace(e.old, e.new)
        self._corrected(item, where, e.new, text)
        box[key] = text
        self._note(item, where, f"{e.old!r} -> {e.new!r}")
        if e.quoted:
            self._note(item, where, f"the errata quotes another text of the book: {e.quoted!r}")

    def _one(self, item: str, where: str, text: str, n: int) -> None:
        if n != 1:
            raise SourceError(
                f"errata {item}: found {n} times in the book, not once: {where}: {text!r}"
            )

    def _corrected(self, item: str, where: str, new: str, result: str) -> None:
        """The new words are in the item's Correction, and so is the whole corrected text, or
        (the errata quotes only a few words) all of the Correction is in the corrected text."""
        source, whole = self.items[item]["new"], norm(result)
        # capitals aside: the errata quotes "Constitutional RB1" from the middle of a sentence
        a, b = source.lower(), whole.lower()
        if norm(new) not in source or not (b in a or a in b):
            raise SourceError(f'errata {item}: not in its "Correction" ({where}): {result!r}')

    def _note(self, item: str, where: str, text: str) -> None:
        self.log.setdefault(item, []).append(f"{where}: {text}")

    def finish(self, systems: list[dict]) -> list[str]:
        """Checks over the whole book; the review list lines, one status per errata item."""
        left = [e for edits in APPLIED.values() for e in edits if e not in self.done]
        if left:
            raise SourceError(f"errata: sites not found: {sorted({e.site for e in left})}")
        texts = {s["name"]: norm(" ".join(_strings(s))) for sy in systems for s in sy["sites"]}
        out = ["== UICC errata of 21 August 2026"]
        for item, seg in self.items.items():
            ref = f"{item} (errata p. {seg['page']})"
            if item in APPLIED:
                out.append(f"  {ref}: applied")
                out += [f"    {x}" for x in self.log[item]]
                continue
            reason, words = NOT_SHOWN[item]
            if norm(words) not in seg["all"]:
                raise SourceError(f"errata {item}: these words are not in it: {words!r}")
            on = [name for name, text in texts.items() if words and norm(words) in text]
            if on:
                raise SourceError(f"errata {item}: marked as not shown, but on the site: {on}")
            out.append(f"  {ref}: not shown on the site ({reason})")
        return out


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from _strings(v)
