// Ported from MORPHEOS apps/web/src/tools/defs-nonneo.ts (commit 5c275bb): types stripped by esbuild,
// code and Ukrainian wording unchanged. Do not edit by hand; re-port from MORPHEOS.
import { fieldArea } from "./calc.js";
import { f1, f2, lab, n, on } from "./engine.js";
const S03 = [["0", "0 — немає"], ["1", "1 — слабка"], ["2", "2 — помірна"], ["3", "3 — виражена"]];
const OLGA_M = [[0, 1, 2, 2], [1, 1, 2, 3], [2, 2, 3, 4], [3, 3, 4, 4]];
const olgaStage = (antrum, corpus) => OLGA_M[antrum][corpus];
const ROMAN = ["0", "I", "II", "III", "IV"];
const OLGA = {
  blocks: [
    { title: "Атрофія (OLGA)", fields: [
      { k: "aa", t: "pick", label: "Антральний відділ і кут", opts: S03 },
      { k: "ac", t: "pick", label: "Тіло", opts: S03 }
    ] },
    { title: "Кишкова метаплазія (OLGIM)", fields: [
      { k: "ia", t: "pick", label: "Антральний відділ і кут", opts: S03 },
      { k: "ic", t: "pick", label: "Тіло", opts: S03 }
    ] },
    { title: "Сіднейська система (необов'язково)", fields: [
      { k: "hp", t: "pick", label: "H. pylori", opts: S03 },
      { k: "neu", t: "pick", label: "Активність (нейтрофіли)", opts: S03 },
      { k: "mono", t: "pick", label: "Хронічне запалення", opts: S03 }
    ] }
  ],
  calc: (v) => {
    const a = v.aa && v.ac ? olgaStage(Number(v.aa), Number(v.ac)) : null;
    const i = v.ia && v.ic ? olgaStage(Number(v.ia), Number(v.ic)) : null;
    if (a == null && i == null) return null;
    const hi = Math.max(a ?? 0, i ?? 0) >= 3;
    const syd = [["hp", "H. pylori"], ["neu", "активність"], ["mono", "хронічне запалення"]].filter(([k]) => v[k]).map(([k, l]) => `${l} — ${lab(S03, v[k]).slice(4)}`);
    return {
      tone: hi ? "bad" : Math.max(a ?? 0, i ?? 0) >= 1 ? "warn" : "pos",
      title: [a != null ? `OLGA ${ROMAN[a]}` : "", i != null ? `OLGIM ${ROMAN[i]}` : ""].filter(Boolean).join(" · "),
      sub: hi ? "Стадія III–IV — високий ризик раку шлунка: ендоскопічний нагляд." : "Стадія 0–II — низький ризик.",
      text: `Хронічний гастрит${syd.length ? ` (Сіднейська система: ${syd.join(", ")})` : ""}.${a != null ? ` Атрофія: антральний відділ — ${v.aa}, тіло — ${v.ac}; стадія OLGA ${ROMAN[a]}.` : ""}${i != null ? ` Кишкова метаплазія: антральний відділ — ${v.ia}, тіло — ${v.ic}; стадія OLGIM ${ROMAN[i]}.` : ""}`
    };
  },
  manual: {
    purpose: "Стадія хронічного гастриту за атрофією (OLGA) і кишковою метаплазією (OLGIM) — ризик раку шлунка.",
    method: [
      "Біопсії за Сіднейським протоколом: антральний відділ (2) і кут (1), тіло (2).",
      "Атрофію (чи кишкову метаплазію) оцінюють 0–3 окремо для антрального відділу з кутом і для тіла.",
      "Стадія — за матрицею: антрум 0 / тіло 0–3 → 0, I, II, II; антрум 1 → I, I, II, III; антрум 2 → II, II, III, IV; антрум 3 → III, III, IV, IV.",
      "Стадії III–IV — високий ризик; рекомендовано ендоскопічний нагляд (MAPS II)."
    ],
    sources: ["Rugge M et al. Gastritis staging in clinical practice: the OLGA staging system. Gut. 2007;56:631–636.", "Capelle LG et al. The staging of gastritis with the OLGA system by using intestinal metaplasia as an accurate alternative for atrophic gastritis. Gastrointest Endosc. 2010;71:1150–1158.", "Dixon MF et al. Classification and grading of gastritis: the updated Sydney System. Am J Surg Pathol. 1996;20:1161–1181.", "Pimentel-Nunes P et al. MAPS II. Endoscopy. 2019;51:365–388."]
  }
};
const VA = [["0", "Немає"], ["a", "Часткова"], ["b", "Субтотальна"], ["c", "Тотальна"]];
function marsh(iel, crypt, atrophy) {
  const up = iel > 25;
  if (atrophy !== "0") return `3${atrophy}`;
  if (crypt) return up ? "2" : "0";
  return up ? "1" : "0";
}
const MARSH = {
  init: { va: "0" },
  blocks: [{ title: "Ознаки", fields: [
    { k: "iel", t: "num", label: "Інтраепітеліальних лімфоцитів на 100 ентероцитів", hint: "Рахуйте в інструменті «Лічильник клітин» (набір «Інтраепітеліальні лімфоцити»)." },
    { k: "crypt", t: "check", label: "Гіперплазія крипт" },
    { k: "va", t: "pick", label: "Атрофія ворсинок", opts: VA }
  ] }],
  calc: (v) => {
    const iel = n(v.iel);
    if (iel == null) return null;
    const m = marsh(iel, on(v.crypt), v.va || "0");
    const corazza = m === "0" ? "—" : m === "1" || m === "2" ? "A" : m === "3c" ? "B2" : "B1";
    return {
      tone: m === "0" ? "pos" : m.startsWith("3") ? "bad" : "warn",
      title: `Marsh–Oberhuber ${m}`,
      sub: `Corazza: ${corazza}`,
      warn: m.startsWith("3") && iel <= 25 ? ["Атрофія без підвищення ІЕЛ — розгляньте інші причини (не целіакія)."] : void 0,
      text: `Інтраепітеліальних лімфоцитів ${f1(iel)} на 100 ентероцитів${iel > 25 ? " (підвищено)" : ""}, гіперплазія крипт ${on(v.crypt) ? "є" : "відсутня"}, атрофія ворсинок — ${lab(VA, v.va || "0").toLowerCase()}: тип ${m} за Marsh–Oberhuber${corazza !== "—" ? ` (Corazza ${corazza})` : ""}.`
    };
  },
  manual: {
    purpose: "Тип ураження слизової тонкої кишки при целіакії за Marsh–Oberhuber і Corazza.",
    method: ["0 — норма; 1 — ІЕЛ > 25 на 100 ентероцитів, архітектоніка збережена; 2 — + гіперплазія крипт; 3a / 3b / 3c — + часткова / субтотальна / тотальна атрофія ворсинок.", "Corazza: A — тип 1–2; B1 — 3a–3b; B2 — 3c.", "ІЕЛ рахують на верхівках ворсинок; поріг > 25 на 100 ентероцитів (первинно в Oberhuber — > 40)."],
    limits: ["Морфологія неспецифічна: діагноз — разом із серологією.", "Потрібні правильно орієнтовані біопсії (≥ 4 з дистальної дванадцятипалої і ≥ 1 з цибулини)."],
    sources: ["Oberhuber G et al. The histopathology of coeliac disease: time for a standardized report scheme for pathologists. Eur J Gastroenterol Hepatol. 1999;11:1185–1194.", "Corazza GR, Villanacci V. Coeliac disease. J Clin Pathol. 2005;58:573–574."]
  }
};
const EOE = {
  blocks: [{ title: "Підрахунок", fields: [
    { k: "c", t: "num", label: "Еозинофілів у полі з найбільшою щільністю (пік)" },
    { k: "diam", t: "diam", label: "Діаметр поля зору, мм", obj: 40 }
  ] }],
  calc: (v) => {
    const c = n(v.c);
    const d = n(v.diam);
    if (c == null) return null;
    const dens = d && d > 0 ? c / fieldArea(d) : null;
    const pos = c >= 15 || dens != null && dens >= 60;
    return {
      tone: pos ? "bad" : "pos",
      title: pos ? "Відповідає критерію ЕоЕ" : "Нижче за поріг",
      sub: `${c} еозинофілів у полі${dens != null ? ` — ${f1(dens)} на 1 мм²` : ""}. Поріг: ≥ 15 на поле (≈ 60 на 1 мм²).`,
      warn: dens != null && c >= 15 !== dens >= 60 ? ["Підрахунок на поле й на мм² дають різний висновок — поле вашого мікроскопа відрізняється від стандартного (~ 0,24–0,3 мм²); орієнтуйтеся на мм²."] : void 0,
      text: `Пікова кількість еозинофілів в епітелії стравоходу: ${c} у полі зору великого збільшення${dens != null ? ` (${f1(dens)} на 1 мм², поле ${f2(fieldArea(d))} мм²)` : ""} — ${pos ? "відповідає" : "не відповідає"} гістологічному критерію еозинофільного езофагіту (≥ 15 на поле).`
    };
  },
  manual: {
    purpose: "Перевірка гістологічного критерію еозинофільного езофагіту з урахуванням площі поля.",
    method: ["Еозинофіли рахують в епітелії в полі з найбільшою щільністю (пік).", "Критерій — ≥ 15 еозинофілів у полі великого збільшення; через різну площу полів запропоновано еквівалент ≈ 60 на 1 мм².", "Біопсії — щонайменше 6 з різних рівнів стравоходу."],
    limits: ["Діагноз ЕоЕ — клініко-морфологічний: симптоми дисфагії й виключення інших причин еозинофілії.", "Допоміжні ознаки (EoE-HSS): мікроабсцеси, базальна гіперплазія, розширені міжклітинні простори, фіброз власної пластинки."],
    sources: ["Dellon ES et al. Updated international consensus diagnostic criteria for eosinophilic esophagitis: proceedings of the AGREE conference. Gastroenterology. 2018;155:1022–1033.", "Collins MH et al. Newly developed and validated eosinophilic esophagitis histology scoring system. Dis Esophagus. 2017;30:1–8."]
  }
};
const NAS_S = [["0", "0 — < 5 %"], ["1", "1 — 5–33 %"], ["2", "2 — 34–66 %"], ["3", "3 — > 66 %"]];
const NAS_L = [["0", "0 — немає"], ["1", "1 — < 2 вогнищ"], ["2", "2 — 2–4 вогнища"], ["3", "3 — > 4 вогнищ"]];
const NAS_B = [["0", "0 — немає"], ["1", "1 — поодинокі"], ["2", "2 — багато"]];
const KLEINER = [["0", "0 — немає"], ["1a", "1a — легкий перисинусоїдальний, зона 3"], ["1b", "1b — помірний перисинусоїдальний, зона 3"], ["1c", "1c — лише портальний / перипортальний"], ["2", "2 — зона 3 + портальний / перипортальний"], ["3", "3 — мостоподібний"], ["4", "4 — цироз"]];
const MV_PMN = [["0", "0 — немає"], ["1", "1 — легкий"], ["2", "2 — помірний"], ["3", "3 — виражений"]];
const MV_LN = [["0", "0 — немає чи легкий"], ["1", "1 — помірний"], ["2", "2 — виражений"]];
const MV_F = [["0", "F0 — немає"], ["1", "F1 — портальний без септ"], ["2", "F2 — портальний з поодинокими септами"], ["3", "F3 — численні септи без цирозу"], ["4", "F4 — цироз"]];
const MV_A = [[0, 1, 2], [1, 1, 2], [2, 2, 3], [3, 3, 3]];
const metavirA = (pmn, ln) => MV_A[pmn][ln];
const IS_IF = [["0", "0 — немає"], ["1", "1 — легкий, вогнищевий, кілька трактів"], ["2", "2 — легкий / помірний, вогнищевий, більшість трактів"], ["3", "3 — помірний, суцільний < 50 % трактів"], ["4", "4 — виражений, суцільний > 50 %"]];
const IS_CN = [["0", "0 — немає"], ["1", "1 — вогнищевий зливний"], ["2", "2 — зона 3 у частині ділянок"], ["3", "3 — зона 3 у більшості ділянок"], ["4", "4 — зона 3 + поодинокі порто-центральні містки"], ["5", "5 — зона 3 + численні порто-центральні містки"], ["6", "6 — панацинарний / мультиацинарний"]];
const IS_FL = [["0", "0 — немає"], ["1", "1 — ≤ 1 вогнища на поле 10×"], ["2", "2 — 2–4"], ["3", "3 — 5–10"], ["4", "4 — > 10"]];
const IS_PI = [["0", "0 — немає"], ["1", "1 — легке, частина чи всі тракти"], ["2", "2 — помірне, частина чи всі"], ["3", "3 — помірне / виражене, усі тракти"], ["4", "4 — виражене, усі тракти"]];
const IS_F = [["0", "0 — немає"], ["1", "1 — розширення частини трактів ± короткі септи"], ["2", "2 — більшості трактів ± короткі септи"], ["3", "3 — + поодинокі порто-портальні містки"], ["4", "4 — виражені порто-портальні й порто-центральні містки"], ["5", "5 — + поодинокі вузли (неповний цироз)"], ["6", "6 — цироз"]];
const isSys = (s) => (v) => (v.sys || "nas") === s;
const LIVER = {
  init: { sys: "nas" },
  blocks: [{ title: "Оцінка", fields: [
    { k: "sys", t: "pick", label: "Система", opts: [["nas", "NAS + Kleiner (МАЖХП)"], ["metavir", "METAVIR"], ["ishak", "Ishak (mHAI)"]] },
    { k: "s", t: "pick", label: "Стеатоз", opts: NAS_S, when: isSys("nas") },
    { k: "l", t: "pick", label: "Лобулярне запалення (вогнищ на поле 20×)", opts: NAS_L, when: isSys("nas") },
    { k: "b", t: "pick", label: "Балонна дистрофія", opts: NAS_B, when: isSys("nas") },
    { k: "kf", t: "pick", label: "Фіброз (Kleiner)", opts: KLEINER, when: isSys("nas") },
    { k: "pmn", t: "pick", label: "Інтерфейсний гепатит", opts: MV_PMN, when: isSys("metavir") },
    { k: "ln", t: "pick", label: "Лобулярний некроз", opts: MV_LN, when: isSys("metavir") },
    { k: "mf", t: "pick", label: "Фіброз", opts: MV_F, when: isSys("metavir") },
    { k: "ia", t: "pick", label: "A. Інтерфейсний гепатит", opts: IS_IF, when: isSys("ishak") },
    { k: "ib", t: "pick", label: "B. Зливний некроз", opts: IS_CN, when: isSys("ishak") },
    { k: "ic", t: "pick", label: "C. Вогнищевий некроз, апоптоз, запалення", opts: IS_FL, when: isSys("ishak") },
    { k: "id", t: "pick", label: "D. Портальне запалення", opts: IS_PI, when: isSys("ishak") },
    { k: "if", t: "pick", label: "Фіброз (стадія)", opts: IS_F, when: isSys("ishak") }
  ] }],
  calc: (v) => {
    const sys = v.sys || "nas";
    if (sys === "nas") {
      if (!v.s || !v.l || !v.b) return null;
      const nas = Number(v.s) + Number(v.l) + Number(v.b);
      return {
        tone: nas >= 5 ? "bad" : nas >= 3 ? "warn" : "pos",
        title: `NAS ${nas}${v.kf ? ` · F${v.kf}` : ""}`,
        sub: `Стеатоз ${v.s} + запалення ${v.l} + балонна дистрофія ${v.b}.`,
        notes: ["NAS — показник активності, не діагностичний критерій стеатогепатиту: діагноз МАСГ (NASH) — за патерном (стеатоз + запалення + балонна дистрофія)."],
        text: `Шкала активності NAS: ${nas} (стеатоз — ${v.s}, лобулярне запалення — ${v.l}, балонна дистрофія — ${v.b})${v.kf ? `; стадія фіброзу за Kleiner — ${v.kf} (${lab(KLEINER, v.kf).replace(/^\S+ — /, "")})` : ""}.`
      };
    }
    if (sys === "metavir") {
      if (!v.pmn || !v.ln) return null;
      const a = metavirA(Number(v.pmn), Number(v.ln));
      return {
        tone: a >= 2 ? "bad" : a === 1 ? "warn" : "pos",
        title: `A${a}${v.mf ? ` F${v.mf}` : ""}`,
        sub: `Інтерфейсний гепатит ${v.pmn}, лобулярний некроз ${v.ln}.`,
        text: `METAVIR: активність A${a}${v.mf ? `, фіброз F${v.mf} (${lab(MV_F, v.mf).replace(/^\S+ — /, "")})` : ""}.`
      };
    }
    if (!v.ia || !v.ib || !v.ic || !v.id) return null;
    const hai = Number(v.ia) + Number(v.ib) + Number(v.ic) + Number(v.id);
    return {
      tone: hai >= 9 ? "bad" : hai >= 4 ? "warn" : "pos",
      title: `HAI ${hai}/18${v.if ? ` · стадія ${v.if}/6` : ""}`,
      sub: `A ${v.ia} + B ${v.ib} + C ${v.ic} + D ${v.id}`,
      text: `Модифікований індекс гістологічної активності (Ishak): ${hai} з 18 (A — ${v.ia}, B — ${v.ib}, C — ${v.ic}, D — ${v.id})${v.if ? `; стадія фіброзу ${v.if} з 6` : ""}.`
    };
  },
  manual: {
    purpose: "Напівкількісна оцінка біопсії печінки: NAS + фіброз за Kleiner (стеатотична хвороба), METAVIR і Ishak (хронічні гепатити).",
    method: [
      "NAS (Kleiner 2005): стеатоз 0–3 (< 5, 5–33, 34–66, > 66 %), лобулярне запалення 0–3 (0, < 2, 2–4, > 4 вогнищ на поле 20×), балонна дистрофія 0–2; сума 0–8. Фіброз 0, 1a, 1b, 1c, 2, 3, 4.",
      "METAVIR: активність A0–A3 за алгоритмом інтерфейсного (0–3) і лобулярного (0–2) некрозу; фіброз F0–F4.",
      "Ishak: A — інтерфейсний гепатит 0–4, B — зливний некроз 0–6, C — вогнищевий некроз 0–4, D — портальне запалення 0–4; HAI 0–18; фіброз 0–6."
    ],
    limits: ["Адекватна біопсія: ≥ 15–20 мм, ≥ 10–11 портальних трактів.", "Шкали не взаємозамінні; для трансплантата — Banff (RAI)."],
    sources: ["Kleiner DE et al. Design and validation of a histological scoring system for nonalcoholic fatty liver disease. Hepatology. 2005;41:1313–1321.", "Bedossa P, Poynard T. An algorithm for the grading of activity in chronic hepatitis C. Hepatology. 1996;24:289–293.", "Ishak K et al. Histological grading and staging of chronic hepatitis. J Hepatol. 1995;22:696–699."]
  }
};
const NANCY_AC = [["0", "Немає"], ["1", "Легкий"], ["2", "Помірний чи виражений"]];
const NANCY_CH = [["0", "Немає чи легкий"], ["1", "Помірний чи виражений"]];
function nancy(ulcer, acute, chronic) {
  if (ulcer) return 4;
  if (acute === 2) return 3;
  if (acute === 1) return 2;
  return chronic === 1 ? 1 : 0;
}
const GEBOES = [
  ["g5", "5. Ерозія чи виразка", [["0", "5.0 — немає"], ["1", "5.1 — відновлюваний епітелій + запалення поруч"], ["2", "5.2 — ймовірна ерозія"], ["3", "5.3 — безсумнівна ерозія"], ["4", "5.4 — виразка чи грануляційна тканина"]]],
  ["g4", "4. Руйнування крипт", [["0", "4.0 — немає"], ["1", "4.1 — ймовірне"], ["2", "4.2 — ймовірне, виражена атенуація"], ["3", "4.3 — безсумнівне"]]],
  ["g3", "3. Нейтрофіли в епітелії", [["0", "3.0 — немає"], ["1", "3.1 — < 5 % крипт"], ["2", "3.2 — < 50 % крипт"], ["3", "3.3 — > 50 % крипт"]]],
  ["g2b", "2B. Нейтрофіли у власній пластинці", [["0", "2B.0 — немає"], ["1", "2B.1 — легке збільшення"], ["2", "2B.2 — помірне"], ["3", "2B.3 — виражене"]]],
  ["g2a", "2A. Еозинофіли у власній пластинці", [["0", "2A.0 — немає"], ["1", "2A.1 — легке збільшення"], ["2", "2A.2 — помірне"], ["3", "2A.3 — виражене"]]],
  ["g1", "1. Хронічне запалення", [["0", "1.0 — немає"], ["1", "1.1 — легке"], ["2", "1.2 — помірне"], ["3", "1.3 — виражене"]]],
  ["g0", "0. Структурні зміни", [["0", "0.0 — немає"], ["1", "0.1 — легкі"], ["2", "0.2 — легкі дифузні чи мультифокальні"], ["3", "0.3 — виражені"]]]
];
function geboes(v) {
  for (const [k, , opts] of GEBOES) {
    const x = v[k];
    if (x && x !== "0") return lab(opts, x).split(" — ")[0];
  }
  return GEBOES.every(([k]) => v[k]) ? "0.0" : null;
}
const IBD = {
  init: { sys: "nancy" },
  blocks: [{ title: "Оцінка", fields: [
    { k: "sys", t: "pick", label: "Шкала", opts: [["nancy", "Nancy"], ["geboes", "Geboes"]] },
    { k: "ulc", t: "check", label: "Виразка", when: (v) => v.sys !== "geboes" },
    { k: "ac", t: "pick", label: "Гострий запальний інфільтрат (нейтрофіли)", opts: NANCY_AC, when: (v) => v.sys !== "geboes" && !on(v.ulc) },
    { k: "ch", t: "pick", label: "Хронічний запальний інфільтрат", opts: NANCY_CH, when: (v) => v.sys !== "geboes" && !on(v.ulc) && v.ac === "0" },
    ...GEBOES.map(([k, l, opts]) => ({ k, t: "pick", label: l, opts, when: (v) => v.sys === "geboes" }))
  ] }],
  calc: (v) => {
    if (v.sys === "geboes") {
      const g = geboes(v);
      if (!g) return null;
      const tone = /^[345]/.test(g) ? "bad" : g.startsWith("2B") ? "warn" : "pos";
      return {
        tone,
        title: `Geboes ${g}`,
        sub: "Підсумок — найвищий ступінь з його підступенем.",
        notes: ["Гістологічна ремісія частіше визначається як Geboes < 2B.1 (без нейтрофілів у власній пластинці й епітелії); перевірте визначення, прийняте клініцистами."],
        text: `Гістологічна активність виразкового коліту за шкалою Geboes: ${g}.`
      };
    }
    if (!on(v.ulc) && !v.ac) return null;
    if (!on(v.ulc) && v.ac === "0" && !v.ch) return null;
    const x = nancy(on(v.ulc), Number(v.ac || 0), Number(v.ch || 0));
    const word = ["ремісія", "ремісія (хронічне запалення)", "легка активність", "помірна активність", "виражена активність"][x];
    return {
      tone: x <= 1 ? "pos" : x === 2 ? "warn" : "bad",
      title: `Nancy ${x}`,
      sub: `Гістологічна ${word}.`,
      text: `Гістологічна активність виразкового коліту за індексом Nancy: ${x} (${word}).`
    };
  },
  manual: {
    purpose: "Гістологічна активність виразкового коліту — індекс Nancy і шкала Geboes.",
    method: [
      "Nancy: виразка — 4; без виразки: гострий інфільтрат помірний чи виражений — 3, легкий — 2; без гострого: хронічний помірний чи виражений — 1, немає чи легкий — 0. Гістологічна ремісія — Nancy 0–1.",
      "Geboes: ступені 0 (структурні зміни), 1 (хронічне запалення), 2A (еозинофіли), 2B (нейтрофіли у власній пластинці), 3 (нейтрофіли в епітелії), 4 (руйнування крипт), 5 (ерозії, виразки); підсумок — найвищий ступінь з підступенем."
    ],
    sources: ["Marchal-Bressenot A et al. Development and validation of the Nancy histological index for UC. Gut. 2017;66:43–49.", "Geboes K et al. A reproducible grading scale for histological assessment of inflammation in ulcerative colitis. Gut. 2000;47:404–409.", "Magro F et al. ECCO position on harmonisation of Crohn's disease and ulcerative colitis histopathology. J Crohns Colitis. 2020;14:1503–1511."]
  }
};
function mestc(glom, m, e, s, cr, ifta) {
  const M = m / glom > 0.5 ? 1 : 0;
  const E = e > 0 ? 1 : 0;
  const S = s > 0 ? 1 : 0;
  const T = ifta <= 25 ? 0 : ifta <= 50 ? 1 : 2;
  const C = cr === 0 ? 0 : cr / glom < 0.25 ? 1 : 2;
  return { M, E, S, T, C };
}
const NIH = (l) => [["0", `${l}: 0 — немає`], ["1", `${l}: 1 — < 25 %`], ["2", `${l}: 2 — 25–50 %`], ["3", `${l}: 3 — > 50 %`]];
const NIH_A = [["a1", "Ендокапілярна гіперклітинність", 1], ["a2", "Нейтрофіли / каріорексис", 1], ["a3", "Фібриноїдний некроз", 2], ["a4", "Гіалінові депозити (wire loops, тромби)", 1], ["a5", "Клітинні / фіброклітинні півмісяці", 2], ["a6", "Інтерстиційне запалення", 1]];
const NIH_C = [["c1", "Глобальний гломерулосклероз"], ["c2", "Фіброзні півмісяці"], ["c3", "Атрофія канальців"], ["c4", "Інтерстиційний фіброз"]];
const KIDNEY = {
  init: { sys: "mest" },
  blocks: [{ title: "Оцінка", fields: [
    { k: "sys", t: "pick", label: "Шкала", opts: [["mest", "Oxford MEST-C (IgA-нефропатія)"], ["nih", "Індекси NIH (вовчаковий нефрит)"]] },
    ...[["g", "Клубочків усього"], ["m", "З мезангіальною гіперклітинністю"], ["e", "З ендокапілярною гіперклітинністю"], ["s", "Із сегментарним склерозом чи адгезією"], ["cr", "З клітинними / фіброклітинними півмісяцями"], ["t", "Атрофія канальців / інтерстиційний фіброз, % кори"]].map(([k, label]) => ({ k, t: "num", label, when: (v) => (v.sys || "mest") === "mest" })),
    ...NIH_A.map(([k, l, w]) => ({ k, t: "pick", label: `${l}${w > 1 ? " (× 2)" : ""}`, opts: NIH("частка клубочків"), when: (v) => v.sys === "nih" })),
    ...NIH_C.map(([k, l]) => ({ k, t: "pick", label: l, opts: NIH(k === "c3" || k === "c4" ? "частка кори" : "частка клубочків"), when: (v) => v.sys === "nih" }))
  ] }],
  calc: (v) => {
    if (v.sys === "nih") {
      if (NIH_A.some(([k]) => !v[k]) || NIH_C.some(([k]) => !v[k])) return null;
      const ai = NIH_A.reduce((a, [k, , w]) => a + Number(v[k]) * w, 0);
      const ci = NIH_C.reduce((a, [k]) => a + Number(v[k]), 0);
      return {
        tone: ci >= 4 ? "bad" : ai >= 12 ? "warn" : "info",
        title: `Активність ${ai}/24 · хронічність ${ci}/12`,
        sub: "Модифіковані індекси NIH (ISN/RPS 2018).",
        text: `Вовчаковий нефрит: індекс активності ${ai} з 24, індекс хронічності ${ci} з 12 (модифіковані індекси NIH).`
      };
    }
    const g = n(v.g);
    const t = n(v.t);
    if (!g || t == null) return null;
    const r = mestc(g, n(v.m) ?? 0, n(v.e) ?? 0, n(v.s) ?? 0, n(v.cr) ?? 0, t);
    const code = `M${r.M} E${r.E} S${r.S} T${r.T} C${r.C}`;
    return {
      tone: r.T >= 1 || r.C >= 1 ? "bad" : r.E || r.S ? "warn" : "pos",
      title: code,
      sub: "Oxford MEST-C (2016).",
      warn: g < 8 ? [`Клубочків ${g} — менше 8, біоптат може бути неадекватним для класифікації.`] : void 0,
      text: `IgA-нефропатія, Оксфордська класифікація: ${code} (клубочків — ${g}; мезангіальна гіперклітинність у ${n(v.m) ?? 0}, ендокапілярна — у ${n(v.e) ?? 0}, сегментарний склероз — у ${n(v.s) ?? 0}, півмісяці — у ${n(v.cr) ?? 0}; атрофія канальців / інтерстиційний фіброз ${f1(t)} % кори).`
    };
  },
  manual: {
    purpose: "Оксфордська класифікація IgA-нефропатії (MEST-C) і модифіковані індекси активності й хронічності NIH для вовчакового нефриту.",
    method: [
      "M1 — мезангіальна гіперклітинність у > 50 % клубочків; E1 — ендокапілярна гіперклітинність у будь-якому клубочку; S1 — сегментарний склероз чи адгезія; T0 / T1 / T2 — атрофія канальців і інтерстиційний фіброз ≤ 25 / 26–50 / > 50 % кори; C0 — без півмісяців, C1 — у < 25 % клубочків, C2 — ≥ 25 %.",
      "NIH (ISN/RPS 2018): активність — 6 ознак по 0–3, фібриноїдний некроз і клітинні півмісяці × 2 (0–24); хронічність — 4 ознаки по 0–3 (0–12). 0 — немає, 1 — < 25 %, 2 — 25–50 %, 3 — > 50 % клубочків (кори)."
    ],
    limits: ["MEST-C: адекватний біоптат — ≥ 8 клубочків.", "Клас ISN/RPS (I–VI) і Banff для трансплантата цей інструмент не визначає."],
    sources: ["Trimarchi H et al. Oxford Classification of IgA nephropathy 2016: an update from the IgA Nephropathy Classification Working Group. Kidney Int. 2017;91:1014–1021.", "Bajema IM et al. Revision of the ISN/RPS classification for lupus nephritis: clarification of definitions, and modified NIH activity and chronicity indices. Kidney Int. 2018;93:789–796."]
  }
};
const MF = [["0", "MF-0 — поодинокі лінійні волокна без перетинів"], ["1", "MF-1 — пухка сітка з перетинами, особливо периваскулярно"], ["2", "MF-2 — дифузне густе збільшення, вогнищево колагенові пучки чи остеосклероз"], ["3", "MF-3 — дифузне густе збільшення з грубими колагеновими пучками, зазвичай остеосклероз"]];
const expectedCellularity = (age) => Math.max(0, Math.min(100, 100 - age));
const MARROW = {
  blocks: [
    { title: "Трепанобіоптат", fields: [
      { k: "age", t: "num", label: "Вік, років" },
      { k: "cell", t: "num", label: "Клітинність, % (гемопоетична тканина від міжтрабекулярного простору)" },
      { k: "mf", t: "pick", label: "Фіброз (ретикулін)", opts: MF }
    ] },
    { title: "Мієлограма (необов'язково)", fields: [
      { k: "my", t: "num", label: "Клітин гранулоцитарного ряду" },
      { k: "er", t: "num", label: "Клітин еритроїдного ряду" },
      { k: "bl", t: "num", label: "Бластів" },
      { k: "tot", t: "num", label: "Усього клітин підраховано" }
    ] }
  ],
  calc: (v) => {
    const age = n(v.age);
    const c = n(v.cell);
    const my = n(v.my);
    const er = n(v.er);
    const bl = n(v.bl);
    const tot = n(v.tot);
    const kv = [];
    const parts = [];
    let title = "";
    let tone = "info";
    let sub = "";
    if (age != null && c != null) {
      const exp = expectedCellularity(age);
      const st = c < exp - 10 ? "гіпоклітинний" : c > exp + 10 ? "гіперклітинний" : "нормоклітинний";
      title = `${st[0].toUpperCase()}${st.slice(1)} кістковий мозок`;
      tone = st === "нормоклітинний" ? "pos" : "warn";
      sub = `Клітинність ${f1(c)} % при очікуваній ≈ ${exp} % (± 10) для ${age} р.`;
      kv.push(["Очікувана клітинність", `${exp} ± 10 %`]);
      parts.push(`Клітинність ${f1(c)} % (очікувана для віку ≈ ${exp} %) — ${st}`);
    }
    if (my != null && er) {
      kv.push(["Співвідношення M:E", `${f2(my / er)} : 1`]);
      parts.push(`співвідношення M:E ${f2(my / er)} : 1`);
    }
    if (bl != null && tot) {
      const b = bl / tot * 100;
      kv.push(["Бласти", `${f1(b)} %`]);
      parts.push(`бласти ${f1(b)} % (${bl} з ${tot})`);
      if (b >= 20) {
        tone = "bad";
        title ||= "Бласти ≥ 20 %";
        sub += " Бласти ≥ 20 % — критерій гострого мієлоїдного лейкозу.";
      } else if (b >= 5) {
        tone = "warn";
        sub += " Бласти 5–19 % — підвищено (МДС з надлишком бластів за наявності дисплазії).";
      }
    }
    if (v.mf) {
      kv.push(["Фіброз", `MF-${v.mf}`]);
      parts.push(`фіброз MF-${v.mf}`);
      if (Number(v.mf) >= 2) tone = "bad";
    }
    if (!parts.length) return null;
    return { tone, title: title || (v.mf ? `MF-${v.mf}` : "Мієлограма"), sub: sub.trim() || void 0, kv, text: `Кістковий мозок: ${parts.join("; ")}.` };
  },
  manual: {
    purpose: "Допоміжні розрахунки для кісткового мозку: клітинність відносно віку, співвідношення M:E, частка бластів, ступінь фіброзу.",
    method: [
      "Очікувана клітинність ≈ 100 − вік (%), допустиме відхилення ± 10 %.",
      "M:E — клітини гранулоцитарного ряду до еритроїдних; у дорослих зазвичай близько 2–4 : 1.",
      "Бласти — від усіх ядерних клітин, підрахунок 500 клітин аспірату (ICSH). ≥ 20 % — критерій ГМЛ (WHO 2022 знижує поріг для ГМЛ з визначальними генетичними змінами).",
      "Фіброз — за ретикуліном, MF-0–MF-3 (європейський консенсус 2005, WHO)."
    ],
    limits: ["Клітинність оцінюють на адекватному трепанобіоптаті (≥ 1,5 см, без підкіркової зони)."],
    sources: ["Thiele J et al. European consensus on grading bone marrow fibrosis and assessment of cellularity. Haematologica. 2005;90:1128–1132.", "Lee SH et al. ICSH guidelines for the standardization of bone marrow specimens and reports. Int J Lab Hematol. 2008;30:349–364.", "Khoury JD et al. The 5th edition of the WHO Classification of Haematolymphoid Tumours: Myeloid and Histiocytic/Dendritic Neoplasms. Leukemia. 2022;36:1703–1719."]
  }
};
export {
  EOE,
  IBD,
  KIDNEY,
  LIVER,
  MARROW,
  MARSH,
  OLGA,
  expectedCellularity,
  geboes,
  marsh,
  mestc,
  metavirA,
  nancy,
  olgaStage
};
