"""Page shell (steps 21a-21c): header tabs, home page with five tiles and the search over both ICD-O-4
classifiers, fonts, one colour per reference book, responsive layout."""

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


def search_home(page: Page, query: str):
    box = page.locator(".home input[type=search]")
    box.fill(query)
    expect(page.locator(".home .meta")).to_contain_text("found")
    return box


def codes(page: Page, scope: str) -> list[str]:
    """Codes of all results in a block, after pressing "Show more" until everything is shown."""
    more = page.locator(f"{scope} .moreb")
    while more.count():
        more.click()
    return page.eval_on_selector_all(f"{scope} .code", "els => els.map(e => e.textContent)")


# --- home: tiles ---


def test_home_has_five_tiles_with_a_name_and_a_drawing_only(page: Page):
    open_page(page, DESKTOP)
    expect(page).to_have_title("Path Guide")
    expect(page.get_by_role("heading", level=1)).to_have_text("Code or term")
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


# --- home: search over both classifiers ---


def test_morphology_code_on_home(page: Page):
    open_page(page, DESKTOP)
    search_home(page, "8140/3")
    expect(page.locator(".tiles")).to_be_hidden()
    expect(page.locator(".book-h")).to_have_text(["Morphology"])  # no empty Topography heading
    found = codes(page, ".results")
    assert "81400/3" in found and "8140A/3" in found
    assert all(c.startswith("8140") and c.endswith("/3") for c in found)


def test_topography_code_on_home(page: Page):
    open_page(page, DESKTOP)
    search_home(page, "C18.0")
    expect(page.locator(".book-h")).to_have_text(["Topography"])
    assert codes(page, ".results") == ["C18.0"]
    expect(page.locator(".results .term")).to_have_text("Caecum")


@pytest.mark.parametrize("query", ["mucinous", "gland"])
def test_home_finds_the_same_codes_as_the_classifier_pages(page: Page, query: str):
    open_page(page, DESKTOP)
    search_home(page, query)
    home = {b: codes(page, f'.results[data-book="{b}"]') for b in ("morphology", "topography")}
    for book, found in home.items():
        page.goto(f"/#{book}")
        page.locator(".classifier input[type=search]").fill(query)
        expect(page.locator(".classifier .meta")).to_have_text(f"{len(found)} found")
        assert codes(page, ".classifier .results") == found
    assert home["morphology"]


def test_words_found_in_both_books_stand_under_two_headings(page: Page):
    open_page(page, DESKTOP)
    search_home(page, "gland")
    expect(page.locator(".book-h")).to_have_text(["Morphology", "Topography"])
    expect(page.locator('.results[data-book="morphology"] .card')).to_have_count(10)
    page.locator('.results[data-book="topography"] .moreb').click()
    expect(page.locator('.results[data-book="morphology"] .card')).to_have_count(10)
    assert page.locator('.results[data-book="topography"] .card').count() > 10


def test_home_cards_open_and_mark_the_matched_term(page: Page):
    open_page(page, DESKTOP)
    search_home(page, "malignancy")
    card = page.locator(".card", has=page.locator(".code", has_text="80000/3"))
    expect(card.locator(".row")).to_have_attribute("aria-expanded", "true")
    expect(card.locator("li.hit")).to_have_text("Malignancy")
    expect(card.locator("li.hit > .t")).to_have_css("background-color", "rgb(255, 227, 235)")
    card.locator(".row").click()
    expect(card.locator(".terms")).to_be_hidden()


def test_ctrl_k_focuses_and_esc_brings_the_tiles_back(page: Page):
    open_page(page, DESKTOP)
    page.keyboard.press("Control+k")
    box = page.locator(".home input[type=search]")
    expect(box).to_be_focused()
    page.keyboard.type("caecum")
    expect(page.locator(".results .card").first).to_be_visible()
    page.keyboard.press("Escape")
    expect(box).to_have_value("")
    expect(page.locator(".tiles")).to_be_visible()
    expect(page.locator(".home .card")).to_have_count(0)


def test_nothing_found_on_home(page: Page):
    open_page(page, DESKTOP)
    search_home(page, "zzzz qqq")
    expect(page.locator(".home .browse")).to_have_text("Nothing found for “zzzz qqq”.")


def test_home_says_when_the_data_does_not_load(page: Page):
    page.route("**/data/topography.json", lambda route: route.fulfill(status=404, body="no"))
    open_page(page, DESKTOP)
    page.locator(".home input[type=search]").fill("caecum")
    expect(page.locator(".home .browse")).to_contain_text("Could not load the data")


def test_path_guide_in_the_header_returns_to_the_tiles(page: Page):
    open_page(page, DESKTOP, "#morphology")
    page.locator(".brand").click()
    expect(page.locator(".tiles")).to_be_visible()
    search_home(page, "caecum")
    page.locator(".brand").click()  # also from the results of the home page itself
    expect(page.locator(".tiles")).to_be_visible()
    expect(page.locator(".home input")).to_have_value("")


@pytest.mark.parametrize("width", WIDTHS)
def test_home_search_box_stays_visible(page: Page, width: int):
    open_page(page, width)
    box = search_home(page, "carcinoma")
    assert box.evaluate("e => parseFloat(getComputedStyle(e).fontSize)") >= 16
    page.mouse.wheel(0, 3000)
    page.wait_for_timeout(200)
    expect(box).to_be_in_viewport(ratio=1)
    assert page.evaluate("document.documentElement.scrollWidth") <= width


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
