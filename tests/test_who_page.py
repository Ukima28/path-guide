"""Steps 8 and 21b: WHO groups viewer. Systems in a side list (swipe strip on phones) -> sections (closed
until opened; one-section systems open at once) -> collapsible tree, expand / collapse all.
Text on the page is compared with site/data/who.json."""

import json
import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

from tests.conftest import DESKTOP, PHONE, TABLET, open_groups

DATA = json.loads(
    (Path(__file__).resolve().parent.parent / "site/data/who.json").read_text("utf-8")
)


def flat(items):
    """Every node as the page shows it: heading text, or [code, name]."""
    for n in items:
        yield n["text"] if n.get("heading") else [n.get("code", ""), n["text"]]
        yield from flat(n.get("items", []))


def open_who(page: Page, width: int = DESKTOP, hash_: str = "#who"):
    page.set_viewport_size({"width": width, "height": 900})
    page.goto(f"/{hash_}")
    expect(page.locator(".slot")).to_have_count(13)
    open_groups(page)


def system(page: Page, name: str):
    page.locator(".slot", has_text=re.compile(f"^{re.escape(name)}$")).click()
    expect(page.locator(".slot[aria-current]")).to_have_text(name)
    expect(page.locator(".ptitle")).to_have_text(name)


def section(page: Page, part: str):
    return page.locator(".wsec").filter(has=page.locator(".wst", has_text=part))


def open_section(page: Page, part: str):
    s = section(page, part)
    if s.locator(".wsb").get_attribute("aria-expanded") != "true":
        s.locator(".wsb").click()
    expect(s.locator(".wtree")).to_be_visible()
    return s


def visible_rows(sec):
    """Visible tree rows in page order: heading text, or [code, name]."""
    return sec.locator(".wtree").evaluate(
        """t => [...t.querySelectorAll('.wh, .ent')].filter(e => e.offsetParent !== null)
              .map(e => e.classList.contains('ent')
                ? [e.querySelector('.code').textContent, e.querySelector('.name').textContent]
                : e.textContent)"""
    )


def test_systems_listed_in_book_order(page: Page):
    open_who(page)
    expect(page.locator(".slot")).to_have_text([s["name"] for s in DATA["systems"]])
    expect(page.locator(".slot[aria-current]")).to_have_text("Digestive")


def test_sections_start_closed_and_one_section_systems_open(page: Page):
    open_who(page)
    titles = [s["title"] for s in DATA["systems"][0]["sections"]]
    expect(page.locator(".wst")).to_have_text(titles)
    expect(page.locator(".wtree")).to_have_count(0)
    system(page, "Eye and orbit")
    expect(page.locator(".wtree")).to_have_count(1)
    expect(page.locator(".wsb")).to_have_attribute("aria-expanded", "true")


@pytest.mark.parametrize("width", [PHONE, TABLET, DESKTOP])
def test_digestive_oesophagus_shows_5_character_codes(page: Page, width: int):
    open_who(page, width)
    s = open_section(page, "tumours of the oesophagus")
    ent = s.locator(".ent").filter(has=page.locator(".code", has_text=re.compile("^81400/3$")))
    expect(ent.first).to_be_visible()
    expect(ent.first.locator(".name")).to_have_text("Adenocarcinoma, NOS")
    assert page.evaluate("document.documentElement.scrollWidth") <= width


@pytest.mark.parametrize("width", [PHONE, TABLET, DESKTOP])
def test_thoracic_lung_shows_4_digit_codes(page: Page, width: int):
    open_who(page, width)
    system(page, "Thoracic")
    assert page.url.endswith("#who/thoracic")
    s = open_section(page, "tumours of the lung")
    expect(s.locator(".ent .code", has_text=re.compile("^8140/3$")).first).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth") <= width


def test_expand_and_collapse_all(page: Page):
    open_who(page)
    sec_data = DATA["systems"][0]["sections"][1]  # stomach
    s = open_section(page, "tumours of the stomach")
    assert visible_rows(s) == list(flat(sec_data["items"]))  # opens fully expanded
    s.locator("[data-all='0']").click()
    assert visible_rows(s) == [n["text"] for n in sec_data["items"]]  # top-level headings
    expect(s.locator("button.wh[aria-expanded='true']")).to_have_count(0)
    s.locator("button.wh").first.click()  # one heading by hand
    first = sec_data["items"][0]
    assert (
        visible_rows(s)[: 1 + len(first["items"])] == list(flat([first]))[: 1 + len(first["items"])]
    )
    s.locator("[data-all='1']").click()
    assert visible_rows(s) == list(flat(sec_data["items"]))
    s.locator(".wsb").click()  # close the section
    expect(s.locator(".wtree")).to_have_count(0)


def test_every_line_of_every_system_is_shown_in_order(page: Page):
    """Accuracy: open every section of every system; the page shows exactly who.json."""
    open_who(page)
    for sysd in DATA["systems"]:
        system(page, sysd["name"])
        for i, sec in enumerate(sysd["sections"]):
            s = page.locator(".wsec").nth(i)
            if s.locator(".wsb").get_attribute("aria-expanded") != "true":
                s.locator(".wsb").click()
            expect(s.locator(".wst")).to_have_text(sec["title"])
            assert visible_rows(s) == list(flat(sec["items"])), (sysd["name"], sec["title"])


def test_italic_parts_of_names_and_one_text_colour(page: Page):
    open_who(page, hash_="#who/paediatric")
    s = open_section(page, "Haematolymphoid tumours")
    name = s.locator(".name", has_text="Chronic myeloid leukaemia (CML),")
    expect(name.locator("i")).to_have_text(["BCR", "ABL1"])
    colours = s.evaluate(
        "el => [...new Set([...el.querySelectorAll('.wst, .wh, .ent, .code, .name, i')]"
        ".map(e => getComputedStyle(e).color))]"
    )
    ink = page.evaluate(
        "getComputedStyle(document.documentElement).getPropertyValue('--text').trim()"
    )
    assert len(colours) == 1, colours
    probe = page.evaluate(
        "c => { const d = document.createElement('div'); d.style.color = c;"
        " document.body.append(d); const v = getComputedStyle(d).color; d.remove(); return v; }",
        ink,
    )
    assert colours == [probe]


def test_hash_selects_the_system_and_keeps_the_tab(page: Page):
    open_who(page, hash_="#who/skin")
    expect(page.locator(".slot[aria-current]")).to_have_text("Skin")
    expect(page.locator(".tab[aria-current]")).to_have_text("WHO groups")
    page.locator(".tab", has_text="Morphology").click()
    page.locator(".tab", has_text="WHO groups").click()
    expect(page.locator(".slot[aria-current]")).to_have_text("Digestive")


def test_eye_headings_without_entries_are_shown_as_in_the_file(page: Page):
    open_who(page, hash_="#who/eye-and-orbit")
    empty = page.locator(".wh.empty")
    expect(empty.first).to_have_text("Tumours of the conjunctiva and caruncle")
    expect(empty.first.locator("xpath=..").locator("button")).to_have_count(0)


def test_phone_systems_are_a_swipe_strip(page: Page):
    open_who(page, PHONE)
    slots = page.locator(".slots")
    box = slots.bounding_box()
    first, second = (
        page.locator(".slot").nth(0).bounding_box(),
        page.locator(".slot").nth(1).bounding_box(),
    )
    assert abs(first["y"] - second["y"]) < 2, "systems in one row"
    assert slots.evaluate("e => e.scrollWidth > e.clientWidth"), "strip scrolls sideways"
    assert page.evaluate("document.documentElement.scrollWidth") <= PHONE
    sec = page.locator(".wsec").first.bounding_box()
    assert sec["y"] > box["y"] + box["height"] - 1, "strip above the sections"
    open_section(page, "tumours of the oesophagus")
    btns = page.locator(".acts button")
    widths = [btns.nth(i).bounding_box()["width"] for i in range(2)]
    assert sum(widths) > 0.8 * page.locator(".acts").bounding_box()["width"], "buttons fill the row"
    code = page.locator(".ent .code").first.bounding_box()
    name = page.locator(".ent .name").first.bounding_box()
    assert code["y"] + code["height"] <= name["y"] + 1, "code above name on phone"


@pytest.mark.parametrize("width", [TABLET, DESKTOP])
def test_tablet_and_desktop_have_a_sticky_sidebar(page: Page, width: int):
    open_who(page, width)
    slots = page.locator(".slots").bounding_box()
    sec = page.locator(".wsec").first.bounding_box()
    assert slots["x"] + slots["width"] <= sec["x"], "sidebar left of the sections"
    assert slots["width"] <= (220 if width == TABLET else 280) + 1
    assert page.locator(".gpanel").evaluate("e => getComputedStyle(e).position") == "sticky"
    assert page.evaluate("document.documentElement.scrollWidth") <= width


def test_touch_targets_are_at_least_44px(page: Page):
    open_who(page, PHONE)
    open_section(page, "tumours of the oesophagus")
    for sel in [".slot", ".wsb", "button.wh", ".acts button"]:
        h = page.locator(sel).first.bounding_box()["height"]
        assert h >= 44, (sel, h)


@pytest.mark.parametrize("width", [PHONE, DESKTOP])
def test_no_indentation_at_any_level(page: Page, width: int):
    """User decision: every heading text and every code start at one left edge
    (Thoracic lung has heading -> subgroup -> entity -> subtype)."""
    open_who(page, width, "#who/thoracic")
    s = open_section(page, "tumours of the lung")
    xs = s.evaluate(
        "el => [...el.querySelectorAll('.wh > span, .ent .code')]"
        ".map(e => Math.round(e.getBoundingClientRect().x))"
    )
    assert len(xs) > 100 and len(set(xs)) == 1, sorted(set(xs))


def test_no_sideways_scroll_in_any_system_at_360px(page: Page):
    open_who(page, 360)
    wide = []
    for sysd in DATA["systems"]:
        system(page, sysd["name"])
        page.evaluate(
            "() => { let b; while ((b = document.querySelector('.wsb[aria-expanded=false]')))"
            " b.click(); }"
        )
        if page.evaluate("document.documentElement.scrollWidth") > 360:
            wide.append(sysd["name"])
    assert wide == []
