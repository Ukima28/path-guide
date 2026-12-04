"""Step 3: morphology page. Group headings -> code cards (code + first term), accordion with the
other terms in file order. Text on the page is compared with site/data/morphology.json."""

import json
import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

from tests.conftest import DESKTOP, PHONE, TABLET, WIDTHS

DATA = json.loads(
    (Path(__file__).resolve().parent.parent / "site/data/morphology.json").read_text("utf-8")
)
BLASTOMA_ETC = [
    "Blastoma, NOS",
    "Tumour, malignant, NOS",
    "Cancer",
    "Malignancy",
    "Unclassified tumour, malignant, NOS",
]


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


def open_morphology(page: Page, width: int) -> None:
    page.set_viewport_size({"width": width, "height": 900})
    page.goto("/#morphology")
    expect(page.locator(".gh").first).to_be_visible()


def group(page: Page, name: str):
    return page.locator(".gh").filter(
        has=page.locator(".gname", has_text=re.compile(f"^{re.escape(name)}$"))
    )


def group_path(code: str, groups=None, trail=()):
    """Names of the groups (level 2, then level 3) that hold a code."""
    for g in DATA["groups"] if groups is None else groups:
        if any(it.get("code") == code for it in g["items"]):
            return [*trail, g["name"]]
        found = group_path(code, [i for i in g["items"] if "name" in i], (*trail, g["name"]))
        if found:
            return found
    return None


def show_code(page: Page, code: str):
    """Open the groups that hold a code and return its card."""
    for name in group_path(code):
        group(page, name).click()
    return card(page, code)


def card(page: Page, code: str):
    return page.locator(".card").filter(
        has=page.locator(".code", has_text=re.compile(f"^{re.escape(code)}$"))
    )


@pytest.mark.parametrize("width", [PHONE, TABLET, DESKTOP])
def test_neoplasms_nos_80000_3_opens_to_its_five_other_terms(page: Page, width: int):
    open_morphology(page, width)
    group(page, "Neoplasms, NOS").click()
    c = card(page, "80000/3")
    expect(c.locator(".term")).to_have_text("Neoplasm, malignant, NOS")
    expect(c.locator(".terms")).to_be_hidden()
    c.locator(".row").click()
    expect(c.locator(".row")).to_have_attribute("aria-expanded", "true")
    expect(c.locator(".terms li")).to_have_text(BLASTOMA_ETC)
    code_box = c.locator(".code").bounding_box()
    term_box = c.locator(".term").bounding_box()
    if width == PHONE:
        assert code_box["y"] + code_box["height"] <= term_box["y"] + 1, "code must be above term"
    else:
        assert code_box["x"] + code_box["width"] <= term_box["x"], "code must be left of term"
        assert abs(code_box["y"] - term_box["y"]) < 4, "code and term on one line"
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    c.locator(".row").click()
    expect(c.locator(".terms")).to_be_hidden()


def test_top_level_headings_are_the_files_level_2_headings_with_range_and_name(page: Page):
    open_morphology(page, DESKTOP)
    level2 = [g for g in DATA["groups"]]
    expect(page.locator(".browse > .group > .gh .gname")).to_have_text([g["name"] for g in level2])
    expect(page.locator(".browse > .group > .gh")).to_have_count(49)
    first_with_range = next(g for g in level2 if g["range"])
    expect(group(page, first_with_range["name"]).locator(".rng")).to_have_text(
        first_with_range["range"]
    )
    expect(group(page, "Neoplasms, NOS").locator(".rng")).to_have_count(0)


def test_every_code_and_first_term_is_shown_in_file_order(page: Page):
    """Open every group: the page lists all 2390 codes with their first term, as in the JSON."""
    open_morphology(page, DESKTOP)
    while (closed := page.locator('button.gh[aria-expanded="false"]')).count():
        closed.first.click()
    expect(page.locator(".gh.empty")).to_have_count(1)  # Non-Hodgkin lymphomas, as in the file
    shown = page.eval_on_selector_all(
        ".card .row",
        "rows => rows.map(r => [r.querySelector('.code').textContent,"
        " r.querySelector('.term').textContent])",
    )
    expected = [[c["code"], c["terms"][0]["text"]] for c in all_codes(DATA["groups"])]
    assert len(shown) == 2390
    assert shown == expected
    headings = page.eval_on_selector_all(".gh .gname", "els => els.map(e => e.textContent)")
    assert headings == [g["name"] for g in all_groups(DATA["groups"])]
    assert page.evaluate("document.documentElement.scrollWidth") <= DESKTOP


def test_level_3_groups_are_inside_their_level_2_group(page: Page):
    open_morphology(page, DESKTOP)
    group(page, "Leukaemias").click()
    sub = page.locator(".gh.l3 .gname")
    expect(sub).to_have_text(
        ["Leukaemias, NOS", "Lymphoid leukaemias", "Myeloid leukaemias", "Other leukaemias"]
    )
    group(page, "Hodgkin and non-Hodgkin lymphomas").click()
    empty = page.locator(".gh.empty")
    expect(empty.locator(".gname")).to_have_text("Non-Hodgkin lymphomas")
    expect(empty.locator(".rng")).to_have_text("967-972")
    expect(empty.locator(".count")).to_have_count(0)


def test_code_without_other_terms_has_no_expand_control(page: Page):
    open_morphology(page, DESKTOP)
    group(page, "Neoplasms, NOS").click()
    c = card(page, "80001/3")
    expect(c.locator("button")).to_have_count(0)
    expect(c.locator(".more")).to_have_count(0)
    expect(c.locator(".term")).to_have_text("Hepatocellular neoplasm, NOS")


def test_85032_0_without_a_preferred_term_shows_its_first_term(page: Page):
    open_morphology(page, DESKTOP)
    c = show_code(page, "85032/0")
    expect(c.locator(".term")).to_have_text("Ductal papilloma, NOS")
    c.locator(".row").click()
    expect(c.locator(".terms li")).to_have_text(["Ductal papilloma, inverted"])


def test_80230_3_accordion_matches_the_file(page: Page):
    entry = next(c for c in all_codes(DATA["groups"]) if c["code"] == "80230/3")
    open_morphology(page, DESKTOP)
    c = show_code(page, "80230/3")
    expect(c.locator(".term")).to_have_text(entry["terms"][0]["text"])
    c.locator(".row").click()
    expect(c.locator(".terms li")).to_have_text([t["text"] for t in entry["terms"][1:]])


def test_keyboard_opens_group_and_card(page: Page):
    open_morphology(page, DESKTOP)
    g = group(page, "Neoplasms, NOS")
    g.focus()
    page.keyboard.press("Enter")
    expect(g).to_have_attribute("aria-expanded", "true")
    row = card(page, "80000/3").locator(".row")
    row.focus()
    page.keyboard.press("Space")
    expect(row).to_have_attribute("aria-expanded", "true")


def test_open_state_survives_switching_tabs(page: Page):
    open_morphology(page, DESKTOP)
    group(page, "Neoplasms, NOS").click()
    card(page, "80000/3").locator(".row").click()
    page.locator(".tab", has_text="WHO GROUPS").click()
    page.locator(".tab", has_text="MORPHOLOGY").click()
    expect(card(page, "80000/3").locator(".terms li")).to_have_text(BLASTOMA_ETC)


@pytest.mark.parametrize("width", WIDTHS)
def test_no_sideways_scroll_with_long_terms_open(page: Page, width: int):
    open_morphology(page, width)
    longest = max(all_codes(DATA["groups"]), key=lambda c: max(len(t["text"]) for t in c["terms"]))
    row = show_code(page, longest["code"]).locator(".row")
    expect(row).to_be_visible()
    if row.get_attribute("aria-expanded") is not None:
        row.click()
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    for gh in page.locator(".gh").all()[:5]:
        assert gh.bounding_box()["height"] >= 44


def test_data_load_failure_shows_a_message(page: Page):
    page.route("**/data/morphology.json", lambda route: route.fulfill(status=404, body="no"))
    page.goto("/#morphology")
    expect(page.locator(".browse")).to_contain_text("Could not load the data")
