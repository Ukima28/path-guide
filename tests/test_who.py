"""Step 7: site/data/who.json holds every line of WHO group.docx: systems -> sections -> tree,
codes and text exactly as in the book, † and * kept, service lines skipped (SPEC "WHO groups
viewer"). Expected lines are read here straight from the docx with a simpler reader.
Tests that need the copyrighted source skip when sources/WHO group.docx is absent."""

import json
import re
from pathlib import Path

import pytest

from pathguide import cli, icdo, who

ROOT = Path(__file__).resolve().parent.parent
DOCX = ROOT / "sources" / "WHO group.docx"
JSON_FILE = ROOT / "site" / "data" / "who.json"
NBSP = chr(0xA0)

needs_source = pytest.mark.skipif(not DOCX.exists(), reason="sources/WHO group.docx not present")

SYSTEM_NAMES = [
    "Digestive",
    "Eye and orbit",
    "Skin",
    "Haematolymphoid",
    "Head and neck",
    "Endocrine and neuroendocrine",
    "Urinary and male genital",
    "Paediatric",
    "CNS",
    "Thoracic",
    "Female genital",
    "Soft tissue and bone",
    "Breast",
]


@pytest.fixture(scope="module")
def data():
    return json.loads(JSON_FILE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def docx_lines():
    """Non-empty paragraph texts of the docx, surrounding whitespace trimmed."""
    out = []
    for runs in who.read_paragraphs(DOCX):
        text = "".join(t for t, _, _ in runs).strip(NBSP + " \t")
        if text:
            out.append(text)
    return out


def flat(items, depth=0):
    """(depth, code, text) of every node, depth first, in file order."""
    for n in items:
        yield depth, n.get("code"), n["text"]
        yield from flat(n.get("items", []), depth + 1)


def section(data, system, title_part):
    s = next(s for s in data["systems"] if s["name"] == system)
    return next(x for x in s["sections"] if title_part in x["title"])


def split_code(text):
    """'8441/0 Serous cystadenoma NOS' -> ('8441/0', 'Serous cystadenoma NOS'); no code -> None."""
    m = re.match(rf"^(\d{{4}}[0-9A-Z]?/\d[*†]*|n/a|None|Multiple)[{NBSP} ]{{1,}}(.*)$", text)
    if m and not (m.group(1) in ("n/a", "None", "Multiple") and f"{NBSP}{NBSP}" not in text):
        return m.group(1), m.group(2).strip(NBSP + " ")
    return None, text


def docx_section(docx_lines, title):
    """Lines of a section: after its heading, up to the next section heading."""
    start = docx_lines.index(title) + 1
    out = []
    for line in docx_lines[start:]:
        if re.match(r"^(ICD-O|WHO) (morphological )?(coding|classification) of ", line):
            break
        out.append(split_code(line))
    return out


@needs_source
def test_json_on_disk_matches_a_fresh_build(data):
    fresh, _ = who.read_who(DOCX)
    assert fresh == data, "site/data/who.json is stale or was edited by hand: rebuild"


@needs_source
def test_every_docx_line_is_placed_once_or_skipped_by_rule(data, docx_lines):
    """In file order: system titles, section titles, tree lines and skipped service lines
    together are exactly the docx's non-empty lines."""
    shown = []
    for s in data["systems"]:
        if s["title"]:
            shown.append(s["title"])
        for sec in s["sections"]:
            if not sec.get("label"):
                shown.append(sec["title"])
            for _, code, text in flat(sec["items"]):
                shown.append((code, text))
    skip = re.compile(
        r"^Please note that the WHO classification of tumour types is more readily reflected"
        rf"|^ICD-O-3\.2[{NBSP} ]+ICD-O label \(subtypes are indicated in grey text"
    )
    expected, skipped = [], 0
    titles = {s["title"] for s in data["systems"]} | {
        sec["title"] for s in data["systems"] for sec in s["sections"] if not sec.get("label")
    }
    for line in docx_lines:
        if skip.match(line):
            skipped += 1
        elif line in titles:
            expected.append(line)
        else:
            expected.append(split_code(line))
    assert skipped == 72
    assert shown == expected


@needs_source
def test_systems_in_book_order_eye_and_skin_separate(data):
    assert [s["name"] for s in data["systems"]] == SYSTEM_NAMES
    eye, skin = data["systems"][1], data["systems"][2]
    assert eye["title"] is None and skin["title"] is None  # no chapter heading in the book
    assert [x["title"] for x in eye["sections"]] == ["ICD-O coding of eye and orbit tumours"]
    assert [x["title"] for x in skin["sections"]] == ["ICD-O coding of skin tumours"]


@needs_source
def test_counts(data):
    nodes = [n for s in data["systems"] for sec in s["sections"] for n in flat(sec["items"])]
    codes = [c for _, c, _ in nodes if c]
    assert len(nodes) == 5565
    assert len(codes) == 4152
    five = [c for c in codes if re.match(r"^\d{4}[0-9A-Z]/", c)]
    assert len(five) == 556  # ICD-O-4 codes: Digestive only
    digestive = [c for _, c, _ in flat_system(data, "Digestive") if c]
    assert sorted(five) == sorted(digestive)
    assert sum(1 for c in codes if re.match(r"^\d{4}/", c)) == 3587
    assert sum(len(s["sections"]) for s in data["systems"]) == 101


def flat_system(data, name):
    s = next(s for s in data["systems"] if s["name"] == name)
    for sec in s["sections"]:
        yield from flat(sec["items"])


def section_runs(title):
    """Formatted paragraphs (runs) of a section, blank lines dropped."""
    paras = who.read_paragraphs(DOCX)
    texts = ["".join(t for t, _, _ in r).strip(NBSP + " \t") for r in paras]
    out = []
    for runs, text in zip(paras[texts.index(title) + 1 :], texts[texts.index(title) + 1 :]):
        if re.match(r"^(ICD-O|WHO) (morphological )?(coding|classification) of ", text):
            break
        if text:
            out.append(runs)
    return out


def stomach_depths(title):
    """Depth by the stomach's layout, read independently: plain heading 0, code with a short
    gap 1, code with a long gap 2."""
    out = []
    for runs in section_runs(title):
        text = "".join(t for t, _, _ in runs)
        m = re.match(rf"^\S+?([{NBSP} ]+)", text)
        if not re.match(r"^\d{5}/", text):
            out.append(0)
        else:
            out.append(1 if len(m.group(1)) <= 10 else 2)
    return out


def ovary_depths(title):
    """Depth by the ovary's layout, read independently: bold heading 0, italic heading 1,
    entity under the nearest heading, indented line one deeper than the entity above."""
    out, under_italic, entity = [], False, 1
    for runs in section_runs(title):
        text = "".join(t for t, _, _ in runs)
        visible = [(b, i) for t, b, i in runs if t.strip(NBSP + " ")]
        if all(b for b, _ in visible):
            under_italic = False
            out.append(0)
        elif all(i for _, i in visible):
            under_italic = True
            out.append(1)
        elif text[0] in NBSP + " ":
            out.append(entity + 1)
        else:
            entity = 2 if under_italic else 1
            out.append(entity)
    return out


@needs_source
def test_digestive_stomach_line_by_line(data, docx_lines):
    sec = section(data, "Digestive", "tumours of the stomach")
    tree = list(flat(sec["items"]))
    assert [(c, t) for _, c, t in tree] == docx_section(docx_lines, sec["title"])
    assert [d for d, _, _ in tree] == stomach_depths(sec["title"])
    assert tree[0] == (0, None, "Benign epithelial tumours and precursors")
    assert (1, "82135/0", "Fundic gland polyp") in tree
    assert (2, "81441/0", "Intestinal-type dysplasia/adenoma, low-grade*") in tree
    assert (0, None, "Malignant epithelial tumours") in tree
    assert (1, "81400/3", "Adenocarcinoma, NOS") in tree


@needs_source
def test_female_genital_ovary_line_by_line(data, docx_lines):
    sec = section(data, "Female genital", "tumours of the ovary")
    tree = list(flat(sec["items"]))
    assert [(c, t) for _, c, t in tree] == docx_section(docx_lines, sec["title"])
    assert [d for d, _, _ in tree] == ovary_depths(sec["title"])
    assert tree[:4] == [
        (0, None, "Serous tumours"),
        (1, "8441/0", "Serous cystadenoma NOS"),
        (2, "8461/0", "Serous surface papilloma"),
        (2, "9014/0", "Serous adenofibroma NOS"),
    ]
    assert (1, "9111/3*", "Mesonephric-like adenocarcinoma") in tree  # * kept in the code


@needs_source
def test_digestive_uses_5_character_codes_thoracic_4_digit(data):
    oesophagus = list(flat(section(data, "Digestive", "oesophagus")["items"]))
    assert (1, "81400/3", "Adenocarcinoma, NOS") in oesophagus
    lung = list(flat(section(data, "Thoracic", "tumours of the lung")["items"]))
    assert any(c == "8140/3" for _, c, _ in lung)


@needs_source
def test_heading_followed_by_subtypes_is_an_entity(data):
    """Thoracic lung: "Invasive mucinous adenocarcinoma" is a sibling of "Invasive
    non-mucinous adenocarcinoma" (whose subtypes follow it), not its child."""
    lung = section(data, "Thoracic", "tumours of the lung")
    adenocarcinomas = next(
        n for g in lung["items"] for n in g.get("items", []) if n["text"] == "Adenocarcinomas"
    )
    names = [n["text"] for n in adenocarcinomas["items"]]
    assert names[:3] == [
        "Minimally invasive adenocarcinoma",
        "Invasive non-mucinous adenocarcinoma",
        "Invasive mucinous adenocarcinoma",
    ]
    assert adenocarcinomas["items"][1]["items"][0]["text"] == "Lepidic adenocarcinoma"


@needs_source
def test_unmarked_headings_of_eye_are_one_level(data):
    eye = data["systems"][1]["sections"][0]["items"]
    assert [n["text"] for n in eye[:4]] == [
        "Tumours of the conjunctiva and caruncle",
        "Tumour-like lesions and choristomas of the conjunctiva",
        "Cysts of the conjunctiva and caruncle",
        "Reactive, epithelial, and degenerative conjunctival lesions",
    ]
    assert all(n.get("heading") for n in eye[:4])
    assert "items" not in eye[0]  # shown as in the file, nothing of its own


@needs_source
def test_paediatric_first_section_is_our_label(data):
    paed = next(s for s in data["systems"] if s["name"] == "Paediatric")
    first = paed["sections"][0]
    assert first["title"] == "Haematolymphoid tumours" and first["label"] is True
    assert first["items"][0]["text"] == "Myeloid neoplasms"
    assert not any(x.get("label") for x in paed["sections"][1:])


@needs_source
def test_italic_parts_of_names_are_kept(data):
    paed = next(s for s in data["systems"] if s["name"] == "Paediatric")
    cml = next(
        n
        for sec in paed["sections"]
        for n in iter_dicts(sec["items"])
        if n["text"] == "Chronic myeloid leukaemia (CML), BCR::ABL1"
    )
    assert [cml["text"][a:b] for a, b in cml["italic"]] == [
        "BCR",
        "ABL1",
    ]  # "::" is upright in the book
    headings = [
        n for s in data["systems"] for sec in s["sections"] for n in iter_dicts(sec["items"])
    ]
    assert not any("italic" in n for n in headings if n.get("heading"))


def iter_dicts(items):
    for n in items:
        yield n
        yield from iter_dicts(n.get("items", []))


@needs_source
def test_daggers_and_word_codes_kept(data):
    nodes = [n for s in data["systems"] for sec in s["sections"] for n in iter_dicts(sec["items"])]
    assert any(n["text"] == "Mixed conjunctival squamous papilloma†" for n in nodes)
    assert any(n.get("code") == "9860/0*" for n in nodes)
    assert {n["code"] for n in nodes if n.get("code") in ("n/a", "None", "Multiple")} == {
        "n/a",
        "None",
        "Multiple",
    }


def find(data, system, text, code=None):
    """(node, parent node or section) of the first node with this text (and code)."""
    s = next(s for s in data["systems"] if s["name"] == system)

    def walk(items, parent):
        for n in items:
            if n["text"] == text and (code is None or n.get("code") == code):
                return n, parent
            found = walk(n.get("items", []), n)
            if found:
                return found
        return None

    for sec in s["sections"]:
        found = walk(sec["items"], sec)
        if found:
            return found
    raise AssertionError(f"{system}: {text!r} not found")


def kids(node):
    return [n["text"] for n in node.get("items", [])]


@needs_source
def test_paediatric_sibling_headings_are_not_nested(data):
    """Review finding: the 'heading + subtypes = entity' rule is for "lead" chapters only."""
    _, p1 = find(data, "Paediatric", "Acute myeloid leukaemias (AMLs) defined by differentiation")
    _, p2 = find(
        data, "Paediatric", "Acute myeloid leukaemias (AMLs) with defining genetic abnormalities"
    )
    assert p1 is p2 and p1["text"] == "Myeloid neoplasms"
    _, p1 = find(data, "Paediatric", "Mature cystic teratoma")
    _, p2 = find(data, "Paediatric", "Extragonadal teratoma")
    assert p1 is p2


@needs_source
def test_eye_indented_italic_lines_are_subgroups(data):
    """User decision: indented italic lines without a code hold the entities below them,
    up to the next heading or blank line."""
    node, _ = find(data, "Eye and orbit", "Benign lipomatous tumours")
    assert node["heading"] and kids(node) == ["Lipoma, NOS", "Angiolipoma, NOS"]
    node, _ = find(data, "Eye and orbit", "Rhabdomyosarcomas")
    assert kids(node)[:2] == ["Embryonal rhabdomyosarcoma", "Alveolar rhabdomyosarcoma"]
    _, p1 = find(data, "Eye and orbit", "PEComa")
    _, p2 = find(data, "Eye and orbit", "Epithelioid sarcoma")
    assert p1 is p2  # the blank line after the PEComa block ends it


@needs_source
def test_subtype_label_belongs_to_the_entity_above(data):
    burkitt, _ = find(data, "Haematolymphoid", "Burkitt lymphoma", code="9687/3")
    assert kids(burkitt) == ["Traditional subtypes:", "Recommended subtypes:"]
    assert kids(burkitt["items"][0]) == [
        "Endemic Burkitt lymphoma",
        "Sporadic Burkitt lymphoma",
        "Immunodeficiency-associated Burkitt lymphoma",
    ]


# --- synthetic input (no copyrighted text) ---


def para(text, bold=False, italic=False):
    return [(text, bold, italic)]


def minimal_book(extra):
    """Every system start line + one section each; `extra` lines go into the Digestive section."""
    out = []
    for k, (name, first, first_is_section, _, label) in enumerate(who.SYSTEMS):
        out.append(para(first))
        if not first_is_section and not label:
            out.append(para(f"ICD-O coding of test section {k}"))
        if k == 0:
            out.extend(extra)
    out.extend(para(text) for text in who.RANK_OVERRIDES)  # each must match one line
    return out


def test_synthetic_book_builds_the_tree():
    nb = NBSP
    data, report = who.parse(
        minimal_book(
            [
                para("Test group"),
                para("Test subgroup", italic=True),
                para(f"1234/3{nb * 9} Test entity"),
                para(f"1234/3{nb * 19} Test subtype"),
                para(f"{nb * 20} Uncoded entity"),
            ]
        )
    )
    tree = list(flat(data["systems"][0]["sections"][0]["items"]))
    assert tree == [
        (0, None, "Test group"),
        (1, None, "Test subgroup"),
        (2, "1234/3", "Test entity"),
        (3, "1234/3", "Test subtype"),
        (2, None, "Uncoded entity"),
    ]
    assert report["skipped"] == 0


def test_unplaced_line_fails_the_build():
    nb = NBSP
    with pytest.raises(icdo.SourceError, match="1 unplaced line"):
        who.parse(minimal_book([para(f"1234/3{nb * 15} Gap between entity and subtype")]))


def test_missing_system_fails_the_build():
    with pytest.raises(icdo.SourceError, match="not found"):
        who.parse(minimal_book([])[2:])


def test_build_without_the_docx_keeps_who_json(tmp_path, capsys):
    from tests.test_morphology import GOOD, TOPO_GOOD, make_xlsx

    make_xlsx(tmp_path, GOOD, topography_rows=TOPO_GOOD)
    assert cli.build(sources=tmp_path, out=tmp_path / "data") == 0
    assert "who.json not rebuilt" in capsys.readouterr().out
    assert not (tmp_path / "data" / "who.json").exists()


@pytest.mark.parametrize(
    "line", ["1234/3Glued name", "123/3 Short code", "1234 /3 Spaced code", "n/a Damaged gap"]
)
def test_code_like_text_without_a_code_column_fails(line):
    with pytest.raises(icdo.SourceError, match="unplaced"):
        who.parse(minimal_book([para(line)]))


def test_rank_override_that_matches_nothing_fails(monkeypatch):
    book = minimal_book([])
    monkeypatch.setattr(who, "RANK_OVERRIDES", {"Text that is not in the book": 4})
    with pytest.raises(icdo.SourceError, match="rank override does not match"):
        who.parse(book)
