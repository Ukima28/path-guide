"""Steps 9 and 21b: TNM viewer. Systems (side list; swipe strip on phones) -> sites -> site page with
Anatomical Sites and Subsites, then pT, pN, pM (per part) with notes and the lymph node
requirement. Text on the page is compared with site/data/tnm.json."""

import json
import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

from tests.conftest import DESKTOP, PHONE, TABLET, open_groups

DATA = json.loads(
    (Path(__file__).resolve().parent.parent / "site/data/tnm.json").read_text("utf-8")
)
HN = DATA["systems"][0]


def open_tnm(page: Page, width: int = DESKTOP, hash_: str = "#tnm"):
    page.set_viewport_size({"width": width, "height": 900})
    page.goto(f"/{hash_}")
    expect(page.locator(".tnm-site .blk").first).to_be_visible()
    open_groups(page)


def sites(page: Page):
    """The site list that is shown at this width (sidebar or phone chips)."""
    return page.locator(".tsites:visible .tsite")


def block(page: Page, heading: str, part: str | None = None):
    scope = page.locator(".tpart").filter(has_text=part) if part else page.locator(".tnm-site")
    return scope.locator(".blk").filter(
        has=page.locator(".blk-h", has_text=re.compile(f"^{re.escape(heading)}$"))
    )


def below_band(page: Page) -> float:
    """Bottom of the title band that stays visible: where a block starts after a jump."""
    return page.locator(".hero").evaluate("e => e.getBoundingClientRect().bottom")


def labels(blk):
    return blk.locator(".cat .lab").all_text_contents()


@pytest.mark.parametrize("width", [PHONE, TABLET, DESKTOP])
def test_oral_cavity_page(page: Page, width: int):
    open_tnm(page, width)
    expect(page.locator(".slot[aria-current]")).to_have_text("Head and Neck Tumours")
    expect(sites(page)).to_have_text([s["name"] for s in HN["sites"]])
    expect(page.locator(".ptitle")).to_have_text("Oral Cavity and Mucosal Lip")
    expect(page.locator(".blk-h")).to_have_text(
        [
            "Anatomical Sites and Subsites",
            "pT – Primary Tumour",
            "pN – Regional Lymph Nodes",
            "pM – Distant Metastasis*",
        ]
    )
    pt = block(page, "pT – Primary Tumour")
    assert labels(pt) == ["pTX", "pT0", "pTis", "pT1", "pT2", "pT3", "pT4a", "pT4b"]
    t4a = pt.locator(".cat").filter(has=page.locator(".lab", has_text=re.compile("^pT4a$")))
    expect(t4a.locator(".def")).to_contain_text("depth of invasion\nor\nTumour invades")
    pn = block(page, "pN – Regional Lymph Nodes")
    expect(pn.locator(".intro").first).to_contain_text("six or more lymph nodes")
    expect(pn.locator(".cat.l1 .lab")).to_have_text(["pN2a", "pN2b", "pN2c"])
    pm = block(page, "pM – Distant Metastasis*")
    assert labels(pm) == ["pM1"]
    expect(pm.locator(".notes")).to_contain_text("pM0 and pMX are not valid categories.")
    # the page shows the definitions exactly as in tnm.json
    oral = HN["sites"][0]["parts"][0]["blocks"][0]
    defs = [re.sub(r"<sup>(.*?)</sup>", r"\1", it["d"]) for it in oral["items"] if "c" in it]
    assert pt.locator(".cat .def").all_inner_texts() == defs
    sw = page.evaluate("document.documentElement.scrollWidth")
    assert sw <= width, f"sideways scroll at {width}px"


@pytest.mark.parametrize("width", [PHONE, DESKTOP])
def test_pharynx_parts(page: Page, width: int):
    open_tnm(page, width)
    sites(page).filter(has_text=re.compile("^Pharynx$")).click()
    expect(page.locator(".ptitle")).to_have_text("Pharynx")
    expect(page.locator(".tpart-h")).to_have_text([p["name"] for p in HN["sites"][1]["parts"]])
    naso = block(page, "pM – Distant Metastasis*", "Nasopharynx (C11)")
    assert labels(naso) == ["pM1", "pM1a", "pM1b"]
    expect(page).to_have_url(re.compile("#tnm/head-and-neck-tumours/pharynx$"))
    assert page.evaluate("document.documentElement.scrollWidth") <= width


def test_link_opens_site_and_footnote_marks_are_superscript(page: Page):
    open_tnm(page, hash_="#tnm/head-and-neck-tumours/larynx")
    expect(page.locator(".ptitle")).to_have_text("Larynx")
    expect(page.locator(".tsites:visible .tsite[aria-current]")).to_have_text("Larynx")
    expect(page.locator(".tsub")).to_have_text(["Supraglottis", "Glottis", "Subglottis"])
    open_tnm(page, hash_="#tnm")
    expect(page.locator(".cat .def sup").first).to_have_text("1,2")


def test_labels_never_overlap_definitions_on_any_site(page: Page):
    """Long labels ("pTis (Paget)", "pN1a(sn)") widen the label column of their block."""
    open_tnm(page)
    hrefs = page.evaluate(
        "fetch('data/tnm.json').then(r => r.json()).then(d => d.systems.flatMap(s =>"
        " s.sites.map(t => [s.name, t.name])))"
    )
    slug = lambda s: re.sub(r"^-|-$", "", re.sub(r"[^a-z0-9]+", "-", s.lower()))
    bad = []
    for system, site in hrefs:
        page.goto(f"/#tnm/{slug(system)}/{slug(site)}")
        expect(page.locator(".ptitle")).to_have_text(site)
        bad += page.evaluate(
            """() => [...document.querySelectorAll('.cat .lab')].filter(l =>
                 l.getBoundingClientRect().right > l.nextElementSibling.getBoundingClientRect().left + 0.5
               ).map(l => l.textContent)"""
        )
    assert bad == []


@pytest.mark.parametrize("width", [PHONE, TABLET, DESKTOP])
def test_figo_column_levels_and_serum_table(page: Page, width: int):
    open_tnm(page, width, "#tnm/gynaecological-tumours/cervix-uteri")
    pt = block(page, "pT – Primary Tumour")
    row = pt.locator(".cat").filter(has=page.locator(".lab", has_text=re.compile("^pT1a1$")))
    expect(row.locator(".xcol")).to_have_text("IA1")
    pad = row.evaluate("e => parseFloat(getComputedStyle(e).paddingLeft)")
    lab = row.locator(".lab").evaluate("e => parseFloat(getComputedStyle(e).paddingLeft)")
    if width == PHONE:  # level 2: the whole row is indented
        assert (pad, lab) == (36, 0)
    else:  # level 2 inside the label column; FIGO and definitions stay in their columns
        assert pad == 0 and lab > 0
    if width == PHONE:  # the column name goes with the stage
        content = row.locator(".xcol").evaluate("e => getComputedStyle(e, '::before').content")
        assert "FIGO" in content
    else:
        expect(pt.locator(".cat.hd")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    open_tnm(page, width, "#tnm/urological-tumours/testis")
    expect(page.locator(".ttab th")).to_have_text(["", "LDH", "hCG (mIU/ml)", "AFP (ng/ml)"])
    assert page.evaluate("document.documentElement.scrollWidth") <= width


@pytest.mark.parametrize("width", [PHONE, DESKTOP])
def test_systems_open_and_close_like_an_accordion(page: Page, width: int):
    open_tnm(page, width)

    def slot(name):
        return page.locator("button.slot", has_text=re.compile(f"^{name}$"))

    head, skin = slot("Head and Neck Tumours"), slot("Skin Tumours")
    expect(head).to_have_attribute("aria-expanded", "true")  # the shown site's system
    skin.click()
    expect(skin).to_have_attribute("aria-expanded", "true")
    expect(head).to_have_attribute("aria-expanded", "false")  # the other one closes
    expect(sites(page)).to_have_text([s["name"] for s in DATA["systems"][4]["sites"]])
    expect(page.locator(".ptitle")).to_have_text("Oral Cavity and Mucosal Lip")  # unchanged
    skin.click()
    expect(skin).to_have_attribute("aria-expanded", "false")
    expect(page.locator(".tsites:visible")).to_have_count(0)
    skin.click()
    sites(page).filter(has_text=re.compile("^Melanoma of Skin$")).click()
    expect(page.locator(".ptitle")).to_have_text("Melanoma of Skin")
    expect(skin).to_have_attribute("aria-expanded", "true")
    assert page.evaluate("document.documentElement.scrollWidth") <= width


def test_sidebar_scrolls_on_its_own(page: Page):
    page.set_viewport_size({"width": DESKTOP, "height": 500})
    page.goto("/#tnm/digestive-system-tumours/oesophagus")
    nav = page.locator(".tnm .slots")
    open_groups(page)
    expect(nav.locator("button.slot").first).to_be_visible()
    box = nav.evaluate("e => [e.scrollHeight, e.clientHeight, getComputedStyle(e).overflowY]")
    assert box[0] > box[1] and box[1] <= 500 and box[2] == "auto"
    nav.hover()
    before = page.evaluate("window.scrollY")
    page.mouse.wheel(0, 300)
    page.wait_for_timeout(200)
    assert nav.evaluate("e => e.scrollTop") > 0
    assert page.evaluate("window.scrollY") == before  # the page itself did not move


def test_opening_a_system_keeps_the_sidebar_in_place(page: Page):
    page.set_viewport_size({"width": DESKTOP, "height": 700})
    page.goto("/#tnm/head-and-neck-tumours/larynx")
    nav = page.locator(".tnm .slots")
    open_groups(page)
    expect(nav.locator("button.slot").first).to_be_visible()
    nav.evaluate("e => { e.scrollTop = e.scrollHeight }")
    skin = nav.locator("button.slot", has_text="Skin Tumours")
    y = skin.evaluate("e => e.getBoundingClientRect().top")
    assert 0 < y < 600
    skin.click()  # Head and Neck's long list above it closes
    expect(skin).to_have_attribute("aria-expanded", "true")
    assert abs(skin.evaluate("e => e.getBoundingClientRect().top") - y) < 2


def test_open_system_has_the_book_colour_and_the_sidebar_stays_put(page: Page):
    page.set_viewport_size({"width": DESKTOP, "height": 650})
    page.goto("/#tnm/digestive-system-tumours/stomach")
    nav = page.locator(".tnm .slots")
    open_groups(page)
    expect(nav.locator("button.slot").first).to_be_visible()
    bg = "e => getComputedStyle(e).backgroundColor"
    digestive = nav.locator("button.slot", has_text="Digestive System Tumours")
    skin = nav.locator("button.slot", has_text="Skin Tumours")
    open_, closed = "rgb(210, 236, 87)", "rgba(0, 0, 0, 0)"
    assert (digestive.evaluate(bg), skin.evaluate(bg)) == (open_, closed)
    page.mouse.move(900, 400)
    skin.click()
    page.mouse.move(900, 400)
    assert (digestive.evaluate(bg), skin.evaluate(bg)) == (closed, open_)
    expect(nav.locator(".tsites .tsite")).to_have_count(5)
    # no scrollbar on the sidebar
    assert nav.evaluate("e => getComputedStyle(e).scrollbarWidth") == "none"
    # scrolling the article to its end does not push the sidebar up
    page.mouse.move(900, 400)
    for y in (300, 900, 100000):
        page.evaluate(f"window.scrollTo(0, {y})")
        page.wait_for_timeout(50)
        top = nav.evaluate("e => e.getBoundingClientRect().top")
        assert top >= 0, (y, top)


@pytest.mark.parametrize("width", [PHONE, TABLET, DESKTOP])
def test_long_system_names_fit_their_buttons(page: Page, width: int):
    """ "Adrenal Medulla and Extra-Adrenal Paraganglia Tumours" wraps inside its button."""
    open_tnm(page, width)
    nav = page.locator(".tnm .slots")
    over = nav.evaluate(
        """n => [...n.querySelectorAll('button.slot, .tsite')]
             .filter(b => b.offsetParent && b.scrollHeight > b.clientHeight + 1)
             .map(b => b.textContent)"""
    )
    assert over == []


@pytest.mark.parametrize("width", [PHONE, DESKTOP])
def test_title_buttons_jump_to_the_categories_or_parts(page: Page, width: int):
    open_tnm(page, width, "#tnm/digestive-system-tumours/stomach")
    buttons = page.locator(".jump button")
    expect(buttons).to_have_text(["pT", "pN", "pM"])
    buttons.nth(1).click()
    expect(block(page, "pN – Regional Lymph Nodes").locator(".blk-h")).to_be_focused()
    assert abs(block(page, "pN – Regional Lymph Nodes").bounding_box()["y"] - below_band(page)) < 20
    expect(page).to_have_url(re.compile("#tnm/digestive-system-tumours/stomach$"))
    # a site with parts: a button per part
    page.goto("/#tnm/head-and-neck-tumours/pharynx")
    # (the code in brackets is left out of the button; the part's heading has it)
    names = [re.sub(r" \([^()]*\)$", "", p["name"]) for p in HN["sites"][1]["parts"]]
    expect(buttons).to_have_text(names)
    buttons.nth(2).click()
    expect(page.locator(".tpart-h").nth(2)).to_be_focused()
    assert abs(page.locator(".tpart").nth(2).bounding_box()["y"] - below_band(page)) < 20


@pytest.mark.parametrize("width", [PHONE, DESKTOP])
def test_anatomical_sites_are_closed_until_opened(page: Page, width: int):
    open_tnm(page, width)
    sub = page.locator(".blk.ss")
    button = sub.get_by_role("button", name="Anatomical Sites and Subsites")
    expect(button).to_have_attribute("aria-expanded", "false")
    expect(sub.locator(".blk-b")).to_be_hidden()
    button.click()
    expect(button).to_have_attribute("aria-expanded", "true")
    expect(sub.locator(".blk-b")).to_be_visible()
    button.click()
    expect(sub.locator(".blk-b")).to_be_hidden()


@pytest.mark.parametrize("size", [(1478, 703), (1024, 768), (TABLET, 1180)])
def test_title_row_is_the_same_on_every_site(page: Page, size: tuple[int, int]):
    """All 58 sites: one height of the title row, buttons on one line, anatomical blocks closed."""
    page.set_viewport_size({"width": size[0], "height": size[1]})
    page.goto("/#tnm")
    expect(page.locator(".blk").first).to_be_visible()
    hrefs = page.evaluate(
        "fetch('data/tnm.json').then(r => r.json()).then(d => d.systems.flatMap(s =>"
        " s.sites.map(t => [s.name, t.name])))"
    )
    assert len(hrefs) == 58
    slug = lambda s: re.sub(r"^-|-$", "", re.sub(r"[^a-z0-9]+", "-", s.lower()))
    bad = []
    for system, site in hrefs:
        page.goto(f"/#tnm/{slug(system)}/{slug(site)}")
        expect(page.locator(".ptitle")).to_have_text(site)
        height, rows, opened = page.evaluate(
            """() => [document.querySelector('.hero').offsetHeight,
                 ...[...document.querySelectorAll('.jump')].map(j =>
                   new Set([...j.children].map(b => b.getBoundingClientRect().y)).size)
                   .reduce((a, b) => [Math.max(a[0], b)], [0]),
                 document.querySelectorAll('.ss .blk-b:not([hidden])').length]"""
        )
        if (height, rows, opened) != (96, 1, 0):
            bad.append((site, height, rows, opened))
    assert bad == []


@pytest.mark.parametrize("height", [700, 900])
def test_last_system_is_reachable_at_the_top_of_the_page(page: Page, height: int):
    """The side list ends inside the window although it starts below the page title."""
    page.set_viewport_size({"width": DESKTOP, "height": height})
    page.goto("/#tnm/digestive-system-tumours/stomach")
    nav = page.locator(".tnm .slots")
    open_groups(page)
    expect(nav.locator("button.slot").first).to_be_visible()
    nav.evaluate("e => { e.scrollTop = e.scrollHeight }")
    last = nav.locator("button.slot", has_text="Brain and Spinal Cord").bounding_box()
    assert last["y"] + last["height"] <= height
    assert page.evaluate("window.scrollY") == 0


def test_phone_site_names_are_whole_in_their_strip(page: Page):
    open_tnm(page, PHONE, "#tnm/gynaecological-tumours/cervix-uteri")
    cut = page.locator(".phone-sites .tsite").evaluate_all(
        "els => els.filter(e => e.scrollWidth > e.clientWidth).map(e => e.textContent)"
    )
    assert cut == []
    expect(page.locator(".phone-sites .tsite[aria-current]")).to_be_in_viewport(ratio=1)


@pytest.mark.parametrize("width", [360, TABLET])
def test_no_sideways_scroll_on_any_site(page: Page, width: int):
    page.set_viewport_size({"width": width, "height": 900})
    slug = lambda s: re.sub(r"^-|-$", "", re.sub(r"[^a-z0-9]+", "-", s.lower()))
    wide = []
    for system in DATA["systems"]:
        for site in system["sites"]:
            page.goto(f"/#tnm/{slug(system['name'])}/{slug(site['name'])}")
            expect(page.locator(".ptitle")).to_have_text(site["name"])
            if page.evaluate("document.documentElement.scrollWidth") > width:
                wide.append(site["name"])
    assert wide == []


@pytest.mark.parametrize("width", [360, TABLET, DESKTOP])
def test_larynx_bracket_spans_its_rows(page: Page, width: int):
    open_tnm(page, width, "#tnm/head-and-neck-tumours/larynx")
    page.locator(".ss-b").click()
    groups = page.locator(".joined")
    expect(groups).to_have_count(2)
    expect(groups.nth(0).locator(".cat")).to_have_count(3)
    expect(groups.nth(1).locator(".cat")).to_have_count(2)
    expect(page.locator(".blk.ss .cat")).to_have_count(11)  # no row is drawn twice
    rows, text = groups.nth(0).locator("> div").bounding_box(), groups.nth(0).locator("p")
    box = text.bounding_box()
    assert box["height"] > rows["height"] - 24 and box["x"] >= rows["x"] + rows["width"]


@pytest.mark.parametrize("width", [360, TABLET, DESKTOP])
def test_uvea_figure_table(page: Page, width: int):
    open_tnm(page, width, "#tnm/ophthalmic-tumours/melanoma-of-uvea")
    cells = page.locator(".grid td[class]")
    expect(cells).to_have_count(42)
    got = cells.evaluate_all(
        "es => es.map(e => [e.textContent, getComputedStyle(e).backgroundColor])"
    )
    shades = {n: {c for t, c in got if t == n} for n in "1234"}
    assert all(len(s) == 1 for s in shades.values()) and len(set.union(*shades.values())) == 4
    empty = [c for t, c in got if not t]  # by rows: 4 of category 4, then 3 + 1 of category 3
    assert empty == [*shades["4"]] * 4 + [*shades["3"]] * 4
    assert page.locator(".grid").evaluate("e => e.scrollWidth <= e.parentElement.clientWidth")


def test_heritable_trait_block_has_a_short_button(page: Page):
    open_tnm(page, DESKTOP, "#tnm/ophthalmic-tumours/retinoblastoma")
    button = page.locator("[data-jump]").last
    expect(button).to_have_text("H")
    button.click()
    expect(page.locator(".blk-h").last).to_be_focused()
