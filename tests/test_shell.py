"""Page shell: home start screen, header tabs on reference pages, font, no text shadows,
responsive layout."""

import re

import pytest
from playwright.sync_api import Page, expect

from tests.conftest import DESKTOP, PHONE, TABLET, WIDTHS

BOOKS = ["MORPHOLOGY", "TOPOGRAPHY", "WHO GROUPS", "TNM 9", "TOOLS"]
REF_ROUTES = ["#morphology", "#topography", "#who", "#tnm", "#tools"]
ROUTES = ["", *REF_ROUTES]
ANIMATED = ".t-tw0, .t-tw1, .t-tw2, .t-drift, .t-rise, .t-spark, .title-item.sel .pg-cursor"


def open_page(page: Page, width: int, route: str = "") -> None:
    page.set_viewport_size({"width": width, "height": 900})
    page.goto("/" + route)
    page.evaluate("document.fonts.ready")


# --- home: start screen ---


def test_home_is_a_start_screen_with_a_menu_of_books_and_no_header(page: Page):
    open_page(page, DESKTOP)
    expect(page).to_have_title("Path Guide")
    expect(page.locator("header")).to_be_hidden()
    expect(page.locator(".title-logo")).to_be_visible()
    expect(page.locator(".title-logo")).to_have_attribute("aria-label", "Path Guide")
    expect(page.get_by_role("heading", name="PATH GUIDE")).to_have_count(1)  # header one is hidden
    expect(page.locator(".title-item")).to_have_text(BOOKS)
    expect(page.locator(".title-item.sel")).to_have_text("MORPHOLOGY")
    expect(page.locator("#view .pg-slot, #view .tiles")).to_have_count(0)


def test_arrow_keys_move_the_cursor_and_enter_opens_the_book(page: Page):
    open_page(page, DESKTOP)
    page.keyboard.press("ArrowDown")
    expect(page.locator(".title-item.sel")).to_have_text("TOPOGRAPHY")
    page.keyboard.press("ArrowUp")
    page.keyboard.press("ArrowUp")
    expect(page.locator(".title-item.sel")).to_have_text("TOOLS")  # wraps around
    page.keyboard.press("ArrowDown")
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")
    expect(page).to_have_url(re.compile(r"#topography$"))
    expect(page.locator("header")).to_be_visible()
    expect(page.locator('.tab[aria-current="page"]')).to_have_text("TOPOGRAPHY")


def test_enter_without_moving_opens_the_first_book(page: Page):
    open_page(page, DESKTOP)
    page.keyboard.press("Enter")
    expect(page).to_have_url(re.compile(r"#morphology$"))


def test_hover_moves_the_cursor_and_click_opens(page: Page):
    open_page(page, DESKTOP)
    page.locator(".title-item", has_text="WHO GROUPS").hover()
    expect(page.locator(".title-item.sel")).to_have_text("WHO GROUPS")
    page.locator(".title-item", has_text="WHO GROUPS").click()
    expect(page).to_have_url(re.compile(r"#who$"))


def test_start_screen_is_animated(page: Page):
    open_page(page, DESKTOP)
    names = page.evaluate(
        f"[...document.querySelectorAll('{ANIMATED}')].map(e => getComputedStyle(e).animationName)"
    )
    assert names and "none" not in names
    clouds = page.locator(".t-drift")
    first = clouds.evaluate("el => getComputedStyle(el).transform")
    page.wait_for_timeout(600)
    assert clouds.evaluate("el => getComputedStyle(el).transform") != first, "clouds do not move"


def test_start_screen_stands_still_with_reduced_motion(page: Page):
    page.emulate_media(reduced_motion="reduce")
    open_page(page, PHONE)
    names = page.evaluate(
        f"[...document.querySelectorAll('{ANIMATED}')].map(e => getComputedStyle(e).animationName)"
    )
    assert names and set(names) == {"none"}


@pytest.mark.parametrize("width", WIDTHS)
def test_start_screen_fits_and_menu_is_tappable(page: Page, width: int):
    open_page(page, width)
    for el in [page.locator(".title-logo"), page.locator(".title-menu ul")]:
        box = el.bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= width
    for item in page.locator(".title-item").all():
        expect(item).to_be_in_viewport()
        assert item.bounding_box()["height"] >= 44, "touch target below 44px"


def test_start_screen_is_only_on_home(page: Page):
    open_page(page, DESKTOP, "#who")
    expect(page.locator(".title-screen")).to_have_count(0)


# --- reference pages: header with tabs ---


def test_tab_opens_its_reference_and_brand_returns_home(page: Page):
    open_page(page, DESKTOP, "#morphology")
    expect(page.locator(".tab")).to_have_text(BOOKS)
    page.locator(".tab", has_text="TOPOGRAPHY").click()
    expect(page).to_have_url(re.compile(r"#topography$"))
    expect(page.locator('.tab[aria-current="page"]')).to_have_text("TOPOGRAPHY")
    expect(page.locator("#view h2")).to_have_text("ICD-O-4 Topography")
    page.locator(".brand").click()
    expect(page.locator(".title-screen")).to_be_visible()
    expect(page.locator("header")).to_be_hidden()


def test_desktop_header_has_title_left_and_tabs_right(page: Page):
    open_page(page, DESKTOP, "#morphology")
    title = page.locator(".brand").bounding_box()
    tabs = page.locator(".tabs").bounding_box()
    assert tabs["x"] > title["x"] + title["width"], "tabs should be right of the title"
    assert abs(tabs["y"] - title["y"]) < title["height"], "tabs should be on the title row"


def test_tablet_header_keeps_all_tabs_visible(page: Page):
    open_page(page, TABLET, "#morphology")
    header = page.locator("header").bounding_box()
    for tab in page.locator(".tab").all():
        box = tab.bounding_box()
        assert box["x"] + box["width"] <= header["x"] + header["width"]


def test_phone_tabs_are_segments_below_the_title(page: Page):
    open_page(page, PHONE, "#morphology")
    title = page.locator(".brand").bounding_box()
    boxes = [t.bounding_box() for t in page.locator(".tab").all()]
    assert all(b["y"] >= title["y"] + title["height"] for b in boxes)
    # Two columns; the fifth tab (TOOLS) runs across the last row.
    widths = {round(b["width"]) for b in boxes[:4]}
    assert max(widths) - min(widths) <= 1, f"segments differ in width: {widths}"
    row = page.locator(".tabs").bounding_box()
    assert abs(boxes[4]["width"] - row["width"]) <= 1
    assert boxes[4]["y"] > boxes[2]["y"]


# --- every page ---


def test_font_is_free_pixel_and_loaded(page: Page):
    open_page(page, DESKTOP)
    family = page.evaluate("getComputedStyle(document.querySelector('.title-item')).fontFamily")
    assert family.startswith('"Free Pixel"')
    loaded = page.evaluate(
        "[...document.fonts].some(f => f.family.replace(/\"/g, '') === 'Free Pixel'"
        " && f.status === 'loaded')"
    )
    assert loaded, "Free Pixel font file did not load"


@pytest.mark.parametrize("route", ROUTES)
def test_no_text_shadow_and_no_bold(page: Page, route: str):
    open_page(page, DESKTOP, route)
    bad = page.evaluate(
        """() => [...document.querySelectorAll('body, body *')]
              .map(el => [el, getComputedStyle(el)])
              .filter(([el, s]) => s.textShadow !== 'none' || Number(s.fontWeight) > 400)
              .map(([el, s]) => el.tagName + '.' + el.className + ' ' + s.textShadow
                                + ' ' + s.fontWeight)"""
    )
    assert bad == []


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("route", ROUTES)
def test_no_sideways_scroll(page: Page, width: int, route: str):
    open_page(page, width, route)
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    if route:
        for tab in page.locator(".tab").all():
            expect(tab).to_be_visible()
            assert tab.bounding_box()["height"] >= 44, "touch target below 44px"
