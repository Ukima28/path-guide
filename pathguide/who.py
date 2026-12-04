"""WHO group.docx -> site/data/who.json: systems -> sections -> tree of headings and entities.

The docx has no Word styles. The tree comes from the layout of each line (see SPEC "WHO groups
viewer" and "Data"):

- System: the chapter heading ("ICD-O morphological coding of ..."); five chapters have none,
  their start is their first section heading. Names of systems are ours (SPEC list).
- Section: "ICD-O coding of ...", "WHO classification of ...".
- A line is a code line when it starts with the code column: a code as printed (`81400/3`,
  `8052F/0`, `9860/0*`) or `n/a`, `None`, `Multiple`, followed by spaces and the name.
- Rank of a line (smaller = higher in the tree; a line nests under the nearest previous line of
  a smaller rank):
    1 bold heading, 2 plain heading, 3 italic heading,
    4 entity, 5 subtype.
  Two layouts of the code column exist:
    "gap" chapters (Digestive ... Paediatric, CNS): the name is pushed right by non-breaking
      spaces: a short gap = entity, a long gap (or a second indent after the gap) = subtype;
      lines without a code are indented: ~20 spaces = entity, ~30 or more = subtype.
    "lead" chapters (Thoracic, Female genital, Soft tissue and bone, Breast): one space after
      the code; a subtype starts with ~6 spaces; a plain line without a code is an entity.
- Where the source does not mark the level (Eye, Skin: plain headings only), the headings are
  all rank 2: one level, no guessing (user decision).
- An indented, fully italic line without a code is a subgroup (rank 3.5) up to the next blank
  line; followed by subtypes it is a label inside the entity above (rank 4.5) (user decision).
- "lead" chapters: a heading followed directly by subtypes is an entity without a code.
- A line without a code column that still contains something code-like fails the build.

Text and codes are kept exactly (surrounding whitespace trimmed). Italic parts of entity names
(gene symbols) are kept as character ranges; heading formatting only gives the rank.
Every non-empty paragraph must be placed or skipped by a rule, else the build fails.
"""

import itertools
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from pathguide.icdo import SourceError

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
NBSP = chr(0xA0)  # no-break space, written this way so it stays visible
WS = NBSP + " \t"

# (system name shown in the viewer, text of its first line, is that line a section heading,
#  layout, label of a first section that has no heading in the source)
SYSTEMS = [
    ("Digestive", "ICD-O morphological coding of digestive system tumours", False, "gap", None),
    ("Eye and orbit", "ICD-O coding of eye and orbit tumours", True, "gap", None),
    ("Skin", "ICD-O coding of skin tumours", True, "gap", None),
    (
        "Haematolymphoid",
        "ICD-O morphological coding of haematolymphoid tumours",
        False,
        "gap",
        None,
    ),
    ("Head and neck", "ICD-O morphological coding of head and neck tumours", False, "gap", None),
    (
        "Endocrine and neuroendocrine",
        "ICD-O morphological coding of endocrine and neuroendocrine",
        False,
        "gap",
        None,
    ),
    (
        "Urinary and male genital",
        "ICD-O morphological coding of urinary and male genital tumours",
        False,
        "gap",
        None,
    ),
    (
        "Paediatric",
        "ICD-O morphological coding of paediatric tumours",
        False,
        "gap",
        "Haematolymphoid tumours",  # user decision: no heading in the source
    ),
    ("CNS", "ICD-O morphological coding of central nervous system tumours", False, "gap", None),
    ("Thoracic", "ICD-O morphological coding of thoracic tumours", False, "lead", None),
    (
        "Female genital",
        "WHO morphological coding of tumours of female genital tumours",
        False,
        "lead",
        None,
    ),
    ("Soft tissue and bone", "ICD-O coding of soft tissue and bone tumours", False, "lead", None),
    ("Breast", "ICD-O coding of breast tumours", False, "lead", None),
]

SECTION = re.compile(r"^(ICD-O|WHO) (morphological )?(coding|classification) of ")
# Service lines about the book's table layout (user decision: skipped, counted).
SKIP = [
    re.compile(r"^Please note that the WHO classification of tumour types is more readily"),
    re.compile(rf"^ICD-O-3\.2[{NBSP} ]+ICD-O label \(subtypes are indicated in grey text"),
]
CODE = re.compile(
    rf"^([{WS}]*)(\d{{4}}[0-9A-Z]?/\d[*†]*|n/a|None|Multiple)([{WS}]+)(\S.*)$", re.DOTALL
)
WORD_CODES = ("n/a", "None", "Multiple")  # printed in the code column instead of a code
# Lines whose level the layout gets wrong: exact text -> rank. Never changes text.
RANK_OVERRIDES = {
    # Plain, not indented, but an entity under the italic "Multiple PitNETs" (Endocrine).
    "Multiple synchronous PitNETs/adenomas of distinct lineages: Code as PitNET/adenoma types": 4,
}

HEADING, ENTITY, SUBTYPE = "heading", 4, 5
INDENTED_SUBGROUP = 3.5  # Eye: indented, fully italic, no code; ends at a blank line
SUBTYPE_LABEL = 4.5  # the same, followed by subtypes ("Traditional subtypes:")
# Looks like a code (also a damaged one: "8140/3Adenocarcinoma", "814/3", "8140 /3"): a line
# without a recognised code column must not contain this, else the build fails.
CODE_LIKE = re.compile(rf"\d{{3,5}}[0-9A-Z]?[{WS}]?/[{WS}]?\d|^(n/a|None)[{WS}]")


def read_paragraphs(path: Path) -> list[list[tuple[str, bool, bool]]]:
    """Every paragraph of the docx body as runs (text, bold, italic)."""
    try:
        with zipfile.ZipFile(path) as z:
            body = ET.fromstring(z.read("word/document.xml")).find(f"{W}body")
    except (OSError, KeyError, zipfile.BadZipFile, ET.ParseError) as e:
        raise SourceError(f"{path.name}: cannot read ({e})") from e
    out = []
    for p in body.iter(f"{W}p"):
        runs = []
        for r in p.iter(f"{W}r"):
            rpr = r.find(f"{W}rPr")
            text = "".join(
                (x.text or "") if x.tag == f"{W}t" else "\t" if x.tag == f"{W}tab" else ""
                for x in r
            )
            if text:
                runs.append((text, _on(rpr, "b"), _on(rpr, "i")))
        out.append(runs)
    return out


def _on(rpr, tag: str) -> bool:
    e = rpr.find(f"{W}{tag}") if rpr is not None else None
    return e is not None and e.get(f"{W}val") not in ("0", "false")


def _italic_ranges(runs, start: int, end: int) -> list[list[int]]:
    """Italic character ranges of text[start:end] (relative to start), adjacent runs merged."""
    ranges, pos = [], 0
    for text, _, italic in runs:
        a, b = max(pos, start), min(pos + len(text), end)
        pos += len(text)
        if not italic or a >= b:
            continue
        if ranges and ranges[-1][1] == a - start:
            ranges[-1][1] = b - start
        else:
            ranges.append([a - start, b - start])
    # Italic spaces at the edges of a range carry no meaning: trim them.
    out = []
    for a, b in ranges:
        seg = "".join(t for t, _, _ in runs)[start + a : start + b]
        a2 = a + len(seg) - len(seg.lstrip(WS))
        b2 = b - (len(seg) - len(seg.rstrip(WS)))
        if a2 < b2:
            out.append([a2, b2])
    return out


def classify(runs, layout: str) -> tuple[int, dict] | None:
    """(rank, node) of one line, or None when no rule places it."""
    text = "".join(t for t, _, _ in runs)
    name = text.strip(WS)
    if name in RANK_OVERRIDES:
        start = text.index(name)
        return RANK_OVERRIDES[name], _entity(None, name, runs, start)
    m = CODE.match(text)
    if m and m.group(2) in WORD_CODES and len(m.group(3)) < 3:
        m = None  # a word such as "Multiple symmetrical lipomatosis", not the code column
    if m:
        lead, code, gap, rest = m.groups()
        name = rest.rstrip(WS)
        start = m.start(4)
        if layout == "lead":
            if len(gap) != 1:
                return None
            rank = ENTITY if not lead else SUBTYPE if 4 <= len(lead) <= 8 else None
        else:
            if lead:
                return None
            # A second indent after the gap: "9961/3" + 9 NBSP + space + 8 NBSP + "Primary ...".
            second = re.search(f"{NBSP}{{5,}} {NBSP}{{5,}}", gap)
            column = len(code) + len(gap)
            if second or column >= 24:
                rank = SUBTYPE
            elif column <= 20:
                rank = ENTITY
            else:
                return None
        if rank is None:
            return None
        return rank, _entity(code, name, runs, start)
    if CODE_LIKE.search(name):
        return None
    lead = len(text) - len(text.lstrip(WS))
    visible = [(t, b, i) for t, b, i in runs if t.strip(WS)]
    bold = all(b for _, b, _ in visible)
    italic = all(i for _, _, i in visible)
    start = lead
    if layout == "lead":
        if lead == 0:
            if bold:
                return 1, _heading(name)
            if italic:
                return 3, _heading(name)
            return ENTITY, _entity(None, name, runs, start)
        if 4 <= lead <= 8:
            return SUBTYPE, _entity(None, name, runs, start)
        return None
    if lead == 0:
        return (1 if bold else 3 if italic else 2), _heading(name)
    if 15 <= lead <= 25 and italic:
        return INDENTED_SUBGROUP, _heading(name)
    if 15 <= lead <= 25:
        return ENTITY, _entity(None, name, runs, start)
    if 26 <= lead <= 50:
        return SUBTYPE, _entity(None, name, runs, start)
    return None


def _heading(name: str) -> dict:
    return {"text": name, "heading": True}


def _entity(code, name: str, runs, start: int) -> dict:
    node = {"code": code} if code else {}
    node["text"] = name
    italic = _italic_ranges(runs, start, start + len(name))
    if italic:
        node["italic"] = italic
    return node


def parse(paragraphs) -> tuple[dict, dict]:
    """Paragraphs -> (who.json data, report). Raises SourceError listing unplaced lines."""
    texts = ["".join(t for t, _, _ in runs).strip(WS) for runs in paragraphs]
    starts, pos = [], 0
    for name, first, *_ in SYSTEMS:
        try:
            pos = texts.index(first, pos)
        except ValueError:
            raise SourceError(f"system {name!r}: line {first!r} not found") from None
        starts.append(pos)
        pos += 1
    if any(texts[: starts[0]]):
        raise SourceError("text before the first system")
    systems, unplaced = [], []
    report = {"systems": [], "skipped": 0, "lines": sum(1 for t in texts if t)}
    for k, (name, first, first_is_section, layout, first_label) in enumerate(SYSTEMS):
        a, b = starts[k], starts[k + 1] if k + 1 < len(SYSTEMS) else len(paragraphs)
        system = {"name": name, "title": None if first_is_section else texts[a], "sections": []}
        lines: list = []  # in file order: a section dict, or [rank, node]
        skipped = 0
        for i in range(a if first_is_section else a + 1, b):
            text = texts[i]
            if not text:
                lines.append(None)  # blank line: ends an indented subgroup
                continue
            if any(rx.match(text) for rx in SKIP):
                skipped += 1
            elif SECTION.match(text):
                lines.append({"title": text, "items": []})
            elif (found := classify(paragraphs[i], layout)) is None:
                unplaced.append(f"paragraph {i} ({name}): {text!r}")
            elif not lines and not first_label:
                unplaced.append(f"paragraph {i} ({name}, before any section): {text!r}")
            else:
                if not lines:
                    lines.append({"title": first_label, "label": True, "items": []})
                lines.append(list(found))
        # A heading followed directly by subtypes is an entity without a code (e.g. Thoracic
        # "Adenocarcinoma in situ" -> its non-mucinous / mucinous subtypes): rank of an entity,
        # so the next entity is its sibling, not its child.
        # Only in "lead" chapters: in "gap" chapters subtypes nest under the heading as is.
        filled = [x for x in lines if x is not None]
        for cur, nxt in itertools.pairwise(filled if layout == "lead" else []):
            if (
                isinstance(cur, list)
                and isinstance(nxt, list)
                and cur[1].get("heading")
                and nxt[0] == SUBTYPE
            ):
                cur[0] = ENTITY
        # An indented italic label followed by subtypes ("Traditional subtypes:" under
        # "Burkitt lymphoma") belongs to the entity above it: between entity and subtype.
        for cur, nxt in itertools.pairwise(filled):
            if (
                isinstance(cur, list)
                and isinstance(nxt, list)
                and cur[0] == INDENTED_SUBGROUP
                and nxt[0] == SUBTYPE
            ):
                cur[0] = SUBTYPE_LABEL
        stack: list[tuple[int, dict]] = []
        for line in lines:
            if line is None:
                while any(r in (INDENTED_SUBGROUP, SUBTYPE_LABEL) for r, _ in stack):
                    stack.pop()
                continue
            if isinstance(line, dict):
                section = line
                system["sections"].append(section)
                stack = []
                continue
            rank, node = line
            while stack and stack[-1][0] >= rank:
                stack.pop()
            parent = stack[-1][1].setdefault("items", []) if stack else section["items"]
            parent.append(node)
            stack.append((rank, node))
        systems.append(system)
        report["skipped"] += skipped
        nodes = list(iter_nodes(s["items"] for s in system["sections"]))
        report["systems"].append(
            {
                "name": name,
                "sections": len(system["sections"]),
                "lines": len(nodes),
                "codes": sum(1 for n in nodes if "code" in n),
                "skipped": skipped,
            }
        )
    for text in RANK_OVERRIDES:
        if texts.count(text) != 1:
            unplaced.append(f"rank override does not match exactly one line: {text!r}")
    if unplaced:
        raise SourceError(f"{len(unplaced)} unplaced line(s):\n  " + "\n  ".join(unplaced))
    return {"title": "WHO groups", "systems": systems}, report


def iter_nodes(item_lists):
    """Every node of the given item lists, depth first, in file order."""
    for items in item_lists:
        for node in items:
            yield node
            yield from iter_nodes([node.get("items", [])])


def read_who(path: Path) -> tuple[dict, dict]:
    return parse(read_paragraphs(path))
