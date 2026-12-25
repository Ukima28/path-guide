"""Step 4: morphology search by code (format-tolerant prefix) and by words, Ctrl+K, Esc,
highlight, "show more". Expected results are computed here from the JSON by the SPEC rules."""

import json
import re
import unicodedata
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

from tests.conftest import DESKTOP, PHONE, WIDTHS, open_groups

DATA = json.loads(
    (Path(__file__).resolve().parent.parent / "site/data/morphology.json").read_text("utf-8")
)


def all_codes(items):
    for it in items:
        if "code" in it:
            yield it
        else:
            yield from all_codes(it["items"])


CODES = list(all_codes(DATA["groups"]))


def fold(text):
    """Lower case, accents removed, no-break spaces as spaces (the SPEC search rule)."""
    plain = unicodedata.normalize("NFD", text)
    plain = "".join(ch for ch in plain if not unicodedata.category(ch).startswith("M"))
    return plain.lower().replace("\u00a0", " ")


def by_words(*words):
    """Codes where one term contains every word (case- and accent-insensitive), in file order."""
    words = [fold(w) for w in words]
    return [
        c["code"]
        for c in CODES
        if any(all(w in fold(t["text"]) for w in words) for t in c["terms"])
    ]


def open_search(page: Page, width: int = DESKTOP):
    page.set_viewport_size({"width": width, "height": 900})
    if not page.url.endswith("#morphology"):
        page.goto("/#morphology")
        expect(page.locator(".card").first).to_be_visible()
    return page.locator(".classifier input[type=search]")


def search(page: Page, query: str, width: int = DESKTOP):
    box = open_search(page, width)
    box.fill(query)
    expect(page.locator(".meta")).to_contain_text("found")
    return box


def result_codes(page: Page):
    """Codes of all results, after pressing "show more" until everything is shown."""
    while page.locator(".moreb").count():
        page.locator(".moreb").click()
    return page.eval_on_selector_all(".results .code", "els => els.map(e => e.textContent)")


def card(page: Page, code: str):
    return page.locator(".card").filter(
        has=page.locator(".code", has_text=re.compile(f"^{re.escape(code)}$"))
    )


# --- by code ---

ALL_8140 = [c["code"] for c in CODES if c["code"].startswith("8140")]
ALL_8140_3 = [c["code"] for c in CODES if c["code"][:4] == "8140" and c["code"].endswith("/3")]


@pytest.mark.parametrize(
    "query, expected",
    [
        ("8140", ALL_8140),
        # 81400: the code 81400/x, and also the 4-digit form of 8140x/0
        ("81400", [c for c in ALL_8140 if c.startswith("81400") or c.endswith("/0")]),
        ("8140/3", ALL_8140_3),
        # 81403: the 4-digit form of 8140x/3, and also the 5-digit code 81403/0
        ("81403", [c for c in ALL_8140 if c in ALL_8140_3 or c.startswith("81403")]),
        ("8140a", ["8140A/3"]),
        ("8140A", ["8140A/3"]),
        ("8140a/3", ["8140A/3"]),
        (" 8140 / 3 ", ALL_8140_3),
    ],
)
def test_code_search_is_format_tolerant(page: Page, query: str, expected: list[str]):
    search(page, query)
    assert result_codes(page) == expected
    expect(page.locator(".meta")).to_have_text(f"{len(expected)} found")


def test_code_queries_find_all_8140_slash_3_codes(page: Page):
    for q in ["8140", "81403", "8140/3"]:
        search(page, q)
        assert set(ALL_8140_3) <= set(result_codes(page)), q
    assert len(ALL_8140_3) == 13


def test_code_match_keeps_the_card_closed(page: Page):
    search(page, "8140/3")
    c = card(page, "81400/3")
    expect(c.locator(".code")).to_have_text("81400/3")
    expect(c.locator(".terms")).to_be_hidden()


def test_85032_0_found_by_code_shows_its_first_term(page: Page):
    search(page, "85032")  # also the 4-digit form of 8503x/2
    assert "85032/0" in result_codes(page)
    search(page, "85032/0")
    expect(page.locator(".results .card")).to_have_count(1)
    expect(card(page, "85032/0").locator(".term")).to_have_text("Ductal papilloma, NOS")


# --- by words ---


def test_mucinous_adenocarcinoma_finds_the_codes_with_both_words(page: Page):
    search(page, "mucinous adenocarcinoma")
    expected = by_words("mucinous", "adenocarcinoma")
    assert result_codes(page) == expected
    assert "84800/3" in expected


def test_words_in_any_order_and_case(page: Page):
    search(page, "ADENOCARCINOMA Mucinous")
    assert result_codes(page) == by_words("mucinous", "adenocarcinoma")


def test_malignancy_opens_80000_3_and_highlights_the_term(page: Page):
    search(page, "malignancy")
    c = card(page, "80000/3")
    expect(c.locator(".row")).to_have_attribute("aria-expanded", "true")
    hit = c.locator(".terms li.hit")
    expect(hit).to_have_text("Malignancy")
    assert result_codes(page) == by_words("malignancy")


def test_every_matching_other_term_is_highlighted(page: Page):
    search(page, "malignancy")
    entry = next(c for c in CODES if c["code"] == "83130/1")
    expected = [t["text"] for t in entry["terms"][1:] if "malignancy" in t["text"].lower()]
    assert len(expected) > 1
    expect(card(page, "83130/1").locator(".terms li.hit")).to_have_text(expected)


def test_match_in_first_term_keeps_the_card_closed(page: Page):
    search(page, "neoplasm, malignant")
    c = card(page, "80000/3")
    expect(c.locator(".row")).to_have_attribute("aria-expanded", "false")
    expect(c.locator(".terms")).to_be_hidden()


def test_search_words_are_not_coloured(page: Page):
    search(page, "malignancy")
    expect(page.locator(".results .card").first).to_be_visible()
    expect(page.locator(".results mark")).to_have_count(0)
    search(page, "8140/3")
    expect(page.locator(".results .card").first).to_be_visible()
    expect(page.locator(".results mark")).to_have_count(0)


def test_85032_0_found_by_its_related_term(page: Page):
    search(page, "papilloma inverted ductal")
    c = card(page, "85032/0")
    expect(c.locator(".term")).to_have_text("Ductal papilloma, NOS")
    expect(c.locator(".terms li.hit")).to_have_text("Ductal papilloma, inverted")


@pytest.mark.parametrize(
    "query, words",
    [
        ("5q deletion", ["5q", "deletion"]),
        ("1p/19q", ["1p/19q"]),
        ("11q23", ["11q23"]),
        ("5q", ["5q"]),
    ],
)
def test_terms_starting_with_a_digit_are_found(page: Page, query: str, words: list[str]):
    """Review finding: digit-led words (5q, 11q23, 1p/19q) must not be taken for codes."""
    search(page, query)
    expected = by_words(*words)
    assert expected, f"{query} should be in some term"
    assert result_codes(page) == expected


@pytest.mark.parametrize(
    "plain, accented",
    [
        ("sezary", "Sézary"),
        ("waldenstrom", "Waldenström"),
        ("hurthle", "Hürthle"),
        ("mullerian", "Müllerian"),
    ],
)
def test_accents_do_not_matter_in_search(page: Page, plain: str, accented: str):
    search(page, plain)
    found = result_codes(page)
    assert found and found == by_words(plain)
    shown = page.eval_on_selector_all(".results .card", "els => els.map(e => e.textContent)")
    assert any(accented in text for text in shown), "terms are shown with their accents"
    search(page, accented.lower())
    assert result_codes(page) == found


def test_only_the_status_line_is_announced(page: Page):
    """Review finding: the list itself is not a live region (screen readers)."""
    search(page, "malignancy")
    expect(page.locator(".browse")).not_to_have_attribute("aria-live", re.compile(".*"))
    expect(page.locator(".classifier [aria-live], .classifier [role=status]")).to_have_count(1)
    expect(page.get_by_role("status")).to_have_text("13 found")


def test_typographic_dashes_and_apostrophes_count_as_plain(page: Page):
    search(page, "b-cell")
    plain = result_codes(page)
    assert plain, "b-cell should find codes"
    search(page, "b–cell")  # en dash
    assert result_codes(page) == plain
    search(page, "hodgkin's")
    plain = result_codes(page)
    search(page, "hodgkin’s")  # typographic apostrophe
    assert result_codes(page) == plain


def test_user_can_close_and_reopen_an_auto_opened_card(page: Page):
    search(page, "malignancy")
    row = card(page, "80000/3").locator(".row")
    row.click()
    expect(row).to_have_attribute("aria-expanded", "false")
    expect(card(page, "80000/3").locator(".terms")).to_be_hidden()
    row.click()
    expect(row).to_have_attribute("aria-expanded", "true")


def test_nothing_found(page: Page):
    search(page, "zzzz qqq")
    expect(page.locator(".meta")).to_have_text("0 found")
    expect(page.locator(".browse")).to_contain_text("Nothing found for “zzzz qqq”.")


# --- show more, keys, layout ---


def test_long_lists_come_in_portions_of_30(page: Page):
    search(page, "carcinoma")
    expected = by_words("carcinoma")
    expect(page.locator(".meta")).to_have_text(f"{len(expected)} found")
    expect(page.locator(".results .card")).to_have_count(30)
    expect(page.locator(".moreb")).to_have_text("Show more")
    assert page.locator(".moreb").bounding_box()["height"] >= 44, "touch target below 44px"
    page.locator(".moreb").click()
    expect(page.locator(".results .card")).to_have_count(60)
    assert result_codes(page) == expected
    expect(page.locator(".moreb")).to_have_count(0)


def test_ctrl_k_focuses_and_esc_clears_back_to_groups(page: Page):
    box = open_search(page)
    page.locator("body").click()
    page.keyboard.press("Control+k")
    expect(box).to_be_focused()
    page.keyboard.type("cancer")
    expect(page.locator(".results .card").first).to_be_visible()
    page.keyboard.press("Escape")
    expect(box).to_have_value("")
    expect(box).to_be_focused()
    expect(page.locator(".browse.results")).to_have_count(0)
    expect(page.locator(".browse h2.gh").first).to_have_text("Neoplasms, NOS")


def test_ctrl_k_selects_existing_text(page: Page):
    box = search(page, "cancer")
    page.locator("body").click()
    page.keyboard.press("Control+k")
    page.keyboard.type("8140")
    expect(box).to_have_value("8140")


def test_clear_button(page: Page):
    box = search(page, "cancer")
    page.locator(".clr").click()
    expect(box).to_have_value("")
    expect(page.locator(".browse.results")).to_have_count(0)
    expect(page.locator(".browse h2.gh").first).to_have_text("Neoplasms, NOS")


def test_query_is_kept_when_switching_tabs(page: Page):
    search(page, "cancer")
    page.locator(".tab", has_text="WHO groups").click()
    page.locator(".tab", has_text="Morphology").click()
    expect(page.locator(".classifier input")).to_have_value("cancer")
    expect(page.locator(".results .card").first).to_be_visible()


@pytest.mark.parametrize("width", WIDTHS)
def test_search_bar_stays_visible_and_input_is_large_enough(page: Page, width: int):
    box = search(page, "carcinoma", width)
    font = box.evaluate("e => parseFloat(getComputedStyle(e).fontSize)")
    assert font >= 16, "input text below 16px zooms on iPhone"
    page.mouse.wheel(0, 3000)
    page.wait_for_timeout(200)
    assert page.evaluate("window.scrollY") > 1000
    expect(box).to_be_in_viewport()
    assert page.evaluate("document.documentElement.scrollWidth") <= width


def test_box_has_a_label_and_the_clear_button_shows_only_with_text(page: Page):
    box = open_search(page, PHONE)
    expect(page.get_by_label("Search Morphology by code or term")).to_be_visible()
    expect(page.locator(".clr")).to_be_hidden()
    box.fill("cancer")
    expect(page.locator(".clr")).to_be_visible()
    assert page.locator(".clr").bounding_box()["height"] >= 44


# --- groups while searching ---


def test_results_stand_under_their_groups_and_the_groups_are_tinted(page: Page):
    search(page, "mucinous adenocarcinoma")
    result_codes(page)
    found = by_words("mucinous", "adenocarcinoma")
    names = [
        g["name"] for g in DATA["groups"] if any(c["code"] in found for c in all_codes(g["items"]))
    ]
    assert len(names) > 1
    expect(page.locator(".results h2.gh .gname")).to_have_text(names)
    expect(page.locator('.side button[aria-pressed="true"] .gname')).to_have_text(names)


@pytest.mark.parametrize("width", [PHONE, DESKTOP])
def test_picking_a_group_clears_the_search(page: Page, width: int):
    box = search(page, "malignancy", width)
    groups = ".chips button" if width == PHONE else ".side button"
    open_groups(page)
    page.locator(groups, has_text=re.compile(r"(^|\d)Gliomas$")).click()
    expect(box).to_have_value("")
    expect(page.locator(".browse h2.gh")).to_have_text("938-948 Gliomas")
    pressed = page.locator(f'{groups}[aria-pressed="true"]')
    expect(pressed).to_have_count(1)
    expect(pressed).to_contain_text("Gliomas")
