"""Step 6: topography page and search, the same page code as morphology. Browse: system groups ->
three-character sites (headings) -> code cards; "Related list" rows keep their bullet items nested under them.
Search by code (C18, C180, c18.0) and by words. Expected values come from site/data/topography.json.
"""

import json
import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

from tests.conftest import DESKTOP, PHONE, TABLET, open_groups

DATA = json.loads(
    (Path(__file__).resolve().parent.parent / "site/data/topography.json").read_text("utf-8")
)
SKIN_OF = ["cheek", "chin", "face", "forehead", "jaw", "nose", "temple"]


def all_codes(items):
    for it in items:
        if "code" in it:
            yield it
        else:
            yield from all_codes(it["items"])


def all_groups(groups):
    for g in groups:
        yield g
        yield from all_groups([i for i in g["items"] if "name" in i])


CODES = list(all_codes(DATA["groups"]))
BY_CODE = {c["code"]: c for c in CODES}


def open_topography(page: Page, width: int = DESKTOP):
    page.set_viewport_size({"width": width, "height": 900})
    page.goto("/#topography")
    expect(page.locator(".card").first).to_be_visible()
    open_groups(page)
    return page.locator(".classifier input[type=search]")


def group(page: Page, name: str):
    """Button of a system group: in the side list, on phones in the swipe strip."""
    exact = re.compile(f"^{re.escape(name)}$")
    if page.viewport_size["width"] < 600:
        return page.locator(".chips button", has_text=exact)
    return page.locator(".side button").filter(has=page.locator(".gname", has_text=exact))


def group_path(code: str, groups=None, trail=()):
    for g in DATA["groups"] if groups is None else groups:
        if any(it.get("code") == code for it in g["items"]):
            return [*trail, g["name"]]
        found = group_path(code, [i for i in g["items"] if "name" in i], (*trail, g["name"]))
        if found:
            return found
    return None


def card(page: Page, code: str):
    return page.locator(".card").filter(
        has=page.locator(".code", has_text=re.compile(f"^{re.escape(code)}$"))
    )


def search(page: Page, query: str):
    box = page.locator(".classifier input[type=search]")
    box.fill(query)
    expect(page.locator(".meta")).to_contain_text("found")


def result_codes(page: Page):
    while page.locator(".moreb").count():
        page.locator(".moreb").click()
    return page.eval_on_selector_all(".results .code", "els => els.map(e => e.textContent)")


# --- browse ---


@pytest.mark.parametrize("width", [PHONE, TABLET, DESKTOP])
def test_c44_3_opens_to_show_the_skin_of_list(page: Page, width: int):
    open_topography(page, width)
    group(page, group_path("C44.3")[0]).click()
    c = card(page, "C44.3")
    expect(c.locator(".term")).to_have_text("Skin of other and unspecified parts of face")
    expect(c.locator(".terms")).to_be_hidden()
    c.locator(".row").click()
    # Top-level lines: the other terms except the bullets, in file order.
    top = [t["text"] for t in BY_CODE["C44.3"]["terms"][1:] if t["level"] != "Bullet"]
    expect(c.locator(".terms > li > .t")).to_have_text(top)
    skin_of = c.locator(".terms > li").filter(has=page.locator(".t", has_text="Skin of:"))
    expect(skin_of.locator("ul.bullets > li")).to_have_text(SKIN_OF)
    assert page.evaluate("document.documentElement.scrollWidth") <= width


def test_every_code_and_first_term_is_shown_in_file_order(page: Page):
    open_topography(page)
    shown, headings = [], []
    for button in page.locator(".side button").all():
        button.click()
        shown += page.eval_on_selector_all(
            ".card .row",
            "rows => rows.map(r => [r.querySelector('.code').textContent,"
            " r.querySelector('.term').textContent])",
        )
        headings += page.eval_on_selector_all(
            ".browse .gname", "els => els.map(e => e.textContent)"
        )
    assert len(shown) == 337
    assert shown == [[c["code"], c["terms"][0]["text"]] for c in CODES]
    assert headings == [g["name"] for g in all_groups(DATA["groups"])]
    assert len(headings) == 79
    first = DATA["groups"][0]
    expect(group(page, first["name"]).locator(".rng")).to_have_text(first["range"])


def test_sites_are_headings_inside_their_system(page: Page):
    open_topography(page)
    group(page, "DIGESTIVE ORGANS").click()
    expect(page.locator(".browse h2.gh")).to_have_text("C15-C26 DIGESTIVE ORGANS")
    sites = next(g for g in DATA["groups"] if g["name"] == "DIGESTIVE ORGANS")["items"]
    expect(page.locator(".browse h3.gh")).to_have_text([f"{s['range']} {s['name']}" for s in sites])


def test_c00_5_accordion_shows_exactly_the_files_terms(page: Page):
    open_topography(page)
    group(page, group_path("C00.5")[0]).click()
    c = card(page, "C00.5")
    c.locator(".row").click()
    expect(c.locator(".terms > li")).to_have_text(
        [t["text"] for t in BY_CODE["C00.5"]["terms"][1:]]
    )


# --- search by code ---


@pytest.mark.parametrize("query", ["C18.0", "C180", "c18.0", "c180", "C 18.0"])
def test_full_code_forms_find_c18_0(page: Page, query: str):
    open_topography(page)
    search(page, query)
    assert result_codes(page) == ["C18.0"]


@pytest.mark.parametrize("query", ["C18", "c18", "C18."])
def test_site_code_finds_all_its_codes(page: Page, query: str):
    open_topography(page)
    search(page, query)
    expected = [c["code"] for c in CODES if c["code"].startswith("C18")]
    assert "C18.0" in expected
    assert result_codes(page) == expected


def test_code_match_keeps_the_card_closed(page: Page):
    open_topography(page)
    search(page, "C44.3")
    expect(card(page, "C44.3").locator(".terms")).to_be_hidden()


# --- search by words ---


def test_caecum_finds_c18_0(page: Page):
    open_topography(page)
    search(page, "caecum")
    codes = result_codes(page)
    assert "C18.0" in codes
    expect(card(page, "C18.0").locator(".term")).to_have_text("Caecum")


def test_bullet_item_is_found_and_highlighted_inside_its_list(page: Page):
    open_topography(page)
    search(page, "jaw")
    c = card(page, "C44.3")
    expect(c.locator(".terms")).to_be_visible()
    expect(c.locator("ul.bullets > li.hit")).to_have_text(["jaw"])


def test_bullet_matches_together_with_its_list_heading(page: Page):
    """ "skin forehead": "Skin of:" + bullet "forehead" count as one term for matching."""
    open_topography(page)
    search(page, "skin forehead")
    assert "C44.3" in result_codes(page)
    expect(card(page, "C44.3").locator("ul.bullets > li.hit")).to_have_text(["forehead"])


def test_morphology_still_uses_its_own_data(page: Page):
    open_topography(page)
    search(page, "C18.0")
    page.goto("/#morphology")
    expect(page.locator(".card").first).to_be_visible()
    search(page, "8140/3")
    assert "81403/0" in result_codes(page) or "81400/3" in result_codes(page)
