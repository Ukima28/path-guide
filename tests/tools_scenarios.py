"""One sample input per tool (synthetic values), typed the same way into MORPHEOS and into
Path Guide. MORPHEOS's results were recorded into tests/tools_expected.json by
tools/record_morpheos.py; tests/test_tools_page.py replays the same steps here and compares.

A step is (kind, *args):
  fill   label, value       type into the field with this label
  pick   label, option      choose an option of the select with this label
  seg    group, option      click an option of the segmented choice (radiogroup) named group
  check  label              tick a checkbox
  keys   key, times         press a key on the page (the counter)
  pickv  label, value       choose the option with this value
  segn   group, n, option   like seg, for the n-th of several groups with the same name
  filln  aria label, n, v   type into the n-th field with this aria-label (table rows)
  pickn  aria label, n, v   choose value v in the n-th select with this aria-label
  click  button name        click a button
"""

import re

SCENARIOS = {
    "microscope": [("fill", "Field number окуляра, мм", "20")],
    "hpf": [
        ("fill", "Нараховано (мітозів, клітин)", "12"),
        ("fill", "У скількох полях зору", "10"),
    ],
    "counter": [
        ("keys", "1", 25),
        ("keys", "2", 75),
        ("seg", "Інтерпретація", "НЕП ШКТ і підшлункової"),
        ("fill", "Мітози на 2 мм² (необов'язково)", "3"),
    ],
    "pdl1": [
        ("pick", "Пухлина (пороги)", "Недрібноклітинний рак легені"),
        ("fill", "PD-L1+ пухлинних клітин", "60"),
        ("fill", "PD-L1+ лімфоцитів і макрофагів", "20"),
        ("fill", "Усього життєздатних пухлинних клітин", "200"),
    ],
    "erpr": [
        ("fill", "Пухлинних клітин з ядерним забарвленням, %", "8"),
        ("seg", "Інтенсивність", "помірна"),
    ],
    "her2": [
        ("fill", "Повне сильне мембранне, % клітин", "5"),
        ("fill", "Повне слабке чи помірне, % клітин", "20"),
        ("fill", "Підраховано клітин", "20"),
        ("fill", "Сигналів HER2 (сума)", "90"),
        ("fill", "Сигналів CEP17 (сума)", "60"),
        (
            "check",
            "Повторний сліпий підрахунок (≥ 20 клітин у ділянці ІГХ 2+) підтвердив ту саму групу",
        ),
    ],
    "hscore": [
        ("fill", "Слабке (1+), %", "10"),
        ("fill", "Помірне (2+), %", "20"),
        ("fill", "Сильне (3+), %", "30"),
    ],
    "mmr": [
        ("seg", "Локалізація", "Ендометрій"),
        ("seg", "MLH1", "втрачена"),
        ("seg", "PMS2", "втрачена"),
    ],
    "p53": [
        ("fill", "Сильне ядерне забарвлення, % пухлинних клітин", "90"),
        ("fill", "Частка пухлини з цим патерном, %", "40"),
        (
            "pick",
            "Патерн",
            "Блоковий: суцільне сильне ядерне / ядерно-цитоплазматичне з базального шару",
        ),
    ],
    "endomol": [
        ("seg", "POLE", "без мутації"),
        ("seg", "MMR", "збережено (pMMR)"),
        ("seg", "p53", "аберантний"),
    ],
    "tils": [
        ("fill", "Поле 1, % строми", "12"),
        ("fill", "Поле 2, % строми", "18"),
        ("fill", "Поле 3, % строми", "30"),
    ],
    # --- part 2 (step 12) ---
    "nottingham": [
        ("seg", "Утворення тубул (залоз)", "3 — < 10 %"),
        ("pickv", "Ядерний плеоморфізм", "2"),
        ("fill", "Мітози в 10 полях зору (найактивніша ділянка)", "12"),
        ("fill", "Діаметр поля зору, мм", "0,5"),
    ],
    "npi": [
        ("fill", "Розмір інвазивної пухлини, см", "2,2"),
        ("seg", "Ноттінгемський ступінь", "G2"),
        ("fill", "Уражених лімфовузлів", "1"),
    ],
    "vnpi": [
        ("fill", "Розмір, мм", "18"),
        ("fill", "Найближчий край, мм", "5"),
        ("pickv", "Патологічний клас", "2"),
        ("fill", "Вік, років", "52"),
    ],
    "gleason": [
        ("seg", "Первинний", "4"),
        ("seg", "Вторинний", "3"),
        ("fill", "Частка патерну 4, %", "60"),
        ("check", "Крибриформний патерн"),
        ("filln", "Довжина стовпчика, мм", 0, "14"),
        ("filln", "Довжина пухлини, мм", 0, "6"),
        ("pickn", "Первинний патерн", 0, "4"),
        ("pickn", "Вторинний патерн", 0, "3"),
        ("filln", "Довжина стовпчика, мм", 1, "12"),
        ("filln", "Довжина пухлини, мм", 1, "2"),
        ("pickn", "Первинний патерн", 1, "3"),
        ("pickn", "Вторинний патерн", 1, "3"),
        ("filln", "Довжина стовпчика, мм", 2, "15"),
    ],
    "fnclcc": [
        ("pickv", "Диференціювання", "2"),
        ("fill", "Мітози в 10 полях (1,7 мм²)", "12"),
        ("seg", "Некроз пухлини", "1 — < 50 %"),
    ],
    "iaslc": [
        ("fill", "Лепідний", "10"),
        ("fill", "Ацинарний", "70"),
        ("fill", "Мікропапілярний", "10"),
        ("fill", "Солідний", "10"),
    ],
    "isup-kidney": [("pickv", "Найвищий ступінь в одному полі великого збільшення", "3")],
    "fl": [
        ("filln", "Фолікул 1", 0, "20"),
        ("click", "Фолікул"),
        ("filln", "Фолікул 2", 0, "16"),
        ("fill", "Діаметр поля зору, мм", "0,5"),
    ],
    "gist": [("fill", "Розмір, см", "6"), ("fill", "Мітози на 5 мм²", "3")],
    "melanoma": [
        ("fill", "Товщина за Breslow, мм", "1,25"),
        ("check", "Виразкування"),
        ("fill", "Мітози на 1 мм²", "2"),
    ],
    "budding": [
        ("fill", "Бруньок у «гарячій точці» (одне поле)", "7"),
        ("fill", "Діаметр поля зору, мм", "0,5"),
        ("seg", "Ситуація", "pT1 (малігнізований поліп)"),
    ],
    "polyp": [("pickv", "Рівень Haggitt", "2"), ("check", "Лімфоваскулярна інвазія")],
    "rcb": [
        ("fill", "Розмір ложа 1, мм", "20"),
        ("fill", "Розмір ложа 2, мм", "15"),
        ("fill", "Клітинність пухлини в ложі, %", "30"),
        ("fill", "Частка in situ серед пухлини, %", "10"),
        ("fill", "Уражених лімфовузлів", "2"),
        ("fill", "Найбільший метастаз, мм", "4"),
    ],
    "miller-payne": [
        ("pickv", "Первинна пухлина (порівняно з біопсією до лікування)", "3"),
        ("pickv", "Лімфовузли", "C"),
    ],
    "trg": [("pickv", "Залишкова пухлина", "1")],
    "crs": [("pickv", "Відповідь у сальнику (ділянка найменшої регресії)", "2")],
    "olga": [
        ("segn", "Антральний відділ і кут", 0, "2 — помірна"),
        ("segn", "Тіло", 0, "1 — слабка"),
        ("segn", "Антральний відділ і кут", 1, "1 — слабка"),
        ("seg", "H. pylori", "1 — слабка"),
    ],
    "marsh": [
        ("fill", "Інтраепітеліальних лімфоцитів на 100 ентероцитів", "35"),
        ("check", "Гіперплазія крипт"),
        ("seg", "Атрофія ворсинок", "Часткова"),
    ],
    "eoe": [
        ("fill", "Еозинофілів у полі з найбільшою щільністю (пік)", "22"),
        ("fill", "Діаметр поля зору, мм", "0,55"),
    ],
    "liver": [
        ("seg", "Стеатоз", "2 — 34–66 %"),
        ("seg", "Лобулярне запалення (вогнищ на поле 20×)", "1 — < 2 вогнищ"),
        ("seg", "Балонна дистрофія", "1 — поодинокі"),
        ("pickv", "Фіброз (Kleiner)", "2"),
    ],
    "ibd": [("seg", "Гострий запальний інфільтрат (нейтрофіли)", "Легкий")],
    "kidney": [
        ("fill", "Клубочків усього", "20"),
        ("fill", "З мезангіальною гіперклітинністю", "12"),
        ("fill", "З ендокапілярною гіперклітинністю", "2"),
        ("fill", "Із сегментарним склерозом чи адгезією", "3"),
        ("fill", "З клітинними / фіброклітинними півмісяцями", "1"),
        ("fill", "Атрофія канальців / інтерстиційний фіброз, % кори", "30"),
    ],
    "marrow": [
        ("fill", "Вік, років", "60"),
        ("fill", "Клітинність, % (гемопоетична тканина від міжтрабекулярного простору)", "50"),
        ("pickv", "Фіброз (ретикулін)", "1"),
        ("fill", "Клітин гранулоцитарного ряду", "300"),
        ("fill", "Клітин еритроїдного ряду", "100"),
        ("fill", "Бластів", "10"),
        ("fill", "Усього клітин підраховано", "500"),
    ],
}


def control(page, label):
    """The input or select of a labelled field. The label text is the field's own caption
    (a hint under the field is not part of it), in MORPHEOS and here alike."""
    lit = f'"{label}"' if "'" in label else f"'{label}'"
    xp = (
        f"xpath=//*[self::label or self::div][span[normalize-space(.)={lit}]]"
        "//*[self::input or self::select]"
    )
    return page.locator(xp).first


def choose(page, field, label=None, value=None):
    """One of the options of a field: a select in MORPHEOS; here up to 4 options are buttons."""
    c = control(page, field)
    if c.get_attribute("type") != "radio":
        c.select_option(label=label) if label else c.select_option(value=value)
        return
    group = page.get_by_role("radiogroup", name=field, exact=True)
    has = page.get_by_text(label, exact=True) if label else page.locator(f'input[value="{value}"]')
    group.locator("label", has=has).click()


def run_steps(page, steps):
    for kind, *args in steps:
        if kind == "fill":
            control(page, args[0]).fill(args[1])
        elif kind == "pick":
            choose(page, args[0], label=args[1])
        elif kind == "seg":
            group = page.get_by_role("radiogroup", name=args[0], exact=True)
            group.locator("label", has=page.get_by_text(args[1], exact=True)).click()
        elif kind == "check":
            page.get_by_label(args[0], exact=True).check()
        elif kind == "pickv":
            choose(page, args[0], value=args[1])
        elif kind == "segn":
            group = page.get_by_role("radiogroup", name=args[0], exact=True).nth(args[1])
            group.locator("label", has=page.get_by_text(args[2], exact=True)).click()
        elif kind == "filln":
            page.get_by_label(args[0], exact=True).nth(args[1]).fill(args[2])
        elif kind == "pickn":
            page.get_by_label(args[0], exact=True).nth(args[1]).select_option(value=args[2])
        elif kind == "click":
            # The button text may start with an icon ("+ Фолікул" here, an svg in MORPHEOS).
            name = re.compile(rf"^\W*{re.escape(args[0])}$")
            page.get_by_role("button", name=name).click()
        elif kind == "keys":
            page.locator("body").click(position={"x": 1, "y": 1})
            for _ in range(args[1]):
                page.keyboard.press(args[0])
        else:
            raise ValueError(kind)


def microscope_row(page, row_mag="40"):
    """The 40× row of the microscope table: diameter, area, fields for 1 / 2 / 5 mm²."""
    rows = page.locator("table tbody tr")
    for i in range(rows.count()):
        r = rows.nth(i)
        if r.locator("input").first.input_value() == row_mag:
            cells = r.locator("td")
            return [cells.nth(j).inner_text().strip() for j in range(2, 7)]
    raise AssertionError("no 40× row")


# Where each app shows the results: wording for the report, verdicts, key-value lists.
SELECTORS = {
    "morpheos": {
        "text": ".tl-out p",
        "verdict": ".tl-verdict",
        "vt": "b",
        "vs": "span",
        "kv": "dl.kv > div",
    },
    "here": {
        "text": ".tools .out p",
        "verdict": ".tools .verdict",
        "vt": ".vt",
        "vs": ".vs",
        "kv": ".tools dl.kv > div",
    },
}


def _norm(t: str) -> str:
    return " ".join(t.split())


def capture(page, tool: str, app: str) -> dict:
    """The results of a tool screen, in the same shape for MORPHEOS and here."""
    if tool == "microscope":
        return {"row40": microscope_row(page)}
    sel = SELECTORS[app]
    verdicts = []
    for v in page.locator(sel["verdict"]).all():
        title = _norm(v.locator(sel["vt"]).first.inner_text())
        sub = v.locator(f":scope > {sel['vs']}")
        verdicts.append([title, _norm(sub.first.inner_text()) if sub.count() else ""])
    kv = [
        [_norm(d.locator("dt").inner_text()), _norm(d.locator("dd").inner_text())]
        for d in page.locator(sel["kv"]).all()
    ]
    texts = [_norm(t) for t in page.locator(sel["text"]).all_inner_texts()]
    return {"texts": texts, "verdicts": verdicts, "kv": kv}
