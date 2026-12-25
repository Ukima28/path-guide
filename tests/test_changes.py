"""Step 16a: the change report at the end of `pathguide build` (SPEC "Data")."""

import copy
import json
import shutil
import zipfile
from pathlib import Path

import openpyxl
import pytest

from pathguide import changes, cli

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "sources"
DATA = ROOT / "site" / "data"
FILES = ["morphology.json", "topography.json", "tnm.json", "who.json"]


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def code(c, *terms):
    return {"code": c, "terms": [{"level": lv, "text": t} for lv, t in terms]}


def icdo(*codes, name="Test group"):
    return {
        "title": "T",
        "groups": [{"level": 2, "range": "123", "name": name, "items": list(codes)}],
    }


A = code("1230/0", ("Preferred", "Alpha"), ("Synonym", "Alef"), ("Related", "Alfa"))
B = code("1230/3", ("Preferred", "Beta"))
C = code("1231/3", ("Preferred", "Gamma"))


def icdo_report(old, new):
    return changes.report("morphology.json", old, new)


@pytest.mark.parametrize("name", FILES)
def test_identical_data_gives_no_changes(name):
    data = load(name)
    assert changes.report(name, data, copy.deepcopy(data)) == [f"{name}: no changes"]


def test_icdo_code_added_and_removed():
    assert icdo_report(icdo(A, B), icdo(A, C)) == [
        "morphology.json: 2 added, 2 removed",
        "  1230/3 (removed)",
        "    - group: 123 Test group",
        "    - Preferred: Beta",
        "  1231/3 (new)",
        "    + group: 123 Test group",
        "    + Preferred: Gamma",
    ]


def test_icdo_term_added_removed_and_changed():
    new = code("1230/0", ("Preferred", "Alpha, NOS"), ("Synonym", "Alef"), ("Synonym", "Aleph"))
    assert icdo_report(icdo(A), icdo(new)) == [
        "morphology.json: 1 added, 1 removed, 1 changed",
        "  1230/0",
        "    ~ Preferred: Alpha",
        "        → Alpha, NOS",
        "    - Related: Alfa",
        "    + Synonym: Aleph",
    ]


def test_icdo_unrelated_terms_are_not_paired_as_a_change():
    """A synonym dropped in one place and another one added elsewhere are two events."""
    old = code("1", ("Preferred", "P"), ("Synonym", "one"), ("Synonym", "two"))
    new = code("1", ("Preferred", "P"), ("Synonym", "two"), ("Synonym", "three"))
    assert icdo_report(icdo(old), icdo(new))[2:] == ["    - Synonym: one", "    + Synonym: three"]


def test_icdo_same_term_with_another_level():
    new = code("1230/0", ("Preferred", "Alpha"), ("Synonym", "Alef"), ("Synonym", "Alfa"))
    assert icdo_report(icdo(A), icdo(new)) == [
        "morphology.json: 1 changed",
        "  1230/0",
        "    ~ Related → Synonym: Alfa",
    ]


def test_icdo_heading_renamed_is_reported_for_the_heading_and_its_codes():
    assert icdo_report(icdo(B), icdo(B, name="New name")) == [
        "morphology.json: 2 changed",
        "  headings",
        "    ~ 123: Test group",
        "        → New name",
        "  1230/3",
        "    ~ group: 123 Test group",
        "        → 123 New name",
    ]


def test_moved_terms_and_codes():
    new = code("1230/0", ("Preferred", "Alpha"), ("Related", "Alfa"), ("Synonym", "Alef"))
    out = icdo_report(icdo(A), icdo(new))
    assert out[0] == "morphology.json: 1 moved"
    assert len(out) == 3 and "(moved)" in out[2]
    out = icdo_report(icdo(A, B, C), icdo(C, A, B))
    assert out == ["morphology.json: 1 moved", "  1231/3 (moved)"]


def who(*items):
    section = {"title": "Section", "items": list(items)}
    return {
        "title": "WHO groups",
        "systems": [{"name": "Sys", "title": None, "sections": [section]}],
    }


def test_who_entity_changes_name_the_system_and_section():
    old = who({"text": "Head", "heading": True, "items": [{"code": "8000/3", "text": "One"}]})
    new = who(
        {
            "text": "Head",
            "heading": True,
            "items": [{"code": "8000/3", "text": "One, NOS"}, {"text": "Two"}],
        }
    )
    assert changes.report("who.json", old, new) == [
        "who.json: 1 added, 1 changed",
        "  Sys | Section",
        "    ~ 8000/3: One",
        "        → One, NOS",
        "    + Two",
    ]


def test_who_change_of_level_or_italics_only_is_reported():
    a, b = {"code": "1/0", "text": "One"}, {"code": "2/0", "text": "Two"}
    nested = who({**a, "items": [b]})
    assert changes.report("who.json", nested, who(a, b)) == [
        "who.json: 1 changed",
        "  Sys | Section",
        "    ~ 2/0: Two [depth: 1 → 0]",
    ]
    italic = who(a, {**b, "italic": [[0, 3]]})
    assert changes.report("who.json", who(a, b), italic)[2] == (
        "    ~ 2/0: Two [italic: None → [[0, 3]]]"
    )


def tnm(*items, h="pN – Nodes", page=1):
    part = {"name": "", "blocks": [{"h": h, "items": list(items)}]}
    site = {"name": "Vulva", "page": page, "blocks": [], "parts": [part]}
    return {"systems": [{"name": "Gyn", "sites": [site]}]}


def cat(c, d, lv=0, **extra):
    return {"c": c, "d": d, "l": lv, **extra}


def test_tnm_category_split_in_two_and_a_note_added():
    old = tnm(cat("pN1b", "Big N1c; ENE", x="IIIB"), cat("pN2", "Fixed"))
    new = tnm(
        cat("pN1b", "Big", x="IIIB"),
        cat("pN1c", "ENE\nor\nmore", x="IIIC"),
        cat("pN2", "Fixed"),
        {"notes": ["* A note"]},
    )
    assert changes.report("tnm.json", old, new) == [
        "tnm.json: 2 added, 1 changed",
        "  Gyn | Vulva | pN – Nodes",
        "    ~ pN1b: Big N1c; ENE",
        "        → Big",
        "    + pN1c: ENE ⏎ or ⏎ more [column: IIIC]",
        "    + note: * A note",
    ]


@pytest.mark.parametrize("name", FILES)
def test_no_leaf_of_the_data_can_change_unnoticed(name):
    """Change every kind of value in the real data once: the report is never "no changes"."""
    data = load(name)
    paths = {}  # kind of value (keys without list positions) -> path to its first example

    def walk(node, path):
        for k, v in node.items() if isinstance(node, dict) else enumerate(node):
            if isinstance(v, dict | list):
                walk(v, [*path, k])
            else:
                paths.setdefault(tuple(x for x in [*path, k] if isinstance(x, str)), [*path, k])

    walk(data, [])
    assert paths
    for path in paths.values():
        other = copy.deepcopy(data)
        node = other
        for k in path[:-1]:
            node = node[k]
        v = node[path[-1]]
        node[path[-1]] = v + 1 if type(v) is int else f"{v} changed"
        out = changes.report(name, data, other)
        assert out[0] != f"{name}: no changes", path
        assert len(out) > 1, path


def test_first_build_has_nothing_to_compare_with():
    assert changes.report("who.json", None, who()) == ["who.json: new file, nothing to compare"]


# ---- the whole build, on copies of the sources ----

cli_files = (cli.ICDO_FILE, cli.WHO_FILE, cli.TNM_FILE, cli.ERRATA_FILE)
needs_sources = pytest.mark.skipif(
    not all((SOURCES / f).exists() for f in cli_files),
    reason="sources/ not present",
)


def changes_of(out: str) -> list[str]:
    return out.split(cli.CHANGES_TITLE + "\n")[1].splitlines()


@needs_sources
def test_modified_xlsx_and_docx_give_exactly_the_expected_report(tmp_path, capsys):
    data = tmp_path / "data"
    shutil.copytree(DATA, data)
    wb = openpyxl.load_workbook(SOURCES / cli.ICDO_FILE)
    ws = wb["Morphology"]
    row = next(r for r in ws.iter_rows() if r[0].value == "80000/3" and r[2].value == "Cancer")
    row[2].value = "Cancer, test"
    ws = wb["Topography"]
    rows = [r for r in ws.iter_rows() if r[0].value == "C18.1"]
    ws.insert_rows(rows[-1][0].row + 1)
    for col, v in enumerate(("C18.1", "Synonym", "Test synonym"), start=1):
        ws.cell(rows[-1][0].row + 1, col, v)
    wb.save(tmp_path / cli.ICDO_FILE)
    with (
        zipfile.ZipFile(SOURCES / cli.WHO_FILE) as src,
        zipfile.ZipFile(tmp_path / cli.WHO_FILE, "w") as dst,
    ):
        xml = src.read("word/document.xml").decode("utf-8")
        assert xml.count("8052F/0") == 1
        dst.writestr("word/document.xml", xml.replace("8052F/0", "8052T/0"))
    assert cli.build(sources=tmp_path, out=data) == 0
    assert changes_of(capsys.readouterr().out) == [
        "morphology.json: 1 changed",
        "  80000/3",
        "    ~ Synonym: Cancer",
        "        → Cancer, test",
        "topography.json: 1 added",
        "  C18.1",
        "    + Synonym: Test synonym",
        "who.json: 1 changed",
        "  Digestive | ICD-O coding of tumours of the oesophagus",
        "    ~ 8052F/0 → 8052T/0: Oesophageal epidermoid metaplasia",
    ]


@needs_sources
def test_original_sources_report_only_what_was_changed_in_the_current_data(tmp_path, capsys):
    """One build of the originals over a tnm.json with one altered category; the other files
    are untouched. Afterwards every file equals the site data again."""
    data = tmp_path / "data"
    shutil.copytree(DATA, data)
    altered = load("tnm.json")
    row = altered["systems"][0]["sites"][0]["parts"][0]["blocks"][0]["items"][3]
    assert row["c"] == "pT1"
    right, row["d"] = row["d"], "Old wording"
    (data / "tnm.json").write_text(json.dumps(altered), encoding="utf-8")
    assert cli.build(sources=SOURCES, out=data) == 0
    assert changes_of(capsys.readouterr().out) == [
        "morphology.json: no changes",
        "topography.json: no changes",
        "tnm.json: 1 changed",
        "  Head and Neck Tumours | Oral Cavity and Mucosal Lip | pT – Primary Tumour",
        "    ~ pT1: Old wording",
        f"        → {right}",
        "who.json: no changes",
    ]
    for name in FILES:
        assert (data / name).read_bytes() == (DATA / name).read_bytes(), name
