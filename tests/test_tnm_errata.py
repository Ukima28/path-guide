"""Step 19: the official UICC errata of 21 August 2026 on the TNM pages (SPEC "Data").

The errata PDF is read here with pdfium, the build reads it with pdfplumber. Changing the build's
table must stop the build whenever a text is not in the book or not in the errata."""

import copy
import re
from dataclasses import replace

import pytest

from pathguide import changes, cli, tnm, tnm_errata
from pathguide.icdo import SourceError
from pathguide.tnm_errata import APPLIED, NOT_SHOWN, SKIN_HN
from tests.test_tnm import ERRATA, PDF, data, notes_of, part, sites  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (PDF.exists() and ERRATA.exists()), reason="sources/ not present"
)


@pytest.fixture(scope="module")
def printed():
    return tnm.read_tnm(PDF)[0]


@pytest.fixture(scope="module")
def errata_text():
    """The errata PDF as words with single spaces (pdfium)."""
    pdfium = pytest.importorskip("pypdfium2")
    doc = pdfium.PdfDocument(str(ERRATA))
    text = " ".join(page.get_textpage().get_text_range() for page in doc)
    return " ".join(re.sub("[\u2010\u2011\ufffe\x02]", "-", text).split())


def run(book):
    """The errata applied to a copy of the printed book: (data, review lines)."""
    out = copy.deepcopy(book)
    errata = tnm_errata.Errata(ERRATA)
    for system in out["systems"]:
        for site in system["sites"]:
            errata.apply(site)
    return out, errata.finish(out["systems"])


# --- what changed on the site ----------------------------------------------------------------


def changed_lines(printed, data):  # noqa: F811
    old, new = ({k: v for k, v in changes._tnm_places(x)} for x in (printed, data))
    assert list(old) == list(new)
    return {
        (place.split(" | ", 1)[1], line.key, line.text)
        for place in new
        for line in set(new[place]) ^ set(old[place])
    }


def test_only_the_corrected_places_differ_from_the_printed_book(printed, data):  # noqa: F811
    where = {(place.split(" | ")[0][:20], key) for place, key, _ in changed_lines(printed, data)}
    assert where == {
        ("Oral Cavity and Muco", "pT4a"),
        ("Salivary Glands", "pT3"),
        ("Salivary Glands", "note"),
        ("Thyroid Gland", "pT4a"),
        ("Well-Differentiated ", "pT1"),
        ("Well-Differentiated ", "pT1a"),
        ("Well-Differentiated ", "pT1b"),
        ("Well-Differentiated ", "pT2"),  # colon and rectum, pancreas
        ("Well-Differentiated ", "pT3"),
        ("Lung", "note"),
        ("Gastrointestinal Str", "note"),
        ("Carcinoma of Skin (e", "note"),
        ("Carcinoma of Skin of", "note"),
        ("Breast Tumours", "pN3b"),
        ("Vulva", "pN1b"),
        ("Vulva", "pN1c"),
        ("Retinoblastoma", "HX"),
    }


def test_every_new_word_is_printed_in_the_errata(errata_text):
    """Word for word, spaces included; the exceptions are print slips of the errata itself."""
    text = errata_text.replace("thick ness", "thickness").replace(" 2cm ", " 2 cm ")
    text = text.replace("thyroid capsule and", "thyroid and")  # "capsule" is crossed out there
    text = re.sub(r"glands 1 ?\.", "glands*.", text)  # its mark 1 is the book's *
    missing = [e.new for edits in APPLIED.values() for e in edits if e.new not in text]
    assert missing == []


def test_corrected_texts(sites):  # noqa: F811
    def row(site, block, label, name=""):
        items = part(sites[site], name)[block]["items"]
        return next(it for it in items if it.get("c") == label)

    pt, pn = "pT – Primary Tumour", "pN – Regional Lymph Nodes"
    assert row("Thyroid Gland", pt + "*", "pT4a")["d"].startswith(
        "Tumour extends beyond the thyroid and invades any of the following:"
    )
    assert row(tnm_errata.NET, pt, "pT1b", tnm_errata.NET_COLON)["d"] == (
        "Tumour more than 1 cm but less than or equal to 2 cm in greatest dimension"
    )
    # only the corrected words change: the book's footnote mark stays
    assert row(tnm_errata.NET, pt + " <sup>a</sup>", "pT3", tnm_errata.NET_PANCREAS)["d"] == (
        "Tumour limited to pancreas, <sup>b</sup> more than 4 cm in greatest dimension or invading"
        " duodenum, ampulla of Vater or bile duct"
    )
    labels = [it["c"] for it in part(sites["Vulva"])[pn]["items"] if "c" in it]
    assert labels[-3:] == ["pN1b", "pN1c", "pN2"]
    assert (row("Vulva", pn, "pN1b")["x"], row("Vulva", pn, "pN1c")["x"]) == ("IIIB", "IIIC")
    skin = notes_of(part(sites[SKIN_HN])[pn])
    assert skin[0].startswith("Pathological extranodal extension (pENE)")
    assert skin[2] == "* Reference" and "nerve caliber" in skin[3]  # an article title: as printed


def test_c_labels_written_in_the_errata_text_are_not_renamed(sites):  # noqa: F811
    lung = notes_of(part(sites["Lung"])["pT – Primary Tumour*"])
    note = next(n for n in lung if n.startswith("<sup>a</sup>"))
    assert "≤3.0 cm for cTis (AIS). For pTis (AIS), the tumor" in note
    gist = notes_of(part(sites[tnm_errata.GIST])["pN – Regional Lymph Nodes"])
    assert gist[0].endswith("could be considered cN0 instead of NX or pNX.")


# --- the review list -------------------------------------------------------------------------


def test_every_errata_item_has_a_status(printed, errata_text):
    lines = [x for x in run(printed)[1][1:] if not x.startswith("    ")]
    refs = re.findall(
        r"Throughout:|\b(?:[pP]|page) \d+,? (?:- )?(?:lines? \d+|Reference to be)", errata_text
    )
    # the first page also lists two items as new in this version
    assert len(lines) == len(set(refs)) == 35
    assert sum(x.endswith(": applied") for x in lines) == len(APPLIED) == 12
    assert sum(": not shown on the site (" in x for x in lines) == len(NOT_SHOWN) == 23


# --- what must stop the build ----------------------------------------------------------------


def broken(monkeypatch, printed, item, n, **fields):
    edits = list(APPLIED[item])
    edits[n] = replace(edits[n], **fields)
    monkeypatch.setitem(APPLIED, item, edits)
    with pytest.raises(SourceError) as e:
        run(printed)
    return str(e.value)


def test_wrong_currently_text(monkeypatch, printed):
    text = "internal ipsilateral mammary limph"
    assert "found 0 times" in broken(monkeypatch, printed, "p 155 line 17", 0, old=text)


def test_currently_text_that_the_errata_does_not_quote(monkeypatch, printed):
    text = "ipsilateral mammary lymph node(s) in the presence"
    assert '"Currently"' in broken(monkeypatch, printed, "p 155 line 17", 0, old=text)


def test_currently_text_found_twice(monkeypatch, printed):
    message = broken(monkeypatch, printed, "p 155 line 17", 0, old="mammary lymph node")
    assert re.search(r"found [2-9] times", message)


@pytest.mark.parametrize(
    "item, n, text",
    [
        ("p 155 line 17", 0, "ipsilateral internal mamary lymph"),
        ("P 103 line 13", 1, "less than 1 cm in greatest dimension"),  # half corrected
        ("page 53, line 27", 0, "beyond the thyroid capsule"),  # crossed out in the errata
        ("p 130 line 7", 0, "could be considered pN0 instead"),
        ("p 140 - line 10", 1, "A soft tissue deposit should be considered as one lymph node"),
        ("p 161 line 14", 1, "Tumour involvement of regional lymph nodes"),
    ],
)
def test_wrong_correction_text(monkeypatch, printed, item, n, text):
    if item == "p 161 line 14":  # the whole row is compared, with its FIGO stage
        message = broken(monkeypatch, printed, item, n, column="IIIB")
    else:
        message = broken(monkeypatch, printed, item, n, new=text)
    assert '"Correction"' in message


def test_an_errata_item_missing_from_the_table(monkeypatch, printed):
    monkeypatch.delitem(NOT_SHOWN, "p 162")
    with pytest.raises(SourceError, match=r"not in the table: \['p 162'\]"):
        run(printed)


def test_an_item_wrongly_marked_as_not_shown(monkeypatch, printed):
    monkeypatch.delitem(APPLIED, "p 155 line 17")
    monkeypatch.setitem(NOT_SHOWN, "p 155 line 17", ("?", "internal ipsilateral mammary lymph"))
    with pytest.raises(SourceError, match="on the site"):
        run(printed)


def test_build_stops_without_the_errata_pdf(tmp_path, capsys):
    for name in (cli.ICDO_FILE, cli.TNM_FILE):
        (tmp_path / name).symlink_to(PDF.parent / name)
    assert cli.build(sources=tmp_path, out=tmp_path / "data") == 1
    assert cli.ERRATA_FILE in capsys.readouterr().err
    assert not (tmp_path / "data").exists()
