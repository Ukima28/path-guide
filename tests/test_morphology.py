"""Step 2: site/data/morphology.json holds every Morphology row of ICD-O-4.xlsx exactly once,
with identical text, under the right code and heading, in file order.

The expected rows are read here straight from the xlsx, independently of pathguide.morphology.
Tests that need the copyrighted source skip when sources/ICD-O-4.xlsx is absent.
"""

import json
from pathlib import Path

import openpyxl
import pytest

from pathguide import cli, morphology

ROOT = Path(__file__).resolve().parent.parent
XLSX = ROOT / "sources" / "ICD-O-4.xlsx"
JSON_FILE = ROOT / "site" / "data" / "morphology.json"
TERM_LEVELS = {"Preferred", "Synonym", "Related"}

needs_source = pytest.mark.skipif(not XLSX.exists(), reason="sources/ICD-O-4.xlsx not present")


def strip(v):
    return v.strip() if isinstance(v, str) else v


@pytest.fixture(scope="module")
def sheet_rows():
    """(code, level, term) for every row below the column header, text trimmed."""
    wb = openpyxl.load_workbook(XLSX, read_only=True)
    rows = [tuple(strip(c) for c in r[:3]) for r in wb["Morphology"].iter_rows(values_only=True)]
    wb.close()
    start = rows.index(("ICDO4", "Level", "Term")) + 1
    return [r for r in rows[start:] if any(r)]


@pytest.fixture(scope="module")
def data():
    return json.loads(JSON_FILE.read_text(encoding="utf-8"))


def flatten(data):
    """The JSON turned back into sheet rows, in its own order."""
    out = [(None, "1", data["title"])]

    def walk(items):
        for it in items:
            if "code" in it:
                out.extend((it["code"], t["level"], t["text"]) for t in it["terms"])
            else:
                out.append((it["range"], str(it["level"]), it["name"]))
                walk(it["items"])

    walk(data["groups"])
    return out


@needs_source
def test_every_row_present_once_with_identical_text_in_file_order(sheet_rows, data):
    assert flatten(data) == sheet_rows


@needs_source
def test_json_on_disk_matches_a_fresh_build(data):
    fresh, _ = morphology.read_morphology(XLSX)
    assert fresh == data, "site/data/morphology.json is stale or was edited by hand: rebuild"


def test_counts(data):
    c = morphology.counts(data)
    # 2390 codes: 85032/0 has a Synonym and a Related row but no Preferred row in the file.
    assert c == {
        "codes": 2390,
        "Preferred": 2389,
        "Synonym": 2109,
        "Related": 222,
        "Related list": 0,
        "Bullet": 0,
        "headings": 59,
    }


def test_only_85032_0_lacks_a_preferred_term_and_preferred_is_always_first(data):
    codes = list(morphology.iter_codes(data["groups"]))
    no_pref = [c["code"] for c in codes if c["terms"][0]["level"] != "Preferred"]
    assert no_pref == ["85032/0"]
    for c in codes:
        assert [t["level"] for t in c["terms"]].count("Preferred") <= 1
    assert len({c["code"] for c in codes}) == len(codes), "a code appears twice"


def test_80000_3_has_its_five_other_terms_in_file_order(data):
    code = next(c for c in morphology.iter_codes(data["groups"]) if c["code"] == "80000/3")
    assert code["terms"][0] == {"level": "Preferred", "text": "Neoplasm, malignant, NOS"}
    assert [t["text"] for t in code["terms"][1:]] == [
        "Blastoma, NOS",
        "Tumour, malignant, NOS",
        "Cancer",
        "Malignancy",
        "Unclassified tumour, malignant, NOS",
    ]


def test_level_3_groups_sit_inside_lymphomas_and_leukaemias(data):
    parents = {
        g["name"]: [i["name"] for i in g["items"] if "name" in i]
        for g in data["groups"]
        if any("name" in i for i in g["items"])
    }
    assert parents == {
        "Hodgkin and non-Hodgkin lymphomas": [
            "Malignant lymphomas, NOS or diffuse",
            "Hodgkin lymphomas",
            "Non-Hodgkin lymphomas",
            "Mature B-cell lymphomas",
            "Mature T- and NK-cell lymphomas",
            "Precursor cell lymphoblastic lymphomas",
        ],
        "Leukaemias": [
            "Leukaemias, NOS",
            "Lymphoid leukaemias",
            "Myeloid leukaemias",
            "Other leukaemias",
        ],
    }


def test_no_text_has_surrounding_whitespace(data):
    for code, _, text in flatten(data):
        assert text == text.strip()
        assert code is None or code == code.strip()


# --- error cases, on small synthetic workbooks (no real data) ---


def make_xlsx(tmp_path, rows, sheet="Morphology", topography_rows=None):
    """A small synthetic ICD-O-4.xlsx (no real data); Topography sheet added when given."""
    wb = openpyxl.Workbook()
    sheets = [(sheet, rows)] + ([("Topography", topography_rows)] if topography_rows else [])
    for i, (title, sheet_rows) in enumerate(sheets):
        ws = wb.active if i == 0 else wb.create_sheet()
        ws.title = title
        ws.append([f"ICD-O-4 {title}"])
        ws.append(["ICDO4", "Level", "Term"])
        for r in sheet_rows:
            ws.append(list(r))
    path = tmp_path / "ICD-O-4.xlsx"
    wb.save(path)
    return path


GOOD = [
    (None, "1", "MORPHOLOGY"),
    ("100-101", "2", "Test group  "),
    ("10000/0", "Preferred", "  Alpha term "),
    ("10000/0", "Synonym", "Alpha,  two spaces"),
    ("110", "3", "Sub group"),
    ("11000/3", "Preferred", "Beta term"),
    ("11000/3", "Related", "Beta related"),
]


def test_synthetic_file_parses_and_trims_only_the_ends(tmp_path):
    data, warnings = morphology.read_morphology(make_xlsx(tmp_path, GOOD))
    assert warnings == []
    assert data["groups"][0]["name"] == "Test group"
    alpha = data["groups"][0]["items"][0]
    assert alpha["terms"] == [
        {"level": "Preferred", "text": "Alpha term"},
        {"level": "Synonym", "text": "Alpha,  two spaces"},
    ]
    sub = data["groups"][0]["items"][1]
    assert (sub["level"], sub["range"], sub["name"]) == (3, "110", "Sub group")
    assert [c["code"] for c in morphology.iter_codes(data["groups"])] == ["10000/0", "11000/3"]


@pytest.mark.parametrize(
    "rows, message",
    [
        (GOOD + [("10000/0", "Synonym", "back again")], "appears again"),
        (GOOD + [("12000/0", "Obsolete", "x")], "unknown level"),
        (GOOD + [(None, "Synonym", "no code")], "has no code"),
        (GOOD + [("12000/0", "Synonym", "a"), ("12000/0", "Preferred", "b")], "not its first row"),
        ([("10000/0", "Preferred", "x")], "before any heading"),
        ([(None, "3", "orphan")], "before any level-2"),
        (GOOD + [("12000/0", "Synonym", None)], "empty term"),
    ],
)
def test_bad_source_layout_fails_with_a_clear_message(tmp_path, rows, message):
    with pytest.raises(morphology.SourceError, match=message):
        morphology.read_morphology(make_xlsx(tmp_path, rows))


def test_missing_sheet_or_header_fails(tmp_path):
    with pytest.raises(morphology.SourceError, match="no sheet"):
        morphology.read_morphology(make_xlsx(tmp_path, GOOD, sheet="Other"))
    wb = openpyxl.Workbook()
    wb.active.title = "Morphology"
    wb.active.append(["code", "level", "term"])
    wb.save(tmp_path / "noheader.xlsx")
    with pytest.raises(morphology.SourceError, match="column header"):
        morphology.read_morphology(tmp_path / "noheader.xlsx")


def test_build_reports_missing_source_and_writes_nothing(tmp_path, capsys):
    assert cli.build(sources=tmp_path, out=tmp_path / "data") == 1
    assert "not found" in capsys.readouterr().err
    assert not (tmp_path / "data").exists()


TOPO_GOOD = [
    (None, "1", "TOPOGRAPHY"),
    ("C90-C91", "2", "TEST SYSTEM"),
    ("C90", "3", "TEST SITE"),
    ("C90.0", "Preferred", "Test site, part"),
    ("C90.0", "Related list", "Skin of:"),
    ("C90.0", "Bullet", "alpha"),
    ("C90.0", "Bullet", "beta"),
    ("C90.0", "Related", "Test related"),
]


def test_build_writes_json_and_prints_counts(tmp_path, capsys):
    make_xlsx(tmp_path, GOOD, topography_rows=TOPO_GOOD)
    assert cli.build(sources=tmp_path, out=tmp_path / "data") == 0
    out = capsys.readouterr().out
    assert "morphology.json: 2 codes, 2 Preferred, 1 Synonym, 1 Related, 2 headings" in out
    assert (
        "topography.json: 1 codes, 1 Preferred, 1 Related, 1 Related list, 2 Bullet, 2 headings"
        in out
    )
    written = json.loads((tmp_path / "data" / "morphology.json").read_text(encoding="utf-8"))
    assert written == morphology.read_morphology(tmp_path / "ICD-O-4.xlsx")[0]


def test_build_writes_nothing_when_a_sheet_is_broken(tmp_path, capsys):
    make_xlsx(tmp_path, GOOD, topography_rows=[*TOPO_GOOD, ("C90.1", "Bullet", "orphan")])
    assert cli.build(sources=tmp_path, out=tmp_path / "data") == 1
    assert "not under a Related list" in capsys.readouterr().err
    assert not (tmp_path / "data").exists()
