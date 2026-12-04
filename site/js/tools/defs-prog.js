// Ported from MORPHEOS apps/web/src/tools/defs-prog.ts (commit 5c275bb): types stripped by esbuild,
// code and Ukrainian wording unchanged. Do not edit by hand; re-port from MORPHEOS.
import { fieldArea } from "./calc.js";
import { f1, f2, lab, n, on } from "./engine.js";
const MIETTINEN = {
  stomach: [[["немає", 0], ["дуже низький", 1.9], ["низький", 3.6], ["помірний", 10]], [["немає (мало даних)", 0], ["помірний", 16], ["високий", 55], ["високий", 86]]],
  jejunum: [[["немає", 0], ["низький", 4.3], ["помірний", 24], ["високий", 52]], [["високий (мало даних)", 50], ["високий", 73], ["високий", 85], ["високий", 90]]],
  duodenum: [[["немає", 0], ["низький", 8.3], null, ["високий", 34]], [null, ["високий", 50], null, ["високий", 86]]],
  rectum: [[["немає", 0], ["низький", 8.5], null, ["високий", 57]], [["високий", 54], ["високий", 52], null, ["високий", 71]]]
};
const sizeBin = (cm) => cm <= 2 ? 0 : cm <= 5 ? 1 : cm <= 10 ? 2 : 3;
function gistMiettinen(site, cm, mit) {
  return MIETTINEN[site][mit > 5 ? 1 : 0][sizeBin(cm)];
}
function gistJoensuu(gastric, cm, mit, rupture) {
  if (rupture || cm > 10 || mit > 10 || cm > 5 && mit > 5) return "високий";
  if (!gastric && (cm > 2 && cm <= 5 && mit > 5 || cm > 5 && cm <= 10)) return "високий";
  if (gastric && cm > 2 && cm <= 5 && mit > 5 || cm <= 2 && mit > 5 || gastric && cm > 5 && cm <= 10) return "проміжний";
  if (cm <= 2) return "дуже низький";
  return "низький";
}
const GSITE = [["stomach", "Шлунок"], ["jejunum", "Порожня чи клубова кишка"], ["duodenum", "Дванадцятипала кишка"], ["rectum", "Пряма кишка"], ["other", "Інша (поза ШКТ)"]];
const GIST = {
  init: { site: "stomach" },
  blocks: [{ title: "Дані", fields: [
    { k: "site", t: "pick", label: "Локалізація", opts: GSITE },
    { k: "size", t: "num", label: "Розмір, см" },
    { k: "mit", t: "num", label: "Мітози на 5 мм²", hint: "Раніше — «на 50 полів зору»; кількість полів — «Поля зору ↔ мм²»." },
    { k: "rup", t: "check", label: "Розрив пухлини" }
  ] }],
  calc: (v) => {
    const cm = n(v.size);
    const m = n(v.mit);
    if (cm == null || m == null) return null;
    const j = gistJoensuu(v.site === "stomach", cm, m, on(v.rup));
    const mi = v.site !== "other" ? gistMiettinen(v.site, cm, m) : void 0;
    const tone = j === "високий" ? "bad" : j === "проміжний" ? "warn" : "pos";
    return {
      tone,
      title: `Ризик за NIH (Joensuu): ${j}`,
      sub: mi === void 0 ? "Для цієї локалізації таблиці Miettinen немає." : mi ? `Miettinen/AFIP: ${mi[0]} (прогресування ${f1(mi[1])} %).` : "Miettinen/AFIP: недостатньо даних для цієї групи.",
      text: `GIST (${lab(GSITE, v.site).toLowerCase()}), ${f1(cm)} см, ${m} мітозів на 5 мм²${on(v.rup) ? ", розрив пухлини" : ""}. Ризик прогресування: за модифікованими критеріями NIH — ${j}${mi ? `; за Miettinen/AFIP — ${mi[0]} (${f1(mi[1])} %)` : ""}.`
    };
  },
  manual: {
    purpose: "Ризик прогресування гастроінтестинальної стромальної пухлини після резекції.",
    method: [
      "Miettinen/AFIP (2006): за локалізацією, розміром (≤ 2, > 2–5, > 5–10, > 10 см) і мітозами (≤ 5 чи > 5 на 5 мм²) — частка хворих із прогресуванням.",
      "Модифіковані критерії NIH (Joensuu 2008): високий — розрив, > 10 см, > 10 мітозів, > 5 см і > 5 мітозів, не шлунок 2–5 см з > 5 мітозами чи 5–10 см; проміжний — шлунок 2–5 см з > 5 мітозами, ≤ 2 см з 6–10 мітозами, шлунок 5–10 см з ≤ 5; дуже низький — ≤ 2 см з ≤ 5; низький — 2–5 см з ≤ 5.",
      "Мітози — на 5 мм² (раніше 50 полів великого збільшення)."
    ],
    limits: ["Після неоад'ювантної терапії іматинібом не застосовують."],
    sources: ["Miettinen M, Lasota J. Gastrointestinal stromal tumors: pathology and prognosis at different sites. Semin Diagn Pathol. 2006;23:70–83.", "Joensuu H. Risk stratification of patients diagnosed with gastrointestinal stromal tumor. Hum Pathol. 2008;39:1411–1419."]
  }
};
const breslow01 = (mm) => Math.round(mm * 10 + 1e-9) / 10;
function melanomaPT(mm, ulcer) {
  const t = breslow01(mm);
  const ab = ulcer ? "b" : "a";
  if (t < 0.8) return ulcer ? "pT1b" : "pT1a";
  if (t <= 1) return "pT1b";
  if (t <= 2) return `pT2${ab}`;
  if (t <= 4) return `pT3${ab}`;
  return `pT4${ab}`;
}
const MELANOMA = {
  blocks: [{ title: "Дані", fields: [
    { k: "insitu", t: "check", label: "Меланома in situ (без інвазії)" },
    { k: "br", t: "num", label: "Товщина за Breslow, мм", when: (v) => !on(v.insitu) },
    { k: "ulc", t: "check", label: "Виразкування", when: (v) => !on(v.insitu) },
    { k: "mit", t: "num", label: "Мітози на 1 мм²", when: (v) => !on(v.insitu) }
  ] }],
  calc: (v) => {
    if (on(v.insitu)) return { tone: "pos", title: "pTis", sub: "Меланома in situ.", text: "Меланома in situ (pTis)." };
    const b = n(v.br);
    if (b == null) return null;
    const t = melanomaPT(b, on(v.ulc));
    const m = n(v.mit);
    return {
      tone: t.startsWith("pT1") ? "pos" : t.startsWith("pT2") ? "warn" : "bad",
      title: t,
      sub: `Breslow ${f1(breslow01(b))} мм${on(v.ulc) ? ", з виразкуванням" : ", без виразкування"}.`,
      text: `Товщина за Breslow ${f1(breslow01(b))} мм, виразкування ${on(v.ulc) ? "є" : "відсутнє"}${m != null ? `, мітотична активність ${m} на 1 мм²` : ""}; ${t} (AJCC 8).`
    };
  },
  manual: {
    purpose: "Категорія pT меланоми шкіри за AJCC 8.",
    method: ["Товщину за Breslow вимірюють від зернистого шару (чи основи виразки) до найглибшої інвазивної клітини й округлюють до 0,1 мм (0,75–0,84 → 0,8).", "pT1a — < 0,8 мм без виразкування; pT1b — < 0,8 мм з виразкуванням або 0,8–1,0 мм; pT2 — > 1,0–2,0; pT3 — > 2,0–4,0; pT4 — > 4,0 мм; a — без виразкування, b — з виразкуванням.", "Мітози на мм² (метод «гарячої точки») до T не входять, але їх вказують."],
    sources: ["Gershenwald JE et al. Melanoma staging: evidence-based changes in the AJCC 8th edition. CA Cancer J Clin. 2017;67:472–492."]
  }
};
function budding(count, diam) {
  const norm = Math.round(count * 0.785 / fieldArea(diam));
  return { norm, bd: norm <= 4 ? 1 : norm <= 9 ? 2 : 3 };
}
const BUDDING = {
  blocks: [{ title: "Підрахунок", fields: [
    { k: "c", t: "num", label: "Бруньок у «гарячій точці» (одне поле)" },
    { k: "diam", t: "diam", label: "Діаметр поля зору, мм", obj: 20, hint: "ITBCC: поле об'єктива 20×; стандарт — 0,785 мм²." },
    { k: "ctx", t: "pick", label: "Ситуація", opts: [["t1", "pT1 (малігнізований поліп)"], ["st2", "Стадія II"], ["oth", "Інше"]] }
  ] }],
  calc: (v) => {
    const c = n(v.c);
    const d = n(v.diam);
    if (c == null || !d || d <= 0) return null;
    const r = budding(c, d);
    const sig = v.ctx === "t1" ? r.bd > 1 ? "Bd2–Bd3 при pT1 — чинник ризику метастазів у лімфовузли." : "Bd1 — низький ризик за цим чинником." : v.ctx === "st2" ? r.bd === 3 ? "Bd3 при стадії II — несприятливий прогностичний чинник." : "Bd1–Bd2 — без додаткового несприятливого значення." : "";
    return {
      tone: r.bd === 1 ? "pos" : r.bd === 2 ? "warn" : "bad",
      title: `Bd${r.bd}`,
      sub: `${r.norm} бруньок на 0,785 мм² (нараховано ${c} у полі ${f2(fieldArea(d))} мм²). ${sig}`,
      text: `Брунькування пухлини (ITBCC 2016): Bd${r.bd} — ${r.norm} бруньок на 0,785 мм² («гаряча точка», поле 20×).`
    };
  },
  manual: {
    purpose: "Брунькування пухлини колоректального раку за ITBCC 2016.",
    method: ["Брунька — поодинока клітина чи кластер до 4 пухлинних клітин на фронті інвазії (H&E).", "Переглянути 10 полів на фронті інвазії, обрати «гарячу точку» й порахувати бруньки в одному полі об'єктива 20×.", "Нормалізація до 0,785 мм²: кількість × 0,785 / площа поля, округлено до цілого.", "Bd1 — 0–4, Bd2 — 5–9, Bd3 — ≥ 10."],
    scope: ["pT1 (малігнізовані поліпи) — Bd2–3 — чинник ризику метастазів.", "Стадія II — Bd3 — несприятливий прогноз."],
    sources: ["Lugli A et al. Recommendations for reporting tumor budding in colorectal cancer based on the ITBCC 2016. Mod Pathol. 2017;30:1299–1311."]
  }
};
const HAGGITT = [["0", "0 — карцинома in situ / інтрамукозна"], ["1", "1 — головка поліпа"], ["2", "2 — шийка"], ["3", "3 — ніжка"], ["4", "4 — підслизова під ніжкою"]];
const KIKUCHI = [["1", "sm1 — верхня третина підслизової"], ["2", "sm2 — середня третина"], ["3", "sm3 — нижня третина"]];
const POLYP = {
  init: { type: "ped" },
  blocks: [{ title: "Поліп", fields: [
    { k: "type", t: "pick", label: "Форма", opts: [["ped", "На ніжці"], ["ses", "Сидячий / плаский"]] },
    { k: "hag", t: "pick", label: "Рівень Haggitt", opts: HAGGITT, when: (v) => v.type === "ped" },
    { k: "kik", t: "pick", label: "Рівень Kikuchi", opts: KIKUCHI, when: (v) => v.type === "ses" },
    { k: "depth", t: "num", label: "Глибина підслизової інвазії, мкм (необов'язково)" },
    { k: "g3", t: "check", label: "Низькодиференційована карцинома (G3)" },
    { k: "lvi", t: "check", label: "Лімфоваскулярна інвазія" },
    { k: "bd", t: "check", label: "Брунькування Bd2–Bd3" },
    { k: "margin", t: "check", label: "Карцинома на краї чи < 1 мм від нього" }
  ] }],
  calc: (v) => {
    const lvl = v.type === "ped" ? v.hag : v.kik;
    if (!lvl) return null;
    const risks = [
      v.type === "ped" && v.hag === "4" ? "Haggitt 4" : "",
      v.type === "ses" && v.kik === "3" ? "Kikuchi sm3" : "",
      (n(v.depth) ?? 0) >= 1e3 ? `підслизова інвазія ${n(v.depth)} мкм (≥ 1000)` : "",
      on(v.g3) ? "низькодиференційована" : "",
      on(v.lvi) ? "лімфоваскулярна інвазія" : "",
      on(v.bd) ? "брунькування Bd2–3" : "",
      on(v.margin) ? "край < 1 мм" : ""
    ].filter(Boolean);
    if (v.type === "ped" && v.hag === "0") return { tone: "pos", title: "Без підслизової інвазії", sub: "Інтрамукозна карцинома / in situ.", text: "Карцинома в межах слизової (Haggitt 0), без інвазії в підслизову основу." };
    const level = v.type === "ped" ? `рівень Haggitt ${v.hag}` : `рівень Kikuchi sm${v.kik}`;
    return risks.length ? { tone: "bad", title: "Є ознаки високого ризику", sub: risks.join("; "), notes: ["Обговорити хірургічну резекцію з лімфодисекцією (мультидисциплінарно)."], text: `Аденокарцинома в поліпі (${v.type === "ped" ? "на ніжці" : "сидячий"}), ${level}. Ознаки високого ризику: ${risks.join(", ")}.` } : { tone: "pos", title: "Ознак високого ризику немає", sub: level, text: `Аденокарцинома в поліпі (${v.type === "ped" ? "на ніжці" : "сидячий"}), ${level}; низькодиференційованого компонента, лімфоваскулярної інвазії, брунькування Bd2–3 немає, край резекції ≥ 1 мм.` };
  },
  manual: {
    purpose: "Оцінка ризику малігнізованого колоректального поліпа (pT1) після поліпектомії.",
    method: [
      "Haggitt (поліп на ніжці): 0 — інтрамукозна; 1 — головка; 2 — шийка; 3 — ніжка; 4 — підслизова під ніжкою (як сидячий).",
      "Kikuchi (сидячий): sm1 / sm2 / sm3 — верхня / середня / нижня третина підслизової.",
      "Ознаки високого ризику метастазів у вузли: низькодиференційована карцинома, лімфоваскулярна інвазія, брунькування Bd2–3, край < 1 мм, глибока інвазія (Haggitt 4, sm3, ≥ 1000 мкм за JSCCR)."
    ],
    limits: ["Рівні Kikuchi на поліпектомічному матеріалі часто неоцінювані (немає м'язової пластинки) — тоді вимірюють глибину в мкм."],
    sources: ["Haggitt RC et al. Prognostic factors in colorectal carcinomas arising in adenomas. Gastroenterology. 1985;89:328–336.", "Kikuchi R et al. Management of early invasive colorectal cancer. Dis Colon Rectum. 1995;38:1286–1295.", "Hashiguchi Y et al. JSCCR guidelines 2019 for the treatment of colorectal cancer. Int J Clin Oncol. 2020;25:1–42."]
  }
};
export {
  BUDDING,
  GIST,
  MELANOMA,
  POLYP,
  breslow01,
  budding,
  gistJoensuu,
  gistMiettinen,
  melanomaPT
};
