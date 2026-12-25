"""Page shell (steps 21a-21d): header tabs, home page with five tiles
on one screen, fonts, one colour per reference book, responsive layout."""

import re

import pytest
from playwright.sync_api import Page, expect

from tests.conftest import DESKTOP, PHONE, SITE, TABLET, WIDTHS

BOOKS = ["Morphology", "Topography", "WHO groups", "TNM 9", "Tools"]
REF_ROUTES = ["#morphology", "#topography", "#who", "#tnm", "#tools"]
ROUTES = ["", *REF_ROUTES]
COLOURS = {
    "morphology": "rgb(255, 157, 184)",
    "topography": "rgb(255, 180, 64)",
    "who": "rgb(185, 166, 255)",
    "tnm": "rgb(210, 236, 87)",
    "tools": "rgb(140, 206, 255)",
}


def open_page(page: Page, width: int, route: str = "") -> None:
    page.set_viewport_size({"width": width, "height": 900})
    page.goto("/" + route)
    page.evaluate("document.fonts.ready")


# --- home: tiles ---


def test_home_has_five_tiles_with_a_name_and_a_drawing_only(page: Page):
    open_page(page, DESKTOP)
    expect(page).to_have_title("Path Guide")
    expect(page.get_by_role("heading", level=1)).to_have_text("Path Guide")
    expect(page.locator(".tile h2")).to_have_text(BOOKS)
    expect(page.locator(".tile .art svg")).to_have_count(5)
    # No counts of codes, systems or calculators: the only text besides the drawing is the name.
    texts = page.eval_on_selector_all(
        ".tile",
        "els => els.map(e => { const c = e.cloneNode(true); c.querySelector('svg').remove();"
        " return c.textContent.trim(); })",
    )
    assert texts == BOOKS
    expect(page.locator(".tile svg:not([aria-hidden=true])")).to_have_count(0)


@pytest.mark.parametrize("name, route", list(zip(BOOKS, REF_ROUTES, strict=True)))
def test_tile_opens_its_book_in_its_colour(page: Page, name: str, route: str):
    open_page(page, DESKTOP)
    tile = page.locator(".tile", has=page.locator("h2", has_text=re.compile(f"^{name}$")))
    colour = COLOURS[route[1:]]
    expect(tile).to_have_css("background-color", colour)
    tile.click()
    expect(page).to_have_url(re.compile(f"{route}$"))
    expect(page.locator(".top")).to_have_css("background-color", colour)
    expect(page.locator('.tab[aria-current="page"]')).to_have_text(name)


@pytest.mark.parametrize(
    "size",
    [(1478, 703), (1280, 720), (1440, 900), (1024, 768), (820, 1180), (390, 844), (360, 740)],
)
def test_all_five_tiles_fit_one_screen_without_scrolling(page: Page, size: tuple[int, int]):
    page.set_viewport_size({"width": size[0], "height": size[1]})
    page.goto("/")
    expect(page.locator(".tile")).to_have_count(5)
    for tile in page.locator(".tile").all():
        expect(tile).to_be_in_viewport(ratio=1)
        assert tile.locator(".art").bounding_box()["height"] >= 60, "room for the drawing"
    assert page.evaluate("document.documentElement.scrollHeight - innerHeight") <= 0


def test_home_has_no_search(page: Page):
    open_page(page, DESKTOP)
    expect(page.locator(".tile")).to_have_count(5)
    expect(page.locator("input")).to_have_count(0)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.keyboard.press("Control+k")
    page.wait_for_timeout(100)
    assert errors == []


def test_path_guide_in_the_header_returns_to_the_tiles(page: Page):
    open_page(page, DESKTOP, "#morphology")
    page.locator(".brand").click()
    expect(page.locator(".tile")).to_have_count(5)


# --- header ---


def test_tab_opens_its_reference(page: Page):
    open_page(page, DESKTOP, "#morphology")
    expect(page.locator(".tab")).to_have_text(BOOKS)
    page.locator(".tab", has_text="Topography").click()
    expect(page).to_have_url(re.compile(r"#topography$"))
    expect(page.locator('.tab[aria-current="page"]')).to_have_text("Topography")
    expect(page.locator("h1")).to_have_text("Topography")
    expect(page).to_have_title("ICD-O-4 Topography · Path Guide")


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


@pytest.mark.parametrize("width", [360, PHONE])
def test_phone_tabs_wrap_below_the_title_all_five_visible(page: Page, width: int):
    open_page(page, width, "#morphology")
    title = page.locator(".brand").bounding_box()
    for tab in page.locator(".tab").all():
        box = tab.bounding_box()
        assert box["y"] >= title["y"] + title["height"]
        assert box["x"] >= 0 and box["x"] + box["width"] <= width


@pytest.mark.parametrize("width", [TABLET, DESKTOP])
def test_header_and_title_band_do_not_move_between_pages(page: Page, width: int):
    seen = {}
    for route in [*REF_ROUTES, "#tools/her2", "#tools/gleason", "#tools/counter"]:
        open_page(page, width, route)
        expect(page.locator(".hero h1")).to_be_visible()
        seen[route] = page.evaluate(
            "[...document.querySelectorAll('.top, .hero, .brand, .tab')].map(e => {"
            "const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; })"
        )
    assert all(v == seen["#morphology"] for v in seen.values()), seen


# --- every page ---


def test_both_fonts_load_from_the_site_with_ukrainian_letters(page: Page, base_url: str):
    foreign = []
    page.on("request", lambda r: None if r.url.startswith(base_url) else foreign.append(r.url))
    open_page(page, DESKTOP, "#morphology")
    expect(page.locator(".card").first).to_be_visible()
    expect(page.locator(".card .term").first).to_have_css(
        "font-family", re.compile('^Onest,|^"Onest"')
    )
    expect(page.locator(".card .code").first).to_have_css(
        "font-family", re.compile("JetBrains Mono")
    )
    for family in ("Onest", "JetBrains Mono"):
        for text in ("Aa0O", "іїєґІЇЄҐ"):
            faces = page.evaluate(
                "([f, t]) => document.fonts.load(`500 20px '${f}'`, t)"
                ".then(fs => fs.map(x => x.status))",
                [family, text],
            )
            assert faces and set(faces) == {"loaded"}, (family, text)
    assert foreign == [], "fonts and everything else come from this site"


@pytest.mark.parametrize("font", ["Onest", "JetBrains Mono"])
def test_ukrainian_letters_are_drawn_by_the_font_itself(page: Page, font: str):
    """A letter missing in the font would be drawn by the fallback, with the fallback's shape."""
    open_page(page, DESKTOP)
    missing = page.evaluate(
        """async (font) => {
          await document.fonts.load(`500 40px '${font}'`, 'іїєґІЇЄҐ');
          const draw = (family, ch) => {
            const c = document.createElement('canvas');
            c.width = c.height = 60;
            const x = c.getContext('2d');
            x.font = `500 40px ${family}`;
            x.fillText(ch, 5, 45);
            return c.toDataURL();
          };
          return [...'іїєґІЇЄҐ'].filter(
            (ch) => draw(`'${font}', serif`, ch) === draw('serif', ch)
                 || draw(`'${font}', serif`, ch) !== draw(`'${font}', monospace`, ch));
        }""",
        font,
    )
    assert missing == []


def test_font_licences_are_next_to_the_fonts(page: Page):
    for name in ("Onest-OFL.txt", "JetBrainsMono-OFL.txt"):
        response = page.request.get(f"/fonts/{name}")
        assert response.ok and "SIL Open Font License" in response.text()


@pytest.mark.parametrize("route", [*ROUTES, "#tools/gleason", "#tools/counter"])
def test_no_page_has_the_old_look(page: Page, route: str):
    open_page(page, DESKTOP, route)
    expect(page.locator(".tile, .card, .wsec, .blk, .tcard, .panel").first).to_be_visible()
    expect(page.locator("[class*='pg-'], .title-screen")).to_have_count(0)
    bad = page.evaluate(
        """() => [...document.querySelectorAll('body, body *')]
              .map(el => [el, getComputedStyle(el)])
              .filter(([el, s]) => s.fontFamily.includes('Free Pixel') || s.textShadow !== 'none'
                                || s.boxShadow !== 'none' || s.backgroundImage.includes('gradient'))
              .map(([el]) => el.tagName + '.' + el.className)"""
    )
    assert bad == []


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("route", ROUTES)
def test_no_sideways_scroll(page: Page, width: int, route: str):
    open_page(page, width, route)
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    for tab in page.locator(".tab").all():
        expect(tab).to_be_visible()
        assert tab.bounding_box()["height"] >= 44, "touch target below 44px"


def test_no_file_of_the_old_look_is_left():
    left = [
        str(f.relative_to(SITE))
        for f in SITE.rglob("*")
        if f.is_file()
        and (
            "pixel" in str(f.relative_to(SITE)).lower()
            or f.suffix in {".css", ".js", ".html"}
            and re.search(r"pg-|pixel|title-screen", f.read_text("utf-8"), re.IGNORECASE)
        )
    ]
    assert left == []
