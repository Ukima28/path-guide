"""Step 5: site/data/topography.json holds every Topography row of ICD-O-4.xlsx exactly once,
with identical text, under the right code and heading, in file order; "Related list" rows keep
their "Bullet" rows. Expected rows are read here straight from the xlsx.
Tests that need the copyrighted source skip when sources/ICD-O-4.xlsx is absent."""

import json
from pathlib import Path

import openpyxl
import pytest

from pathguide import icdo, topography
from tests.test_morphology import TOPO_GOOD, make_xlsx

ROOT = Path(__file__).resolve().parent.parent
XLSX = ROOT / "sources" / "ICD-O-4.xlsx"
JSON_FILE = ROOT / "site" / "data" / "topography.json"

needs_source = pytest.mark.skipif(not XLSX.exists(), reason="sources/ICD-O-4.xlsx not present")


def strip(v):
    return v.strip() if isinstance(v, str) else v


@pytest.fixture(scope="module")
def sheet_rows():
    wb = openpyxl.load_workbook(XLSX, read_only=True)
    rows = [tuple(strip(c) for c in r[:3]) for r in wb["Topography"].iter_rows(values_only=True)]
    wb.close()
    start = rows.index(("ICDO4", "Level", "Term")) + 1
    return [r for r in rows[start:] if any(r)]


@pytest.fixture(scope="module")
def data():
    return json.loads(JSON_FILE.read_text(encoding="utf-8"))


def flatten(data):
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


def codes(data):
    return {c["code"]: c for c in icdo.iter_codes(data["groups"])}


@needs_source
def test_every_row_present_once_with_identical_text_in_file_order(sheet_rows, data):
    assert flatten(data) == sheet_rows


@needs_source
def test_json_on_disk_matches_a_fresh_build(data):
    fresh, warnings = topography.read_topography(XLSX)
    assert fresh == data, "site/data/topography.json is stale or was edited by hand: rebuild"
    assert warnings == []


@needs_source
def test_each_bullet_belongs_to_the_related_list_row_above_it(sheet_rows, data):
    expected_parent = {}  # (code, bullet text, occurrence) -> Related list text
    current = None
    for code, level, text in sheet_rows:
        if level == "Related list":
            current = (code, text)
        elif level == "Bullet":
            assert current and current[0] == code
            expected_parent[(code, text)] = current[1]
        else:
            current = None
    for c in codes(data).values():
        for t in c["terms"]:
            if t["level"] == "Bullet":
                parent = c["terms"][t["parent"]]
                assert parent["level"] == "Related list"
                assert expected_parent[(c["code"], t["text"])] == parent["text"]


def test_counts(data):
    assert topography.counts(data) == {
        "codes": 337,
        "Preferred": 337,
        "Synonym": 153,
        "Related": 629,
        "Related list": 18,
        "Bullet": 145,
        "headings": 79,
    }


def test_every_code_has_its_preferred_term_first_and_codes_are_unique(data):
    all_codes = list(icdo.iter_codes(data["groups"]))
    assert len({c["code"] for c in all_codes}) == len(all_codes) == 337
    for c in all_codes:
        assert c["terms"][0]["level"] == "Preferred"
        assert [t["level"] for t in c["terms"]].count("Preferred") == 1


def test_c44_3_skin_of_holds_its_seven_bullets(data):
    c = codes(data)["C44.3"]
    assert c["terms"][0] == {
        "level": "Preferred",
        "text": "Skin of other and unspecified parts of face",
    }
    assert c["terms"][1] == {"level": "Related list", "text": "Skin of:"}
    bullets = [t for t in c["terms"] if t["level"] == "Bullet"]
    assert [t["text"] for t in bullets] == [
        "cheek",
        "chin",
        "face",
        "forehead",
        "jaw",
        "nose",
        "temple",
    ]
    assert {t["parent"] for t in bullets} == {1}


def test_headings_are_system_groups_then_three_character_sites(data):
    assert len(data["groups"]) == 10
    first = data["groups"][0]
    assert (first["level"], first["range"], first["name"]) == (
        2,
        "C00-C14",
        "LIP, ORAL CAVITY AND PHARYNX",
    )
    site = first["items"][0]
    assert (site["level"], site["range"], site["name"]) == (3, "C00", "LIP")
    assert sum("name" in it for g in data["groups"] for it in g["items"]) == 69
    direct = {g["range"]: [it["code"] for it in g["items"] if "code" in it] for g in data["groups"]}
    # Codes sit under three-character sites, except C80 which has no level-3 heading in the file.
    assert {k: v for k, v in direct.items() if v} == {"C80": ["C80.0", "C80.9"]}


# --- list rules, on synthetic sheets (no real data) ---


def read(tmp_path, rows):
    path = make_xlsx(tmp_path, [(None, "1", "MORPHOLOGY")], topography_rows=rows)
    return topography.read_topography(path)


def test_synthetic_list_parses_with_parent_index(tmp_path):
    data, warnings = read(tmp_path, TOPO_GOOD)
    assert warnings == []
    terms = data["groups"][0]["items"][0]["items"][0]["terms"]
    assert terms == [
        {"level": "Preferred", "text": "Test site, part"},
        {"level": "Related list", "text": "Skin of:"},
        {"level": "Bullet", "text": "alpha", "parent": 1},
        {"level": "Bullet", "text": "beta", "parent": 1},
        {"level": "Related", "text": "Test related"},
    ]


@pytest.mark.parametrize(
    "extra, message",
    [
        ([("C90.1", "Preferred", "x"), ("C90.1", "Bullet", "orphan")], "not under a Related list"),
        (
            [
                ("C90.1", "Preferred", "x"),
                ("C90.1", "Related list", "Skin of:"),
                ("C90.1", "Related", "y"),
            ],
            "has no Bullet rows",
        ),
        (
            [("C90.1", "Preferred", "x"), ("C90.1", "Related list", "Skin of:")],
            "has no Bullet rows",
        ),
    ],
)
def test_broken_lists_fail_with_a_clear_message(tmp_path, extra, message):
    with pytest.raises(icdo.SourceError, match=message):
        read(tmp_path, TOPO_GOOD + extra)


def test_morphology_does_not_accept_list_rows(tmp_path):
    from pathguide import morphology

    path = make_xlsx(
        tmp_path,
        [
            (None, "1", "MORPHOLOGY"),
            ("100", "2", "G"),
            ("10000/0", "Preferred", "a"),
            ("10000/0", "Related list", "b"),
        ],
    )
    with pytest.raises(icdo.SourceError, match="unknown level"):
        morphology.read_morphology(path)
