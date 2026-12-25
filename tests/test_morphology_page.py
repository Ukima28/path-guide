"""Morphology page (steps 3 and 21a). Side list of groups -> code cards (code + first term) under
their headings, accordion with the other terms in file order. Text on the page is compared with
site/data/morphology.json."""

import json
import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

from tests.conftest import DESKTOP, PHONE, TABLET, WIDTHS, open_groups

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
    expect(page.locator(".card").first).to_be_visible()
    open_groups(page)


def group(page: Page, name: str):
    """Button of a level 2 group: in the side list, on phones in the swipe strip."""
    exact = re.compile(f"^{re.escape(name)}$")
    if page.viewport_size["width"] < 600:
        return page.locator(".chips button", has_text=exact)
    return page.locator(".side button").filter(has=page.locator(".gname", has_text=exact))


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
    """Pick the group that holds a code and return its card."""
    group(page, group_path(code)[0]).click()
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


@pytest.mark.parametrize("book", ["morphology", "topography"])
@pytest.mark.parametrize("width", [TABLET, DESKTOP])
def test_groups_are_folded_to_the_left_edge_until_opened(page: Page, width: int, book: str):
    page.set_viewport_size({"width": width, "height": 900})
    page.goto(f"/#{book}")
    expect(page.locator(".card").first).to_be_visible()
    toggle = page.get_by_role("button", name="Groups")
    expect(toggle).to_have_attribute("aria-expanded", "false")
    expect(page.locator(".side")).to_be_hidden()
    folded, wide = toggle.bounding_box(), page.locator(".col").bounding_box()["width"]
    assert folded["width"] == 44 and folded["x"] == page.locator(".brand").bounding_box()["x"]
    toggle.click()
    expect(page.locator(".side button").first).to_be_visible()
    assert page.locator(".col").bounding_box()["width"] < wide
    # as the user left it, on the other tab too
    page.locator(".tab", has_text="Topography" if book == "morphology" else "Morphology").click()
    expect(page.locator(".side button").first).to_be_visible()
    page.get_by_role("button", name="Groups").click()
    expect(page.locator(".side")).to_be_hidden()


def test_side_list_has_the_files_level_2_headings_with_range_and_name(page: Page):
    open_morphology(page, DESKTOP)
    level2 = DATA["groups"]
    expect(page.locator(".side .gname")).to_have_text([g["name"] for g in level2])
    expect(page.locator(".side button")).to_have_count(49)
    expect(page.locator(".side .rng")).to_have_text([g["range"] for g in level2 if g["range"]])
    expect(group(page, "Neoplasms, NOS").locator(".rng")).to_have_count(0)


def test_every_code_and_first_term_is_shown_in_file_order(page: Page):
    """Pick every group in turn: all 2390 codes with their first term, as in the JSON."""
    open_morphology(page, DESKTOP)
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
    expected = [[c["code"], c["terms"][0]["text"]] for c in all_codes(DATA["groups"])]
    assert len(shown) == 2390
    assert shown == expected
    assert headings == [g["name"] for g in all_groups(DATA["groups"])]


def test_all_groups_are_listed_in_portions_until_one_is_picked(page: Page):
    """Nothing picked: codes of all groups from the start of the file, 30 at a time."""
    open_morphology(page, DESKTOP)
    codes = [c["code"] for c in all_codes(DATA["groups"])]
    expect(page.locator(".browse .code")).to_have_text(codes[:30])
    page.locator(".moreb").click()
    expect(page.locator(".browse .code")).to_have_text(codes[:60])
    g = group(page, "Neoplasms, NOS")
    g.click()
    expect(g).to_have_attribute("aria-pressed", "true")
    expect(page.locator(".browse .card")).to_have_count(15)
    expect(page.locator(".moreb")).to_have_count(0)
    g.click()  # a second click shows all groups again
    expect(g).to_have_attribute("aria-pressed", "false")
    expect(page.locator(".browse .code")).to_have_text(codes[:30])


def test_level_3_headings_are_inside_their_level_2_group(page: Page):
    open_morphology(page, DESKTOP)
    group(page, "Leukaemias").click()
    expect(page.locator(".browse h2.gh")).to_have_text("980-994 Leukaemias")
    expect(page.locator(".browse h3.gh .gname")).to_have_text(
        ["Leukaemias, NOS", "Lymphoid leukaemias", "Myeloid leukaemias", "Other leukaemias"]
    )
    group(page, "Hodgkin and non-Hodgkin lymphomas").click()
    # A heading without codes of its own is shown as in the file.
    after = page.locator("h3.gh", has_text="967-972 Non-Hodgkin lymphomas").locator(
        "xpath=following-sibling::*[1]"
    )
    expect(after).to_have_text("967-969 Mature B-cell lymphomas")


def test_code_without_other_terms_has_no_expand_control(page: Page):
    open_morphology(page, DESKTOP)
    group(page, "Neoplasms, NOS").click()
    c = card(page, "80001/3")
    expect(c.locator("button")).to_have_count(0)
    expect(c.locator(".chev")).to_have_count(0)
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
    expect(g).to_have_attribute("aria-pressed", "true")
    row = card(page, "80000/3").locator(".row")
    row.focus()
    page.keyboard.press("Space")
    expect(row).to_have_attribute("aria-expanded", "true")


def test_open_state_survives_switching_tabs(page: Page):
    open_morphology(page, DESKTOP)
    group(page, "Neoplasms, NOS").click()
    card(page, "80000/3").locator(".row").click()
    page.locator(".tab", has_text="WHO groups").click()
    page.locator(".tab", has_text="Morphology").click()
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
    buttons = ".chips button" if width < 600 else ".side button"
    for b in page.locator(buttons).all()[:5]:
        assert b.bounding_box()["height"] >= 44


def test_data_load_failure_shows_a_message(page: Page):
    page.route("**/data/morphology.json", lambda route: route.fulfill(status=404, body="no"))
    page.goto("/#morphology")
    expect(page.locator(".browse")).to_contain_text("Could not load the data")
