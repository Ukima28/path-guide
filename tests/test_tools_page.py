"""Steps 11-14 and 21c: Tools tab (SPEC "Tools"). Home with category cards and search; each of the 34
ported tools gives MORPHEOS's result for one sample input (tests/tools_scenarios.py, results
recorded from MORPHEOS in tests/tools_expected.json: wording, verdicts, key values); values
survive a reload; the "?" manual; no sideways scroll at 390 / 820 / 1440; "Обране"
(favourites) on top."""

import json
import re
import sys
from pathlib import Path

import pytest
from playwright.sync_api import Browser, Page, expect

from tests.conftest import DESKTOP, PHONE, TABLET, WIDTHS

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tools_scenarios import SCENARIOS, capture, control, run_steps

EXPECTED = json.loads((Path(__file__).resolve().parent / "tools_expected.json").read_text("utf-8"))
# All tools in MORPHEOS order (the catalog): part 1 (step 11) and part 2 (step 12).
ALL = list(EXPECTED)
PART1 = ALL[:11]
# Own tools (step 14, docs/plans/step-14-own-tools.md), placed after the tool they follow.
OWN_AFTER = {
    "adrenal": "fl",
    "phyllodes": "adrenal",
    "uterine-smt": "phyllodes",
    "meningioma": "uterine-smt",
    "breast-ln": "polyp",
}
OWN = list(OWN_AFTER)
CARDS = list(ALL)
for _own, _after in OWN_AFTER.items():
    CARDS.insert(CARDS.index(_after) + 1, _own)


def open_tools(page: Page, hash_: str = "#tools", width: int = DESKTOP):
    page.set_viewport_size({"width": width, "height": 900})
    page.goto(f"/{hash_}")
    expect(page.locator(".tools h1")).to_be_visible()


def test_home_lists_categories_in_morpheos_order_all_ready(page: Page):
    open_tools(page)
    expect(page.locator(".tcat h2")).to_have_text(
        [
            "Базові утиліти",
            "Оцінка ІГХ",
            "Градація пухлин",
            "Прогноз і стадіювання",
            "Відповідь на терапію",
            "Ненеопластична патологія",
        ]
    )
    hashes = page.locator("a.tcard").evaluate_all("as => as.map(a => a.hash)")
    assert [h.split("/")[-1] for h in hashes] == CARDS
    assert len(ALL) == 34
    assert len(CARDS) == 39
    expect(page.locator(".tcard.soon")).to_have_count(0)


def test_search_her2_leaves_only_her2(page: Page):
    open_tools(page)
    page.get_by_label("Пошук інструмента").fill("her2")
    expect(page.locator(".tcard .tn")).to_have_text(["HER2"])
    page.get_by_role("button", name="Скинути фільтри").click()
    expect(page.locator(".tcard")).to_have_count(39)


def test_search_by_description_and_category(page: Page):
    open_tools(page)
    page.get_by_label("Пошук інструмента").fill("allred")
    expect(page.locator(".tcard .tn")).to_have_text(["ER / PR"])
    page.get_by_label("Пошук інструмента").fill("базові")
    expect(page.locator(".tcard .tn")).to_have_count(3)
    page.get_by_label("Пошук інструмента").fill("ничого такого")
    expect(page.locator(".tools")).to_contain_text("Нічого не знайдено.")


def test_card_opens_tool_and_back_returns(page: Page):
    open_tools(page)
    page.locator("a.tcard", has_text="H-score").click()
    expect(page).to_have_url(re.compile(r"#tools/hscore$"))
    expect(page.locator(".tools h1")).to_have_text("H-score")
    expect(page.locator(".tools .about")).to_have_text(
        "Оцінка ІГХ · 1 × слабкі + 2 × помірні + 3 × сильні, 0–300"
    )
    page.get_by_role("link", name="Назад").click()
    expect(page).to_have_url(re.compile(r"#tools$"))


def test_unknown_tool_goes_to_tools_home(page: Page):
    page.goto("/#tools/no-such-tool")
    expect(page).to_have_url(re.compile(r"#tools$"))


@pytest.mark.parametrize("tool", ALL)
def test_tool_gives_the_morpheos_result(page: Page, tool: str):
    """Same input as typed into MORPHEOS: same wording, verdicts and key values."""
    open_tools(page, f"#tools/{tool}")
    run_steps(page, SCENARIOS[tool])
    assert capture(page, tool, "here") == EXPECTED[tool]


@pytest.mark.parametrize("tool", CARDS)
def test_manual_opens_from_the_question_button(page: Page, tool: str):
    open_tools(page, f"#tools/{tool}")
    page.get_by_role("button", name="Методологія й сфера застосування").click()
    dlg = page.locator("dialog[open]")
    expect(dlg.locator(".man h3").first).to_have_text("Призначення")
    expect(dlg.locator(".man")).to_contain_text("Джерела")
    dlg.get_by_role("button", name="Закрити").click()
    expect(page.locator("dialog")).to_have_count(0)


def test_values_survive_a_reload(page: Page):
    open_tools(page, "#tools/hscore")
    run_steps(page, SCENARIOS["hscore"])
    page.reload()
    expect(control(page, "Сильне (3+), %")).to_have_value("30")
    assert capture(page, "hscore", "here") == EXPECTED["hscore"]


def test_counter_survives_a_reload_and_undo(page: Page):
    open_tools(page, "#tools/counter")
    run_steps(page, [("keys", "1", 3), ("keys", "2", 2)])
    expect(page.locator(".total")).to_contain_text("Усього: 5")
    page.keyboard.press("Backspace")
    expect(page.locator(".total")).to_contain_text("Усього: 4")
    page.reload()
    expect(page.locator(".total")).to_contain_text("Усього: 4")


def test_typing_keeps_focus_in_the_field(page: Page):
    open_tools(page, "#tools/pdl1")
    field = control(page, "Усього життєздатних пухлинних клітин")
    field.click()
    page.keyboard.type("1,5")
    expect(control(page, "Усього життєздатних пухлинних клітин")).to_have_value("1,5")
    assert page.evaluate("document.activeElement.dataset.k") == "s.tc"


def test_copy_puts_the_wording_on_the_clipboard(page: Page, context):
    context.grant_permissions(["clipboard-read", "clipboard-write"])
    open_tools(page, "#tools/hscore")
    run_steps(page, SCENARIOS["hscore"])
    page.get_by_role("button", name="Скопіювати").click()
    expect(page.locator(".toast")).to_have_text("Скопійовано")
    assert page.evaluate("navigator.clipboard.readText()") == EXPECTED["hscore"]["texts"][0]


def test_microscope_profile_feeds_hpf(page: Page):
    open_tools(page, "#tools/microscope")
    run_steps(page, SCENARIOS["microscope"])
    page.goto("/#tools/hpf")
    expect(page.locator(".tools output.big")).to_contain_text("0,1963 мм²")


@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("hash_", ["#tools", *[f"#tools/{t}" for t in CARDS]])
def test_no_sideways_scroll(page: Page, width: int, hash_: str):
    open_tools(page, hash_, width)
    assert page.evaluate("document.documentElement.scrollWidth") <= width


def test_data_tool_clear_and_list_and_microscope_button(page: Page):
    """Shared engine: "Очистити" returns to the start values; list rows are added and removed;
    the diameter button takes the active microscope profile."""
    open_tools(page, "#tools/microscope")
    control(page, "Field number окуляра, мм").fill("20")
    page.goto("/#tools/fl")
    page.get_by_role("button", name="40×: 0,5").click()
    expect(control(page, "Діаметр поля зору, мм")).to_have_value("0,5")
    page.get_by_role("button", name=re.compile(r"^\W*Фолікул$")).click()
    expect(page.get_by_label("Фолікул 2", exact=True)).to_be_visible()
    page.get_by_role("button", name="Прибрати: Фолікул 2").click()
    expect(page.get_by_label("Фолікул 2", exact=True)).to_have_count(0)
    page.get_by_role("button", name="Очистити").click()
    expect(control(page, "Діаметр поля зору, мм")).to_have_value("")
    expect(page.get_by_role("button", name="Очистити")).to_have_count(0)


# --- Обране (step 13) ---


def star(scope, name: str):
    return scope.get_by_role("button", name=f"{name}: додати в обране")


def test_favourites_on_top_in_order_of_adding(page: Page):
    open_tools(page)
    expect(page.locator(".tcat.fav")).to_have_count(0)
    star(page, "HER2").click()
    page.locator("a.tcard", has_text="Gleason / ISUP").first.click()
    page.get_by_role("button", name="Gleason / ISUP: додати в обране").click()
    expect(
        page.get_by_role("button", name="Gleason / ISUP: прибрати з обраного")
    ).to_have_attribute("aria-pressed", "true")
    page.get_by_role("link", name="Назад").click()
    first = page.locator(".tcat").first
    expect(first.locator("h2")).to_have_text("Обране")
    expect(first.locator(".tcard .tn")).to_have_text(["HER2", "Gleason / ISUP"])
    # They stay in their own categories too.
    expect(page.locator(".tcard .tn", has_text=re.compile("^HER2$"))).to_have_count(2)
    page.reload()
    expect(page.locator(".tcat.fav .tcard .tn")).to_have_text(["HER2", "Gleason / ISUP"])
    page.locator(".tcat.fav").get_by_role("button", name="HER2: прибрати з обраного").click()
    expect(page.locator(".tcat.fav .tcard .tn")).to_have_text(["Gleason / ISUP"])


def test_search_filters_favourites(page: Page):
    open_tools(page)
    star(page, "HER2").click()
    page.get_by_label("Пошук інструмента").fill("gleason")
    expect(page.locator(".tcat.fav")).to_have_count(0)
    page.get_by_label("Пошук інструмента").fill("her2")
    expect(page.locator(".tcat.fav .tcard .tn")).to_have_text(["HER2"])


@pytest.mark.parametrize("width", [PHONE, TABLET, DESKTOP])
def test_favourites_fit_without_sideways_scroll(page: Page, width: int):
    open_tools(page, width=width)
    star(page, "HER2").click()
    star(page, "Профіль мікроскопа").click()
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    box = page.locator(".tcat.fav .tcard").first.bounding_box()
    btn = page.locator(".tcat.fav .star").first.bounding_box()
    assert btn["x"] + btn["width"] <= box["x"] + box["width"] + 1
    assert btn["height"] >= 44


# --- Own tools (step 14): one worked example each, wording from docs/plans/step-14-own-tools.md ---

OWN_EXAMPLES = {
    "adrenal": (
        [
            ("fill", "Мітози на 10 мм² (50 полів зору)", "12"),
            ("check", "Некроз"),
            ("check", "Інвазія капсули"),
            ("check", "Венозна інвазія"),
        ],
        "Weiss 4 з 9",
        (
            "Адренокортикальна пухлина за системою Weiss — 4 з 9 (мітози > 5 на 10 мм², некроз, "
            "інвазія капсули, венозна інвазія): відповідає адренокортикальній карциномі; мітотичний "
            "ступінь — низький (12 мітозів на 10 мм²)."
        ),
    ),
    "phyllodes": (
        [
            ("pickv", "Межа пухлини", "1"),
            ("seg", "Клітинність строми", "помірна"),
            ("seg", "Атипія строми", "помірна"),
            ("fill", "Мітози на 1 мм²", "3"),
            ("seg", "Розростання строми", "немає"),
        ],
        "Філоїдна пухлина межова",
        (
            "Філоїдна пухлина, межова (ВООЗ 2019): межа — чітка, місцями інфільтративна, клітинність "
            "строми — помірна, атипія строми — помірна, мітози — 3 на 1 мм², розростання строми — немає."
        ),
    ),
    "uterine-smt": (
        [
            ("pickv", "Ядерна атипія", "3"),
            ("fill", "Мітози на 2 мм²", "12"),
            ("seg", "Некроз", "немає"),
        ],
        "Лейоміосаркома (веретеноклітинна)",
        (
            "Гладком'язова пухлина матки, веретеноклітинна: ядерна атипія — дифузна помірна чи "
            "виражена, мітози — 12 на 2 мм², некроз — немає; щонайменше дві з трьох ознак "
            "лейоміосаркоми — відповідає веретеноклітинній лейоміосаркомі."
        ),
    ),
    "meningioma": (
        [("fill", "Мітози на 1,6 мм²", "6"), ("check", "Помітні ядерця")],
        "Менінгіома, CNS WHO ступінь 2",
        "Менінгіома, CNS WHO ступінь 2 (6 мітозів на 1,6 мм²); мітози — 6 на 1,6 мм².",
    ),
    "breast-ln": (
        [
            ("fill", "Найбільше суцільне скупчення пухлинних клітин, мм", "1,2"),
            ("fill", "Досліджено лімфовузлів", "12"),
            ("fill", "З мікрометастазами", "1"),
        ],
        "Мікрометастаз",
        (
            "Найбільше вогнище в лімфовузлі — 1,2 мм: мікрометастаз (> 0,2 мм до 2 мм чи > 200 "
            "клітин). Досліджено лімфовузлів — 12: з макрометастазами — 0, з мікрометастазами — 1, "
            "з ізольованими пухлинними клітинами — 0."
        ),
    ),
}


@pytest.mark.parametrize("tool", OWN)
def test_own_tool_worked_example(page: Page, tool: str):
    steps, title, text = OWN_EXAMPLES[tool]
    open_tools(page, f"#tools/{tool}")
    run_steps(page, steps)
    got = capture(page, tool, "here")
    assert got["verdicts"][0][0] == title
    assert got["texts"] == [text]


# --- Look (step 21c) ---


@pytest.mark.parametrize("width", [PHONE, TABLET, DESKTOP])
def test_result_is_a_dark_panel_beside_or_below_the_fields(page: Page, width: int):
    open_tools(page, "#tools/nottingham", width)
    run_steps(page, SCENARIOS["nottingham"])
    fields, panel = page.locator(".inputs").bounding_box(), page.locator(".panel").bounding_box()
    if width == DESKTOP:
        assert panel["x"] >= fields["x"] + fields["width"]
    else:
        assert panel["y"] >= fields["y"] + fields["height"]
    expect(page.locator(".panel")).to_have_css("background-color", "rgb(26, 18, 32)")
    # Scores of the three parts as bars: 3 + 2 + 2 of 9.
    expect(page.locator(".panel .dots i")).to_have_count(9)
    expect(page.locator(".panel .dots i.on")).to_have_count(7)


@pytest.mark.parametrize("height", [703, 647])
@pytest.mark.parametrize("tool", CARDS)
def test_a_tool_is_one_window_on_a_desktop(browser: Browser, base_url: str, tool: str, height: int):
    """Empty and filled in, everything is visible in the user's window (1478 x 703 at 125 %; 647
    with a bar of the browser under the address line)."""
    page = browser.new_page(
        viewport={"width": 1478, "height": height}, device_scale_factor=1.25, base_url=base_url
    )
    page.goto(f"/#tools/{tool}")
    expect(page.locator(".tbody .block").first).to_be_visible()
    page.evaluate("document.fonts.ready")
    hidden = """() => { const t = document.querySelector('.tbody');
        return [document.documentElement.scrollHeight - innerHeight,
                t.scrollHeight - t.clientHeight, t.scrollWidth - t.clientWidth,
                ...[...t.querySelectorAll('.tablebox')].map(e => e.scrollWidth - e.clientWidth)]; }"""
    assert max(page.evaluate(hidden)) <= 0
    run_steps(page, SCENARIOS[tool] if tool in SCENARIOS else OWN_EXAMPLES[tool][0])
    assert max(page.evaluate(hidden)) <= 0
    page.close()


def test_a_low_window_scrolls_only_the_area_under_the_title(page: Page):
    page.set_viewport_size({"width": 1100, "height": 480})
    page.goto("/#tools/gleason")
    expect(page.locator(".tbody .block").first).to_be_visible()
    assert page.evaluate("document.documentElement.scrollHeight - innerHeight") <= 0
    last = page.get_by_role("button", name="Прибрати стовпчик").last
    last.scroll_into_view_if_needed()
    expect(last).to_be_in_viewport(ratio=1)
    expect(page.locator(".hero h1")).to_be_in_viewport(ratio=1)


@pytest.mark.parametrize("tool", CARDS)
def test_touch_targets_and_input_text_on_a_phone(page: Page, tool: str):
    open_tools(page, f"#tools/{tool}", PHONE)
    small = page.evaluate(
        """() => [...document.querySelectorAll('.tools button, .tools select, .tools .seg label,'
                + ' .tools .chk, .tools .back, .tools input:not([type=checkbox]):not([type=radio])')]
              .filter(e => e.offsetParent && e.getBoundingClientRect().height < 44)
              .map(e => e.outerHTML.slice(0, 90))"""
    )
    assert small == []
    sizes = page.locator(".tools .inp").evaluate_all(
        "els => els.map(e => parseFloat(getComputedStyle(e).fontSize))"
    )
    assert all(s >= 16 for s in sizes)
