"""Step 23: WHO groups and TNM 9: title band with a search box that stays visible, systems folded
to the left edge, search over all systems (SPEC "Search in WHO groups and TNM 9")."""

import json
import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

from tests.conftest import DESKTOP, PHONE, TABLET, WIDTHS

DATA = Path(__file__).resolve().parent.parent / "site/data"
WHO = json.loads((DATA / "who.json").read_text("utf-8"))
TNM = json.loads((DATA / "tnm.json").read_text("utf-8"))


def open_book(page: Page, book: str, width: int = DESKTOP):
    page.set_viewport_size({"width": width, "height": 800})
    page.goto(f"/#{book}")
    expect(page.locator(".ptitle")).not_to_be_empty()


def search(page: Page, q: str):
    page.locator(".hero input").fill(q)
    expect(page.locator(".found")).to_be_visible()
    expect(page.locator(".page")).to_be_hidden()


def who_nodes():
    """(system, section title, code, text) of every line."""

    def walk(items, *where):
        for n in items:
            yield (*where, n.get("code", ""), n["text"])
            yield from walk(n.get("items", []), *where)

    for system in WHO["systems"]:
        for sec in system["sections"]:
            yield from walk(sec["items"], system["name"], sec["title"])


# --- title band and systems ----------------------------------------------------------------


@pytest.mark.parametrize("book", ["who", "tnm"])
@pytest.mark.parametrize("width", WIDTHS)
def test_search_box_stays_visible_while_scrolling(page: Page, book: str, width: int):
    open_book(page, book, width)
    page.evaluate("window.scrollTo(0, 500)")
    box = page.locator(".search").bounding_box()
    assert 0 <= box["y"] < 30
    assert page.evaluate("document.documentElement.scrollWidth") <= width


@pytest.mark.parametrize("book", ["who", "tnm"])
@pytest.mark.parametrize("width", [TABLET, DESKTOP])
def test_systems_are_folded_until_opened(page: Page, book: str, width: int):
    open_book(page, book, width)
    toggle, systems = page.get_by_role("button", name="Systems"), page.locator(".slots")
    expect(systems).to_be_hidden()
    before = page.locator(".page").bounding_box()["width"]
    toggle.click()
    expect(systems).to_be_visible()
    assert page.locator(".page").bounding_box()["width"] < before
    # it stays open on the next system or site, and on the other pages with groups
    page.goto("/#who/skin" if book == "who" else "/#tnm/skin-tumours/melanoma-of-skin")
    expect(page.locator(".ptitle")).to_have_text("Skin" if book == "who" else "Melanoma of Skin")
    expect(systems).to_be_visible()
    toggle.click()
    expect(systems).to_be_hidden()


@pytest.mark.parametrize("book", ["who", "tnm"])
def test_phone_shows_the_strip_and_no_button(page: Page, book: str):
    open_book(page, book, PHONE)
    expect(page.locator(".gtoggle")).to_be_hidden()
    expect(page.locator(".slots")).to_be_visible()


# --- WHO search ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "query, prefixes", [("8272/3", ["8272/3"]), ("82723", ["8272/3", "82723"])]
)
def test_who_code_finds_every_line_with_the_code_as_printed(page: Page, query, prefixes):
    open_book(page, "who")
    search(page, query)
    expected = [n for n in who_nodes() if n[2].startswith(tuple(prefixes))]
    assert expected and any(n[2].endswith("*") for n in expected)
    more = page.locator(".moreb")
    while more.count():
        more.click()
    got = page.locator(".found .ent").evaluate_all(
        "es => es.map(e => [e.querySelector('.code').textContent, e.querySelector('.name').textContent])"
    )
    assert got == [[n[2], n[3]] for n in expected]
    expect(page.locator(".found .fu")).to_have_count(len({n[:2] for n in expected}))


def test_who_4_digit_code_is_not_converted_to_5_characters(page: Page):
    open_book(page, "who")
    search(page, "8140/3")
    codes = set(page.locator(".found .code").all_text_contents())
    assert codes and all(c.startswith("8140/3") for c in codes)
    search(page, "81400/3")
    expect(page.locator(".found .code").first).to_have_text("81400/3")


@pytest.mark.parametrize("width", [PHONE, DESKTOP])
def test_who_result_opens_its_line_and_the_way_back(page: Page, width: int):
    open_book(page, "who", width)
    search(page, "oesophagus adenocarcinoma")
    expect(page.locator(".found h2").first).to_have_text("Digestive")
    page.locator(".found .ent").first.click()
    expect(page).to_have_url(re.compile("#who/digestive$"))
    hit = page.locator(".wtree .hit")
    expect(hit).to_have_count(1)
    expect(hit).to_be_in_viewport()
    expect(hit.locator(".code")).to_have_text("81400/3")
    expect(page.locator(".hero input")).to_have_value("")
    back = page.locator(".backf")
    expect(back).to_be_in_viewport()
    back.click()
    expect(page.locator(".hero input")).to_have_value("oesophagus adenocarcinoma")
    expect(page.locator(".found .ent").first).to_be_visible()


def test_who_section_found_by_name_comes_first_and_a_folded_heading_opens(page: Page):
    open_book(page, "who/thoracic")
    lung = page.locator(".wsec").first
    lung.locator(".wsb").click()
    lung.locator("[data-all='0']").click()  # all headings closed
    search(page, "tumours of the lung")
    expect(page.locator(".found .fu").first).to_have_text("ICD-O coding of tumours of the lung")
    search(page, "minimally invasive adenocarcinoma lung")
    found = page.locator(".found .fr")
    name = "Minimally invasive adenocarcinoma"  # a heading and the two entities under it
    expect(found).to_have_text([name, f"8256/3{name}, non-mucinous", f"8257/3{name}, mucinous"])
    found.nth(1).click()
    expect(page.locator(".wtree .hit .code")).to_have_text("8256/3")
    expect(page.locator(".wtree .hit")).to_be_in_viewport()


def test_accents_dashes_and_nothing_found(page: Page):
    open_book(page, "who")
    search(page, "sezary")
    expect(page.locator(".found .name").first).to_contain_text("Sézary")
    search(page, "zzzz")
    expect(page.locator(".found")).to_have_text("Nothing found for “zzzz”.")
    page.keyboard.press("Escape")
    expect(page.locator(".found")).to_be_hidden()
    expect(page.locator(".ptitle")).to_be_visible()


# --- TNM search ----------------------------------------------------------------------------


def test_tnm_site_by_name_comes_first(page: Page):
    open_book(page, "tnm")
    search(page, "stomach")
    expect(page.locator(".found .fu").first).to_have_text("Stomach")
    search(page, "gynaecological")
    sites = next(s for s in TNM["systems"] if s["name"].startswith("Gyn"))["sites"]
    expect(page.locator(".found .fu")).to_have_text([s["name"] for s in sites])
    page.locator(".found .ful").nth(1).click()
    expect(page.locator(".ptitle")).to_have_text(sites[1]["name"])
    assert page.evaluate("window.scrollY") == 0


@pytest.mark.parametrize("query", ["C16.0", "c160"])
def test_tnm_subsite_code_opens_the_closed_block(page: Page, query: str):
    open_book(page, "tnm")
    search(page, query)
    page.locator(".found .cat", has_text="C16.0").first.click()
    expect(page.locator(".ptitle")).to_have_text("Stomach")
    expect(page.locator(".ss-b")).to_have_attribute("aria-expanded", "true")
    expect(page.locator(".blk.ss .hit")).to_contain_text("C16.0")
    expect(page.locator(".blk.ss .hit")).to_be_in_viewport()


@pytest.mark.parametrize("width", [360, TABLET, DESKTOP])
def test_tnm_category_of_a_site(page: Page, width: int):
    open_book(page, "tnm", width)
    search(page, "breast pN3b")
    expect(page.locator(".found .lab")).to_have_text(["pN3b"])
    expect(page.locator(".jump:visible")).to_have_count(0)
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    page.locator(".found .cat").click()
    expect(page.locator(".tnm-site .hit .lab")).to_have_text("pN3b")
    expect(page.locator(".tnm-site .hit")).to_be_in_viewport()
    expect(page.locator(".hero .jump button")).to_have_text(["pT", "pN", "pM"])


@pytest.mark.parametrize(
    "query, site, text",
    [
        ("suffix (is)", "Urinary Bladder", "The suffix (m)"),  # a text
        ("perineural caliber", "Carcinoma of Skin", "Perineural"),  # a note
        ("larynx epilarynx", "Larynx", "Epilarynx"),  # the text of a bracket
        ("afp 5000", "Testis", "S1"),  # a table
        ("heritable h1", "Retinoblastoma", "Bilateral"),
        ("serum markers", "Testis", "S – Serum Tumour Markers"),  # a heading
    ],
)
def test_tnm_every_kind_of_text_is_found(page: Page, query: str, site: str, text: str):
    open_book(page, "tnm")
    search(page, query)
    expect(page.locator(".found .fu", has_text=re.compile(f"^{site}")).first).to_be_visible()
    page.locator(".found .fr", has_text=text).first.click()
    expect(page.locator(".ptitle")).to_have_text(re.compile(f"^{site}"))
    expect(page.locator(".tnm-site .hit").first).to_be_in_viewport()


def test_tnm_all_found_lines_are_shown_as_in_the_data(page: Page):
    """ "pT2" is in many sites: portions, and every line of the data is there in the end."""
    open_book(page, "tnm")
    search(page, "pT2")
    expected = [
        (site["name"], it["c"])
        for system in TNM["systems"]
        for site in system["sites"]
        for part in site["parts"]
        for b in part["blocks"]
        for it in b["items"]
        if "c" in it and it["c"].startswith("pT2")
    ]
    assert len(expected) > 30
    more = page.locator(".moreb")
    expect(more).to_be_visible()
    while more.count():
        more.click()
    got = page.locator(".found .lab").evaluate_all(
        "es => es.map(e => e.textContent).filter(t => t.startsWith('pT2'))"
    )
    assert len(got) == len(expected)


def test_picking_a_site_in_the_list_closes_the_search(page: Page):
    open_book(page, "tnm")
    page.get_by_role("button", name="Systems").click()
    search(page, "stomach")
    page.locator(".slots .tsite").first.click()  # the site that is already open
    expect(page.locator(".found")).to_be_hidden()
    expect(page.locator(".backf")).to_be_hidden()
    expect(page.locator(".ptitle")).to_have_text("Oral Cavity and Mucosal Lip")


def test_query_is_kept_while_switching_tabs_and_ctrl_k_works(page: Page):
    open_book(page, "tnm")
    search(page, "stomach")
    page.locator(".tab", has_text="Morphology").click()
    page.locator(".tab", has_text="TNM 9").click()
    expect(page.locator(".hero input")).to_have_value("stomach")
    expect(page.locator(".found .fu").first).to_have_text("Stomach")
    page.keyboard.press("Control+k")
    expect(page.locator(".hero input")).to_be_focused()
