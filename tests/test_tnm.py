"""Steps 9-10: site/data/tnm.json holds the p categories of the sites exactly as in the
book (SPEC "TNM viewer"): pT renamed from cT where the book says they correspond, pN taken as
printed, pM = pM1 from page 8 only. The book text is read here with a different PDF engine
(pdfium) than the build (pdfplumber), so a text the build got wrong would not be found.
Tests that need the copyrighted source skip when sources/tnm 9th.pdf is absent."""

import json
import re
from pathlib import Path

import pytest

from pathguide import cli, tnm

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "sources" / cli.TNM_FILE
ERRATA = ROOT / "sources" / cli.ERRATA_FILE
JSON_FILE = ROOT / "site" / "data" / "tnm.json"
OFFSET = 22  # PDF page = book page + 22

needs_source = pytest.mark.skipif(not PDF.exists(), reason="sources/tnm 9th.pdf not present")

HEAD_AND_NECK = [
    ("Oral Cavity and Mucosal Lip", 18),
    ("Pharynx", 23),
    ("Larynx", 34),
    ("Nasal Cavity and Paranasal Sinuses", 39),
    ("Unknown Primary – Cervical Nodes", 43),
    ("Malignant Melanoma of Upper Aerodigestive Tract", 48),
    ("Salivary Glands", 50),
    ("Thyroid Gland", 53),
    ("Parathyroid Gland", 57),
]
LAST_PAGE = 226  # Brain and Spinal Cord ends here
LAST_SYSTEM = "Brain and Spinal Cord"  # SPEC: the book from Head and Neck to Brain


@pytest.fixture(scope="module")
def data():
    return json.loads(JSON_FILE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def sites(data):
    """Every site of every system, by name, in book order."""
    return {s["name"]: s for system in data["systems"] for s in system["sites"]}


def norm(text: str) -> str:
    """Compare without layout: no spaces, hyphens or c/p in front of category labels."""
    text = re.sub("[­￾\x02]", "", text)  # soft hyphens (pdfium shows U+FFFE)
    text = re.sub(r"[cpC](?=[TNM](?:X|is|a\b|\d))", "", text)
    return re.sub(r"[\s\-‐]+", "", text)


@pytest.fixture(scope="module")
def book():
    """Normalised text of each site's pages, read with pdfium."""
    pdfium = pytest.importorskip("pypdfium2")
    doc = pdfium.PdfDocument(str(PDF))
    pages = {
        p: doc[p + OFFSET - 1].get_textpage().get_text_range() for p in range(8, LAST_PAGE + 1)
    }
    data = json.loads(JSON_FILE.read_text(encoding="utf-8"))
    order = [(s["name"], s["page"]) for system in data["systems"] for s in system["sites"]]
    starts = [p for _, p in order] + [LAST_PAGE + 1]
    out = {}
    for (name, first), nxt in zip(order, starts[1:]):
        out[name] = norm(" ".join(pages[p] for p in range(first, max(nxt, first + 1))))
    out["page 8"] = norm(pages[8])
    return out


def pieces(text: str) -> list[str]:
    """Parts of a text between footnote marks (the marks sit elsewhere in the PDF stream)."""
    return [norm(x) for x in re.split(r"<sup>.*?</sup>", text) if len(norm(x)) > 2]


def texts(block):
    for it in block["items"]:
        if "c" in it:
            yield it["d"]
            yield it["c"]
            if "x" in it:
                yield it["x"]
        elif "notes" in it:
            yield from it["notes"]
        elif "p" in it:
            yield it["p"]
        elif "table" in it:
            yield from (c for row in it["table"]["rows"] for c in row)
        elif "grid" in it:
            g = it["grid"]
            yield from (g["caption"], g["x"], g["y"], *g["cols"], *(r[0] for r in g["rows"]))
        else:
            yield it["sub"]


def labels(block):
    return [("  " * it["l"]) + it["c"] for it in block["items"] if "c" in it]


def part(site, name=""):
    return {b["h"]: b for b in next(p for p in site["parts"] if p["name"] == name)["blocks"]}


# --- whole system --------------------------------------------------------------------------


def test_head_and_neck_sites_in_contents_order(data):
    system = next(s for s in data["systems"] if s["name"] == "Head and Neck Tumours")
    assert [s["name"] for s in system["sites"]] == [name for name, _ in HEAD_AND_NECK]


@needs_source
def test_every_site_of_the_contents_is_present(data):
    """Systems and sites as in the book's contents (a system without sites is one site)."""
    import pdfplumber

    with pdfplumber.open(PDF) as pdf:
        contents = tnm.read_contents(pdf)
    first = next(i for i, sy in enumerate(contents) if sy["name"] == "Head and Neck Tumours")
    last = next(i for i, sy in enumerate(contents) if sy["name"] == LAST_SYSTEM)
    expected = [
        (sy["name"], [s["name"] for s in sy["sites"]] or [sy["name"]])
        for sy in contents[first : last + 1]
    ]
    got = [(sy["name"], [s["name"] for s in sy["sites"]]) for sy in data["systems"]]
    assert got == expected
    assert sum(len(s) for _, s in got) == 58


def test_no_pm0_or_pmx_anywhere(data):
    blob = json.dumps(data)
    assert '"c": "pM0"' not in blob and '"c": "pMX"' not in blob
    for system in data["systems"]:
        for site in system["sites"]:
            for p in site["parts"]:
                pm = next(b for b in p["blocks"] if re.match(r"p?M – ", b["h"]))
                top = [it["c"] for it in pm["items"] if "c" in it and it["l"] == 0]
                if site["name"] == "Retinoblastoma":
                    assert top == ["cM0", "pM1", "pM1a", "pM1b"]  # its pM list as printed
                else:
                    assert top == ["pM1"], site["name"]


@needs_source
def test_every_text_is_in_the_book(printed_sites, book):
    """Every definition, note and text of every site is found in that site's pages."""
    missing = []
    for name, site in printed_sites.items():
        blocks = list(site["blocks"])
        for p in site["parts"]:
            blocks += p["blocks"]
            for t in p.get("intro", []):
                blocks.append({"items": [{"p": t}]})
        for b in blocks:
            src = book[name]
            if b.get("h", "").startswith("pM"):
                src = book["page 8"] + book[name]
            if name.startswith("Unknown"):  # its pN lists are the ones it points to
                src += book["Pharynx"]
            lines = list(texts(b))
            if b.get("h", "").startswith("pM"):  # pM1: a line of page 8, a line of the site
                lines = [x for t in lines for x in t.split("\n")]
            for t in lines:
                missing += [f"{name}: {x}" for x in pieces(t) if x not in src]
    assert missing == []


@pytest.fixture(scope="module")
def build():
    """One build of the book as printed, without the errata (their own tests: test_tnm_errata):
    (data, review list, [(site parser, built site), ...])."""
    parsed, build_site = [], tnm.build_site

    def keep(sp, built, review):
        parsed.append((sp, build_site(sp, built, review)))
        return parsed[-1][1]

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(tnm, "build_site", keep)
        built, review = tnm.read_tnm(PDF)  # raises SourceError on any unplaced line
    return built, review, parsed


@pytest.fixture(scope="module")
def printed_sites(build):
    """The sites as the book prints them: what the comparisons with the book need."""
    return {s["name"]: s for system in build[0]["systems"] for s in system["sites"]}


@needs_source
def test_build_places_every_line_and_matches_the_json(data):
    built, review = tnm.read_tnm(PDF, ERRATA)
    assert built == data
    assert any("renamed from cT" in r for r in review)


# --- notes (step 18) -------------------------------------------------------------------------


def notes_of(block):
    return [n for it in block["items"] for n in it.get("notes", [])]


PAGE_8 = "* pM0 and pMX are not valid categories."


@pytest.mark.parametrize(
    "name, starts",
    [
        ("Stomach", ["Distant metastasis includes peritoneal seeding"]),
        (
            "Lung",
            ["<sup>e</sup> Most pleural (pericardial) effusions", "<sup>f</sup> This includes the"],
        ),
        (
            "Carcinoma of Skin (excluding eyelid, head and neck, perianal, vulva and penis)",
            ["* Contralateral nodes in non-melanoma"],
        ),
        (
            "Melanoma of Skin",
            [
                "* Suffixes for M category:",
                "(0) lactic dehydrogenase",
                "(1) LDH – elevated",
                "so that M1a(1) is metastasis in skin",
                "No suffix is used if LDH",
            ],
        ),
        ("Cervix Uteri", ["<sup>1</sup> FIGO excludes uterine serosa"]),
        (
            "Prostate",
            [
                "Due to the effect of stage migration",
                "MRI: (mr), e.g.",
                "PSMAPET: (PET), e.g.",
                "<sup>1</sup> Metastasis no larger than 0.2 cm",
                "<sup>2</sup> When more than one site of metastasis",
            ],
        ),
    ],
)
def test_notes_printed_after_the_m_list_are_shown_under_pm(sites, name, starts):
    notes = notes_of(part(sites[name])["pM – Distant Metastasis*"])
    assert notes[0] == PAGE_8  # the general rule first, then the site's own notes
    assert len(notes) == 1 + len(starts)
    for note, start in zip(notes[1:], starts, strict=True):
        assert note.startswith(start)


def test_lung_notes_a_to_d_are_shown_under_pt(sites):
    notes = notes_of(part(sites["Lung"])["pT – Primary Tumour*"])
    assert [n[:13] for n in notes] == [
        "General", "For non-mucin", "Specific",  # added by the errata
        "<sup>a</sup> ", "<sup>b</sup> ", "<sup>c</sup> ", "<sup>d</sup> ",
    ]  # fmt: skip


def test_a_sentence_of_an_indented_note_is_not_cut_in_two(sites):
    notes = notes_of(part(sites["Melanoma of Skin"])["pM – Distant Metastasis*"])
    assert any(n.endswith("beyond the regional lymph nodes with elevated LDH.") for n in notes)


def test_breast_note_printed_under_the_pathological_t_heading_is_shown(sites):
    notes = notes_of(part(sites["Breast Tumours"])["pT – Primary Tumour"])
    note = next(n for n in notes if n.startswith("When classifying pT, the tumour size is"))
    assert note.endswith("the tumour is coded pT1a.")


@pytest.mark.parametrize(
    "name, expected",
    [
        (
            "Ovarian, Fallopian Tube and Primary Peritoneal Carcinoma",
            {"pM1a": "Pleural effusion with", "pM1b": "Parenchymal metastasis and"},
        ),
        ("Urinary Bladder", {"pM1a": "Non‐regional lymph", "pM1b": "Other distant metastasis"}),
        (
            "Adrenal Medulla and Extra-Adrenal Paraganglia Tumours",
            {"pM1a": "Bone only", "pM1b": "Distant sites excluding", "pM1c": "Bone and other"},
        ),
    ],
)
def test_m1_sub_categories_printed_without_indent_are_shown_under_pm1(sites, name, expected):
    rows = [it for it in part(sites[name])["pM – Distant Metastasis*"]["items"] if "c" in it]
    assert [(r["c"], r["l"]) for r in rows] == [("pM1", 0), *((c, 1) for c in expected)]
    for row, start in zip(rows[1:], expected.values(), strict=True):
        assert row["d"].startswith(start)


# Marks without a note in the book itself, or numbers of its literature references.
MARKS_WITHOUT_NOTE = {
    ("Lung", "pT – Primary Tumour*", "*"),  # no such note in the book
    ("Lung", "pN – Regional Lymph Nodes", "1"),  # reference 1
    ("Breast Tumours", "pN – Regional Lymph Nodes", "1"),  # reference 1
}


def marks(text):
    """Footnote marks of a heading or definition: `<sup>a,b</sup>`, `*`, `**`."""
    found = [m for group in re.findall(r"<sup>(.*?)</sup>", text) for m in group.split(",")]
    return {m.strip() for m in found + re.findall(r"\*+", re.sub("<sup>.*?</sup>", "", text))}


def marks_of_notes(notes):
    found = (re.match(r"(?:<sup>)?(\w|\*+)(?=</sup>| )", n) for n in notes)
    return {m[1] for m in found if m}


def test_every_footnote_mark_has_its_note_on_the_page(sites):
    """`*` marks are used again in every list: their note is in the same block. Letters and
    numbers run through a part: their note may be under another list (Prostate, Lung)."""
    missing = set()
    for name, site in sites.items():
        for p in [{"blocks": site["blocks"]}, *site["parts"]]:
            have = marks_of_notes([n for b in p["blocks"] for n in notes_of(b)])
            for b in p["blocks"]:
                here = marks_of_notes(notes_of(b))
                shown = [b["h"], *(it.get(k, "") for it in b["items"] for k in ("d", "p", "sub"))]
                missing |= {
                    (name, b["h"], m)
                    for m in set().union(*map(marks, shown))
                    if m not in (here if "*" in m else have)
                }
    assert missing == MARKS_WITHOUT_NOTE


@needs_source
def test_every_note_is_shown_or_named_in_the_review_list(build):
    """Every note the build read is on the site, or its site's review lines name it."""
    _, review, parsed = build
    lost, hidden = [], 0
    for sp, site in parsed:
        shown = {norm(n) for p in site["parts"] for b in p["blocks"] for n in notes_of(b)}
        first = review.index(f"== {sp.name}")
        end = next(i for i in range(first + 1, len(review)) if review[i].startswith("== "))
        named = "\n".join(review[first:end])
        for block in sp.blocks.values():
            for note in notes_of({"items": [it for it in block.items if isinstance(it, dict)]}):
                if norm(note) in shown:
                    continue
                hidden += 1
                if "note not shown" not in named or note not in named:
                    lost.append((sp.name, note[:60]))
    assert lost == []
    assert hidden  # e.g. Larynx: notes of the cN list, which its own pN list replaces


# --- Oral Cavity and Mucosal Lip -------------------------------------------------------------


def test_oral_cavity_categories(sites):
    site = sites["Oral Cavity and Mucosal Lip"]
    assert [b["h"] for b in site["blocks"]] == ["Anatomical Sites and Subsites"]
    blocks = part(site)
    assert list(blocks) == [
        "pT – Primary Tumour",
        "pN – Regional Lymph Nodes",
        "pM – Distant Metastasis*",
    ]
    pt, pn, pm = blocks.values()
    assert labels(pt) == ["pTX", "pT0", "pTis", "pT1", "pT2", "pT3", "pT4a", "pT4b"]
    assert labels(pn) == [
        "pNX", "pN0", "pN1", "pN2", "  pN2a", "  pN2b", "  pN2c", "pN3a", "pN3b",
    ]  # fmt: skip
    assert labels(pm) == ["pM1"]
    t4a = next(it for it in pt["items"] if it.get("c") == "pT4a")
    assert t4a["d"].count("\nor\n") == 1
    # labels renamed inside the notes of the renamed block, other words untouched
    notes = next(it["notes"] for it in pt["items"] if "notes" in it)
    assert notes[0].endswith("classify a tumour as pT4a.")
    assert "classified as a T4a tumour." in notes[1]
    # pN is printed in the book: "pathological", not "clinical"
    assert "pathological extranodal extension" in pn["items"][3]["d"]
    # lymph node requirement shown first
    assert pn["items"][0]["p"].startswith("Histological examination of a selective neck")
    assert pm["items"][-1] == {"notes": ["* pM0 and pMX are not valid categories."]}


@needs_source
def test_oral_cavity_row_by_row(printed_sites, book):
    """Each category's definition is in the book, in the same order (labels: anywhere)."""
    src = book["Oral Cavity and Mucosal Lip"]
    for b in part(printed_sites["Oral Cavity and Mucosal Lip"]).values():
        if b["h"].startswith("pM"):
            continue
        pos = 0
        for it in b["items"]:
            if "c" in it:
                found = src.find(pieces(it["d"])[0], pos)
                assert found >= 0 and norm(it["c"]) in src, it
                pos = found


# --- Pharynx ------------------------------------------------------------------------------


def test_pharynx_parts(sites):
    site = sites["Pharynx"]
    assert [p["name"] for p in site["parts"]] == [
        "Nasopharynx (C11)",
        "Oropharynx – HPV Associated",
        "Oropharynx – HPV Independent",
        "Hypopharynx",
    ]
    subs = [it["sub"] for it in site["blocks"][0]["items"] if "sub" in it]
    assert [s.split(" (")[0] for s in subs] == ["Nasopharynx", "Oropharynx", "Hypopharynx"]


def test_nasopharynx(sites):
    pt, pn, pm = part(sites["Pharynx"], "Nasopharynx (C11)").values()
    assert labels(pt) == ["pTX", "pT0", "pTis", "pT1", "pT2", "pT3", "pT4"]
    assert labels(pn) == ["pNX", "pN0", "pN1", "pN2", "pN3"]  # renamed from cN
    assert labels(pm) == ["pM1", "  pM1a", "  pM1b"]  # sub-categories of M1
    t4 = next(it for it in pt["items"] if it.get("c") == "pT4")
    assert t4["d"].count("\n• ") == 6
    intro = next(p for p in sites["Pharynx"]["parts"] if p["name"].startswith("Naso"))["intro"]
    assert intro[0].startswith("Extranodal extension however is defined pathologically")


def test_oropharynx_hpv_associated(sites):
    pt, pn, pm = part(sites["Pharynx"], "Oropharynx – HPV Associated").values()
    assert labels(pt) == ["pT0", "pT1", "pT2", "pT3", "pT4"]
    assert labels(pn) == ["pNX", "pN0", "pN1", "  pN1a", "  pN1b", "pN2", "pN3"]
    assert labels(pm) == ["pM1"]


def test_oropharynx_hpv_independent_and_hypopharynx_share_pn(sites):
    oro = part(sites["Pharynx"], "Oropharynx – HPV Independent")
    hypo = part(sites["Pharynx"], "Hypopharynx")
    assert labels(oro["pT – Primary Tumour"])[-2:] == ["pT4a", "pT4b"]
    assert labels(hypo["pT – Primary Tumour"])[:3] == ["pTX", "pT0", "pTis"]
    assert oro["pT – Primary Tumour"] != hypo["pT – Primary Tumour"]
    assert oro["pN – Regional Nodes"] == hypo["pN – Regional Nodes"]
    assert labels(oro["pN – Regional Nodes"]) == [
        "pNX", "pN0", "pN1", "pN2", "  pN2a", "  pN2b", "  pN2c", "pN3a", "pN3b",
    ]  # fmt: skip


@needs_source
def test_pharynx_row_by_row(printed_sites, book):
    src = book["Pharynx"]
    for p in printed_sites["Pharynx"]["parts"]:
        for b in p["blocks"]:
            if b["h"].startswith("pM"):
                continue
            pos = 0
            for it in b["items"]:
                if "c" in it:
                    found = src.find(pieces(it["d"])[0], pos)
                    assert found >= 0 and norm(it["c"]) in src, (p["name"], it)
                    pos = found


# --- other sites: rules -----------------------------------------------------------------------


def test_larynx_t_sub_lists(sites):
    pt = part(sites["Larynx"])["pT – Primary Tumour"]
    assert [it["sub"] for it in pt["items"] if "sub" in it] == [
        "Supraglottis",
        "Glottis",
        "Subglottis",
    ]
    assert "  pT1a" in labels(pt)  # printed "T1a" under Glottis


def test_unknown_primary_references(sites):
    site = sites["Unknown Primary – Cervical Nodes"]
    hpv = part(site, "HPV Associated")
    pn = next(b for h, b in hpv.items() if h.startswith("pN"))
    assert pn["items"][0]["p"] == "See HPV-Associated Oropharynx pN (page 28)"
    assert labels(pn) == ["pNX", "pN0", "pN1", "  pN1a", "  pN1b", "pN2", "pN3"]
    ebv = part(site, "EBV Positive")
    pn = next(b for h, b in ebv.items() if h.startswith("pN"))
    assert pn["items"][1]["p"].startswith("The pN categories correspond to the nasopharynx cN")
    assert labels(pn) == ["pNX", "pN0", "pN1", "pN2", "pN3"]
    assert labels(ebv["pM – Distant Metastasis*"]) == ["pM1", "  pM1a", "  pM1b"]


# --- step 10, part (a) -----------------------------------------------------------------------


@needs_source
@pytest.mark.parametrize("name", ["Stomach", "Breast Tumours"])
def test_row_by_row(printed_sites, book, name):
    """Each category's definition is in the book, in the same order (labels: anywhere)."""
    src = book[name]
    for p in printed_sites[name]["parts"]:
        for b in p["blocks"]:
            if b["items"][0].get("d") == "Distant metastasis microscopically confirmed":
                continue  # page 8
            pos = 0
            for it in b["items"]:
                if "c" in it and it["d"]:
                    found = src.find(pieces(it["d"])[0], pos)
                    assert found >= 0 and norm(it["c"]) in src, (b["h"], it)
                    pos = found


def test_stomach(sites):
    pt, pn, pm = part(sites["Stomach"]).values()
    assert labels(pt) == [
        "pTX", "pT0", "pTis", "pT1", "  pT1a", "  pT1b", "pT2", "pT3", "pT4", "  pT4a", "  pT4b",
    ]  # fmt: skip
    assert labels(pn) == ["pNX", "pN0", "pN1", "pN2", "pN3", "  pN3a", "  pN3b"]
    assert pn["items"][0]["p"].startswith("pN0 Histological examination")
    assert labels(pm) == ["pM1"]


def test_breast(sites):
    site = sites["Breast Tumours"]
    assert [b["h"] for b in site["blocks"]] == ["Anatomical Subsites"]
    pt, pn, pm = part(site).values()
    assert labels(pt)[:6] == [
        "pTX", "pT0", "pTis", "pTis (DCIS)", "pTis (LCIS)", "pTis (Paget)",
    ]  # fmt: skip
    assert pt["items"][0]["p"].startswith("The pathological classification requires the exam")
    assert "  pN1mi" in labels(pn) and labels(pn)[-1] == "  pN3c"  # printed pN list
    texts_ = [it.get("p", "") for it in pn["items"]]
    assert texts_[0].startswith("The pathological classification requires the resection")
    assert sum(t.startswith("▪ ") for t in texts_) == 4  # yp classification (user decision)
    notes = [n for it in pn["items"] if "notes" in it for n in it["notes"]]
    assert notes[-1].startswith("Not clinically detected is defined")
    assert labels(pm) == ["pM1"]


def test_neuroendocrine_parts(sites):
    site = sites["Well-Differentiated Neuroendocrine Tumours of the Gastrointestinal Tract"]
    assert [p["name"].split(" (")[0] for p in site["parts"]] == [
        "Stomach", "Duodenal/Ampullary Tumours", "Jejunum/Ileum", "Appendix",
        "Colon and Rectum", "Pancreas",
    ]  # fmt: skip
    for p in site["parts"]:
        assert [b["h"][:2] for b in p["blocks"]] == ["pT", "pN", "pM"]


def test_list_items_keep_their_lines(sites):
    pt = part(sites["Lung"])["pT – Primary Tumour*"]
    t2a = next(it for it in pt["items"] if it.get("c") == "pT2a")
    assert "of the following:\nThe main bronchus" in t2a["d"]
    appendix = part(sites["Appendix"])["pT – Primary Tumour"]
    assert "pTis (LAMN)" in labels(appendix)


def test_own_pm_lists_and_sublists(sites):
    assert labels(part(sites["Melanoma of Skin"])["pM – Distant Metastasis*"]) == [
        "pM1", "  pM1a", "  pM1b", "  pM1c", "  pM1d",
    ]  # fmt: skip
    bone = part(sites["Bone"])["pT – Primary Tumour"]
    assert [it["sub"] for it in bone["items"] if "sub" in it] == [
        "Appendicular Skeleton, Trunk, Skull and Facial Bones", "Spine", "Pelvis",
    ]  # fmt: skip


# --- step 10, part (b) -----------------------------------------------------------------------


@needs_source
def test_brain_row_by_row(printed_sites, book):
    site = printed_sites["Brain and Spinal Cord"]
    pt, pn, pm = part(site).values()
    assert pt["items"] == [{"p": "Not applicable for brain and spinal cord tumours."}]
    assert pn["items"] == pt["items"]
    assert pm["cols"][1].startswith("Modified Chang")
    assert [(it["c"], it.get("x")) for it in pm["items"] if "c" in it] == [
        ("pM1", None), ("pM1a", "M1"), ("pM1b", "M2"), ("pM1c", "M3"), ("pM1d", "M4"),
    ]  # fmt: skip
    src, pos = book["Brain and Spinal Cord"], 0
    for it in pm["items"]:
        if "c" in it:
            pos = src.find(pieces(it["d"])[0], pos)
            assert pos >= 0, it


def test_cervix_figo_column_and_three_levels(sites):
    pt = part(sites["Cervix Uteri"])["pT – Primary Tumour"]
    assert pt["cols"][1].startswith("FIGO")
    rows = {it["c"]: it for it in pt["items"] if "c" in it}
    assert (rows["pT1a1"]["l"], rows["pT1a1"]["x"]) == (2, "IA1")
    assert (rows["pT1b"]["l"], rows["pT1b"]["x"]) == (1, "IB")
    assert (rows["pT2"]["l"], rows["pT2"]["x"]) == (0, "II")
    assert "x" not in rows["pTX"]  # no FIGO stage printed


def test_testis_serum_markers_block(sites):
    blocks = part(sites["Testis"])
    assert list(blocks)[-1] == "S – Serum Tumour Markers"  # after pM (user decision)
    s = blocks["S – Serum Tumour Markers"]
    assert labels(s) == ["SX", "S0"]
    table = next(it["table"] for it in s["items"] if "table" in it)
    assert table["cols"] == ["", "LDH", "hCG (mIU/ml)", "AFP (ng/ml)"]
    assert [r[0] for r in table["rows"]] == ["S1", "S2", "S3"]


def test_uterine_sarcomas_parts_share_n(sites):
    site = sites["Uterine Sarcomas"]
    a, b = (part(site, p["name"]) for p in site["parts"])
    assert a["pN – Regional Lymph Nodes"] == b["pN – Regional Lymph Nodes"]
    assert labels(a["pT – Primary Tumour"]) != labels(b["pT – Primary Tumour"])


# --- texts found missing in the check against the book (step 22) -----------------------------


@needs_source
def test_no_text_of_a_shown_list_is_lost(build):
    """Every text the parser met in a clinical list and does not show, by site and page. A new
    line here is a text the site has lost: look at it in the book first."""
    site, hidden = "", []
    for line in build[1]:
        if line.startswith("== "):
            site = line[3:]
        elif m := re.match(r" +text not shown \((c[TNM]) list, p\. (\d+)\): (.{0,24})", line):
            hidden.append((site[:15], m[1], int(m[2]), m[3]))
    assert hidden == [
        ("Oral Cavity and", "cT", 19, "Schematic figure depicti"),
        ("Unknown Primary", "cN", 45, "The definitions of the N"),
        ("Unknown Primary", "cN", 45, "See HPV-Associated Oroph"),
        ("Unknown Primary", "cN", 45, "The definitions of the N"),
        ("Unknown Primary", "cN", 46, "See Nasopharynx cN class"),
        ("Pleural Mesothe", "cT", 115, "See Figure 2."),
        ("Bone", "cT", 123, "See Figure 2."),
        ("Melanoma of Ski", "cT", 144, "The extent of the tumour"),
        ("Testis", "cT", 190, "Except for pTis and pT4,"),
        ("Brain and Spina", "cT", 225, "Not applicable for brain"),
        ("Brain and Spina", "cN", 225, "Not applicable for brain"),
    ]


def row(site, block, label, name=""):
    return next(it for it in part(site, name)[block]["items"] if it.get("c") == label)


def test_wrapped_lines_printed_too_far_left_stay_in_their_definition(sites):
    assert row(sites["Colon and Rectum"], "pM – Distant Metastasis*", "pM1c")["d"] == (
        "Metastasis to the peritoneum with or without other organ involvement"
    )
    assert row(sites["Gallbladder"], "pT – Primary Tumour", "pT2b")["d"] == (
        "Tumour invades perimuscular connective tissue on the hepatic side with no extension"
        " into the liver"
    )


@pytest.mark.parametrize(
    "name, part_name, text",
    [
        ("Vulva", "", "(including pelvic lymph node metastasis)"),
        ("Cervix Uteri", "", "(includes inguinal lymph nodes and intraperitoneal disease). It"),
        ("Uterus – Endometrium", "", "(excluding metastasis to vagina, pelvic serosa or adnexa,"),
        ("Uterine Sarcomas", "Adenosarcoma", "(excluding adnexa, pelvic and abdominal tissues)"),
    ],
)
def test_pm1_says_what_the_site_counts_as_distant_metastasis(sites, name, part_name, text):
    block = part(sites[name], part_name)["pM – Distant Metastasis*"]
    pm1 = block["items"][0]
    first, second = pm1["d"].split("\n")
    assert first == "Distant metastasis microscopically confirmed"
    assert second.startswith("Distant metastasis " + text)
    if name == "Vulva":
        assert (block["cols"][1], pm1["x"]) == ("FIGO stage", "IVB")
    else:
        assert "cols" not in block and "x" not in pm1


def test_bladder_suffixes_stand_above_the_t_list(sites):
    first = part(sites["Urinary Bladder"])["pT – Primary Tumour"]["items"][0]
    assert first["p"].startswith("The suffix (m) should be added") and "suffix (is)" in first["p"]


def test_larynx_brackets_join_their_rows(sites):
    rows = [(it["c"], it.get("n"), it.get("x")) for it in sites["Larynx"]["blocks"][0]["items"]]
    assert rows[1:6] == [
        ("a)", 3, "Epilarynx (including marginal zone)"),
        ("b)", None, None),
        ("c)", None, None),
        ("d)", 2, "Supraglottis excluding epilarynx"),
        ("e)", None, None),
    ]


def test_retinoblastoma_h_classification(sites):
    blocks = sites["Retinoblastoma"]["parts"][0]["blocks"]
    assert [b["h"][:2] for b in blocks][-2:] == ["pM", "He"]
    items = blocks[-1]["items"]
    assert [it.get("c") for it in items] == [None, "HX", "H0", "H1", None]
    assert items[3]["d"].split("\n") == [
        "Constitutional RB1 gene mutation, or,",
        "Bilateral retinoblastoma",
        (
            "Trilateral retinoblastoma (retinoblastoma and an intracranial primitive"
            " neuroectodermal tumour)"
        ),
        "Family history of retinoblastoma",
    ]
    assert items[4] == {"notes": ["The stage is not altered."]}


def test_uvea_figure_follows_the_sentence_that_names_it(sites):
    items = part(sites["Melanoma of Uvea"])["pT – Primary Tumour"]["items"]
    i = next(k for k, it in enumerate(items) if it.get("sub") == "Ciliary Body and Choroid")
    assert items[i + 1]["p"].endswith("(Figure 1).")
    assert items[i + 3]["c"] == "pT1"
    grid = items[i + 2]["grid"]
    # typed from the printed figure (p. 214), "." = shaded without a number
    assert ["".join(c or "." for c in r[1:]) for r in grid["rows"]] == [
        "....444",
        "...3344",
        ".333334",
        "2222334",
        "1112234",
        "1111224",
    ]
    assert ["".join(map(str, r)) for r in grid["shade"]] == [
        "4444444",
        "3333344",
        "3333334",
        "2222334",
        "1112234",
        "1111224",
    ]
    assert [r[0] for r in grid["rows"]] == [
        ">15",
        "12.1–15.0",
        "9.1–12.0",
        "6.1–9.0",
        "3.1–6.0",
        "≤ 3.0",
    ]


@needs_source
def test_a_figure_with_an_unclear_shade_stops_the_build():
    import pdfplumber

    from pathguide.icdo import SourceError
    from pathguide.tnm_figure import read_figure

    class Recoloured:
        """The page with the shade of one category changed."""

        def __init__(self, page, colour):
            self.page = page
            fills = [c for c in page.curves if c["fill"]]
            self.curves = [{**fills[0], "non_stroking_color": colour}, *fills[1:]]

        def __getattr__(self, name):
            return getattr(self.page, name)

    with pdfplumber.open(PDF) as pdf:
        page = pdf.pages[214 + OFFSET - 1]
        other = next(c for c in page.curves if c["fill"])["non_stroking_color"]
        assert read_figure(Recoloured(page, other), 214, "Figure 1")["cols"][0] == "≤ 3.0"
        same = [c for c in page.curves if c["fill"]][1]["non_stroking_color"]
        with pytest.raises(SourceError, match="one shade, two numbers"):
            read_figure(Recoloured(page, same), 214, "Figure 1")
