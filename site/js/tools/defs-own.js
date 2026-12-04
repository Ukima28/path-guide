// Path Guide's own tools (not in MORPHEOS), user decision 2026-12-04. Source of truth:
// docs/plans/step-14-own-tools.md (rules and sources); written by hand, same Def format as the
// ported MORPHEOS tools (blocks of fields, calc, manual), rendered by score-tool.js.
// Pure functions (adrenal, phyllodes, uterineSmt, meningioma, breastLn) are tested directly in
// tests/js/own.test.mjs.
import { fmtN } from "./calc.js";
import { lab, n, on } from "./engine.js";

const N = (x) => fmtN(x, 2);
const join = (xs) => xs.join(", ");

/* ---------- Кора наднирника (Mete et al. 2022, WHO 2022) ---------- */

export const ADRENAL_SYS = [
  ["weiss", "Weiss"],
  ["mweiss", "Модифікований Weiss"],
  ["lwb", "Lin–Weiss–Bisceglia (онкоцитарні)"],
  ["wieneke", "Wieneke (діти)"],
  ["reticulin", "Ретикулінова схема"],
  ["helsinki", "Helsinki"],
];
const A_LBL = {
  grade: "високий ядерний ступінь (Fuhrman III–IV)",
  mit5: "мітози > 5 на 10 мм²",
  atyp: "атипові мітози",
  nec: "некроз",
  diff: "дифузна архітектура > 30 % об'єму пухлини",
  clear: "світлі клітини ≤ 25 % об'єму пухлини",
  cap: "інвазія капсули",
  ven: "венозна інвазія",
  sin: "синусоїдальна (лімфатична) інвазія",
  big: "розмір > 10 см і/або маса > 200 г",
  w400: "маса пухлини > 400 г",
  s105: "розмір пухлини > 10,5 см",
  ext: "поширення на перинаднирникову клітковину чи сусідні органи",
  vc: "інвазія в порожнисту вену",
  vasc: "судинна інвазія",
  mit15: "мітози > 15 на 4 мм²",
  ret: "порушений ретикуліновий каркас",
};

/** Adrenal cortical neoplasm by the chosen system. f: flags (booleans), mit: mitoses per
 * 10 mm² or null, mit4: per 4 mm² or null, ki: Ki-67 % or null. */
export function adrenal(sys, f, mit, mit4, ki) {
  const mit5 = mit != null && mit > 5;
  const has = { ...f, mit5, mit15: mit4 != null && mit4 > 15 };
  const pick = (ks) => ks.filter((k) => has[k]);
  if (sys === "weiss") {
    const hit = pick(["grade", "mit5", "atyp", "nec", "diff", "clear", "cap", "ven", "sin"]);
    return { score: hit.length, max: 9, hit, ca: hit.length >= 3 };
  }
  if (sys === "mweiss") {
    const w = { mit5: 2, clear: 2, atyp: 1, nec: 1, cap: 1 };
    const hit = pick(Object.keys(w));
    const score = hit.reduce((s, k) => s + w[k], 0);
    return { score, max: 7, hit, ca: score >= 3 };
  }
  if (sys === "lwb") {
    const major = pick(["mit5", "atyp", "ven"]);
    const minor = pick(["big", "nec", "cap", "sin"]);
    return { major, minor, hit: [...major, ...minor], cat: major.length ? "ca" : minor.length ? "ump" : "ad", ca: major.length > 0 };
  }
  if (sys === "wieneke") {
    const hit = pick(["w400", "s105", "ext", "vc", "vasc", "cap", "nec", "mit15", "atyp"]);
    const s = hit.length;
    return { score: s, max: 9, hit, cat: s >= 4 ? "ca" : s === 3 ? "ump" : "ben", ca: s >= 4 };
  }
  if (sys === "reticulin") {
    const with_ = pick(["mit5", "nec", "vasc"]);
    return { hit: [...pick(["ret"]), ...with_], ca: Boolean(has.ret) && with_.length > 0 };
  }
  // helsinki
  if (ki == null) return null;
  const score = (mit5 ? 3 : 0) + (has.nec ? 5 : 0) + ki;
  return { score, hit: pick(["mit5", "nec"]), ca: score > 8.5, adverse: score > 17 };
}

const chk = (k, when) => ({ k, t: "check", label: A_LBL[k][0].toUpperCase() + A_LBL[k].slice(1), when });
const isA = (...s) => (v) => s.includes(v.sys || "weiss");

const ADRENAL = {
  init: { sys: "weiss" },
  blocks: [
    { title: "Система", fields: [{ k: "sys", t: "pick", label: "Система оцінки", opts: ADRENAL_SYS }] },
    { title: "Ознаки", fields: [
      { k: "mit", t: "num", label: "Мітози на 10 мм² (50 полів зору)", hint: "Кількість полів на 10 мм² для свого мікроскопа — «Поля зору ↔ мм²».", when: isA("weiss", "mweiss", "lwb", "reticulin", "helsinki") },
      { k: "mit4", t: "num", label: "Мітози на 4 мм² (20 полів зору)", when: isA("wieneke") },
      { k: "ki", t: "num", label: "Ki-67, % (ділянка з найвищою проліферацією)", when: isA("helsinki") },
      chk("ret", isA("reticulin")),
      chk("grade", isA("weiss")),
      chk("w400", isA("wieneke")),
      chk("s105", isA("wieneke")),
      chk("big", isA("lwb")),
      chk("ext", isA("wieneke")),
      chk("atyp", isA("weiss", "mweiss", "lwb", "wieneke")),
      chk("nec", isA("weiss", "mweiss", "lwb", "wieneke", "reticulin", "helsinki")),
      chk("diff", isA("weiss")),
      chk("clear", isA("weiss", "mweiss")),
      chk("cap", isA("weiss", "mweiss", "lwb", "wieneke")),
      chk("ven", isA("weiss", "lwb")),
      chk("vc", isA("wieneke")),
      chk("vasc", isA("wieneke", "reticulin")),
      chk("sin", isA("weiss", "lwb")),
    ] },
  ],
  calc: (v) => {
    const sys = v.sys || "weiss";
    const mit = n(v.mit);
    const f = Object.fromEntries(Object.keys(A_LBL).map((k) => [k, on(v[k])]));
    if (mit == null && n(v.mit4) == null && n(v.ki) == null && !Object.values(f).some(Boolean)) return null;
    const r = adrenal(sys, f, mit, n(v.mit4), n(v.ki));
    if (!r) return null;
    const name = lab(ADRENAL_SYS, sys);
    const found = r.hit.length ? join(r.hit.map((k) => A_LBL[k])) : "ознак немає";
    const warn = [];
    if (sys !== "wieneke" && mit == null) warn.push("Кількість мітозів не вказано — критерій «мітози > 5 на 10 мм²» не враховано.");
    if (sys === "wieneke" && n(v.mit4) == null) warn.push("Кількість мітозів не вказано — критерій «мітози > 15 на 4 мм²» не враховано.");
    // WHO 2022 mitotic grade of adult carcinomas (not validated in children).
    const grade = r.ca && sys !== "wieneke" && mit != null ? (mit > 20 ? "високий" : "низький") : null;
    const gradeTxt = grade ? `; мітотичний ступінь — ${grade} (${N(mit)} мітозів на 10 мм²)` : "";
    const notes = grade ? ["Мітотичний ступінь (ВООЗ 2022): низький — ≤ 20 мітозів на 10 мм², високий — > 20."] : [];
    let title, sub, tone, concl;
    if (sys === "lwb") {
      concl = { ca: "онкоцитарна адренокортикальна карцинома", ump: "онкоцитарна адренокортикальна пухлина невизначеного злоякісного потенціалу", ad: "онкоцитарна адренокортикальна аденома" }[r.cat];
      title = concl[0].toUpperCase() + concl.slice(1);
      sub = `Великих критеріїв: ${r.major.length}, малих: ${r.minor.length}.`;
      tone = r.cat === "ca" ? "bad" : r.cat === "ump" ? "warn" : "pos";
      notes.push("Систему застосовують лише до чисто онкоцитарних пухлин (> 90 % онкоцитів).");
    } else if (sys === "wieneke") {
      concl = { ca: "злоякісна (несприятливий перебіг)", ump: "невизначений злоякісний потенціал", ben: "доброякісний перебіг" }[r.cat];
      title = `Wieneke ${r.score} з 9`;
      sub = concl[0].toUpperCase() + concl.slice(1) + ".";
      tone = r.cat === "ca" ? "bad" : r.cat === "ump" ? "warn" : "pos";
    } else if (sys === "reticulin") {
      title = r.ca ? "Адренокортикальна карцинома" : "Критеріїв карциноми немає";
      sub = "Порушений ретикуліновий каркас + мітози > 5 на 10 мм², некроз чи судинна інвазія.";
      tone = r.ca ? "bad" : "pos";
    } else if (sys === "helsinki") {
      title = `Helsinki ${N(r.score)}`;
      sub = r.ca ? (r.adverse ? "Карцинома (> 8,5); > 17 — несприятливий прогноз." : "Карцинома (> 8,5).") : "Аденома (0–8,5).";
      tone = r.ca ? "bad" : "pos";
    } else {
      title = `${name} ${r.score} з ${r.max}`;
      sub = r.ca ? "≥ 3 — адренокортикальна карцинома." : "< 3 — критеріїв карциноми немає.";
      tone = r.ca ? "bad" : "pos";
    }
    const verdict = sys === "lwb" ? `${concl}` : sys === "wieneke" ? concl : r.ca ? "відповідає адренокортикальній карциномі" : "критеріїв адренокортикальної карциноми немає";
    const scoreTxt = sys === "lwb" || sys === "reticulin" ? name : sys === "helsinki" ? `Helsinki — ${N(r.score)}` : `${name} — ${r.score} з ${r.max}`;
    const kiTxt = sys === "helsinki" ? `, Ki-67 ${N(n(v.ki))} %` : "";
    return {
      tone, title, sub, warn, notes,
      text: `Адренокортикальна пухлина за системою ${scoreTxt} (${found}${kiTxt}): ${verdict}${gradeTxt}.`,
    };
  },
  manual: {
    purpose: "Багатопараметрові системи для розмежування адренокортикальної аденоми й карциноми, прийняті класифікацією ВООЗ 2022, і мітотичний ступінь карциноми.",
    scope: ["Weiss, модифікований Weiss, ретикулінова схема, Helsinki — пухлини дорослих (звичайні; ретикулінова й Helsinki — також онкоцитарні й міксоїдні).", "Lin–Weiss–Bisceglia — чисто онкоцитарні пухлини (> 90 % онкоцитів).", "Wieneke — пухлини дітей."],
    method: [
      "Weiss: 9 ознак по 1 балу (високий ядерний ступінь Fuhrman III–IV; мітози > 5 на 50 полів (10 мм²); атипові мітози; некроз; дифузна архітектура > 30 % об'єму; світлі клітини ≤ 25 % об'єму; інвазія капсули; венозна; синусоїдальна (лімфатична)). ≥ 3 — карцинома.",
      "Модифікований Weiss: мітози > 5 на 10 мм² — 2, світлі клітини ≤ 25 % — 2, атипові мітози — 1, некроз — 1, інвазія капсули — 1. ≥ 3 — карцинома.",
      "Lin–Weiss–Bisceglia: великі критерії — мітози > 5 на 10 мм², атипові мітози, венозна інвазія; малі — розмір > 10 см і/або маса > 200 г, некроз, інвазія капсули, синусоїдальна інвазія. Хоча б один великий — карцинома; лише малі — невизначений злоякісний потенціал; жодного — аденома.",
      "Wieneke: 9 ознак по 1 балу (маса > 400 г; розмір > 10,5 см; поширення на перинаднирникову клітковину чи сусідні органи; інвазія в порожнисту вену; судинна інвазія; інвазія капсули; некроз; мітози > 15 на 20 полів (4 мм²); атипові мітози). ≤ 2 — доброякісний перебіг, 3 — невизначений потенціал, ≥ 4 — злоякісна.",
      "Ретикулінова схема: порушений ретикуліновий каркас (Gordon–Sweet) разом з однією з ознак — мітози > 5 на 10 мм², некроз, судинна інвазія — карцинома.",
      "Helsinki: мітози > 5 на 10 мм² — 3, некроз — 5, плюс значення Ki-67 (%) з ділянки найвищої проліферації. 0–8,5 — аденома, > 8,5 — карцинома, > 17 — несприятливий прогноз.",
      "Мітотичний ступінь карциноми дорослих (ВООЗ 2022): низький — ≤ 20 мітозів на 10 мм², високий — > 20.",
    ],
    use: ["Оберіть систему, позначте наявні ознаки, введіть мітози на 10 мм² (у Wieneke — на 4 мм²)."],
    limits: ["Ступінь за мітозами в дитячих карциномах не валідовано.", "У Helsinki в первинному дослідженні Ki-67 оцінювали автоматизованим аналізом зображень.", "Остаточний діагноз — за сукупністю морфології, ІГХ і клінічних даних."],
    sources: ["Mete O, Erickson LA, Juhlin CC, et al. Overview of the 2022 WHO Classification of Adrenal Cortical Tumors. Endocr Pathol. 2022;33(1):155–196. doi:10.1007/s12022-022-09710-8 (таблиці 1–6).", "Weiss LM. Comparative histologic study of 43 metastasizing and nonmetastasizing adrenocortical tumors. Am J Surg Pathol. 1984;8:163–169.", "Bisceglia M, Ludovico O, Di Mattia A, et al. Adrenocortical oncocytic tumors: report of 10 cases and review of the literature. Int J Surg Pathol. 2004;12:231–243.", "Wieneke JA, Thompson LDR, Heffess CS. Adrenal cortical neoplasms in the pediatric population. Am J Surg Pathol. 2003;27:867–881."],
  },
};

/* ---------- Філоїдна пухлина (ВООЗ 2019) ---------- */

const PH_BORDER = [["0", "чітка"], ["1", "чітка, місцями інфільтративна"], ["2", "інфільтративна"]];
const PH_CELL = [["0", "незначна"], ["1", "помірна"], ["2", "виражена й дифузна"]];
const PH_ATYP = [["0", "відсутня чи незначна"], ["1", "помірна"], ["2", "виражена"]];
const PH_OVER = [["0", "немає"], ["1", "дуже вогнищеве"], ["2", "є"]];

/** Level 0 (benign), 1 (borderline), 2 (malignant) of the mitotic count per mm². */
export const phMitLevel = (m) => (m < 2.5 ? 0 : m < 5 ? 1 : 2);
/** "ben" | "bord" | "mal" from the five feature levels (0–2) and malignant heterologous elements. */
export function phyllodes(levels, het) {
  if (het) return "mal";
  if (levels.every((x) => x === 2)) return "mal";
  if (levels.every((x) => x === 0)) return "ben";
  return "bord";
}
const PH_CAT = { ben: "доброякісна", bord: "межова", mal: "злоякісна" };

const PHYLLODES = {
  blocks: [{ title: "Ознаки строми", fields: [
    { k: "border", t: "pick", label: "Межа пухлини", opts: PH_BORDER },
    { k: "cell", t: "pick", label: "Клітинність строми", opts: PH_CELL },
    { k: "atyp", t: "pick", label: "Атипія строми", opts: PH_ATYP },
    { k: "mit", t: "num", label: "Мітози на 1 мм²", hint: "< 2,5 — як у доброякісній, 2,5–< 5 — межовій, ≥ 5 — злоякісній. Площу поля — «Поля зору ↔ мм²»." },
    { k: "over", t: "pick", label: "Розростання строми", opts: PH_OVER, hint: "Лише строма без епітелію в полі малого збільшення (об'єктив 4×)." },
    { k: "het", t: "check", label: "Злоякісні гетерологічні елементи" },
  ] }],
  calc: (v) => {
    const m = n(v.mit);
    if (!v.border || !v.cell || !v.atyp || !v.over || m == null) return null;
    const lv = [Number(v.border), Number(v.cell), Number(v.atyp), phMitLevel(m), Number(v.over)];
    const cat = phyllodes(lv, on(v.het));
    const feats = `межа — ${lab(PH_BORDER, v.border)}, клітинність строми — ${lab(PH_CELL, v.cell)}, атипія строми — ${lab(PH_ATYP, v.atyp)}, мітози — ${N(m)} на 1 мм², розростання строми — ${lab(PH_OVER, v.over)}${on(v.het) ? ", злоякісні гетерологічні елементи є" : ""}`;
    return {
      tone: cat === "mal" ? "bad" : cat === "bord" ? "warn" : "pos",
      title: `Філоїдна пухлина ${PH_CAT[cat]}`,
      sub: cat === "mal" ? (on(v.het) ? "Злоякісні гетерологічні елементи." : "Усі п'ять ознак — як у злоякісній.") : cat === "ben" ? "Усі ознаки — як у доброякісній." : "Ознаки не відповідають повністю ні доброякісній, ні злоякісній.",
      text: `Філоїдна пухлина, ${PH_CAT[cat]} (ВООЗ 2019): ${feats}.`,
    };
  },
  manual: {
    purpose: "Градація філоїдної пухлини молочної залози на доброякісну, межову й злоякісну за ознаками строми (ВООЗ, 5-те видання, 2019).",
    method: [
      "Доброякісна: межа чітка; клітинність строми незначна; атипія відсутня чи незначна; мітози < 2,5 на 1 мм²; розростання строми немає; злоякісних гетерологічних елементів немає.",
      "Межова: межа чітка, може бути місцями інфільтративна; клітинність помірна; атипія незначна чи помірна; мітози 2,5–< 5 на 1 мм²; розростання строми немає чи дуже вогнищеве.",
      "Злоякісна: усі п'ять ознак — інфільтративна межа, виражена дифузна клітинність, виражена атипія, мітози ≥ 5 на 1 мм², розростання строми; або злоякісні гетерологічні елементи незалежно від інших ознак.",
      "Розростання строми — лише строма без епітелію в полі малого збільшення (об'єктив 4×).",
    ],
    use: ["Оцініть кожну ознаку в найбільш змінених ділянках; мітози введіть на 1 мм² (≥ 5 на 1 мм² ≈ ≥ 10 на 10 полів по 0,2 мм²)."],
    limits: ["Таблицю ознак узято з вторинних джерел; звірте з книгою ВООЗ (Breast Tumours, 5th ed.) та її виправленнями.", "Високодиференційовану ліпосаркому (атипову ліпоматозну пухлину) не вважають злоякісним гетерологічним елементом — звірте з ВООЗ.", "Остаточна категорія — за сукупністю ознак і судженням патологоанатома."],
    sources: ["WHO Classification of Tumours Editorial Board. Breast Tumours. 5th ed. Lyon: IARC; 2019 (і виправлення: мітози < 2,5 на 1 мм² — доброякісна, ≥ 5 на 1 мм² — злоякісна).", "Tan PH. Fibroepithelial lesions revisited: implications for diagnosis and management. Mod Pathol. 2021;34(Suppl 1):15–37."],
  },
};

/* ---------- Гладком'язова пухлина матки (ICCR, ВООЗ 2020) ---------- */

const UT_ATYP = [["0", "немає (м'яка цитологія)"], ["1", "вогнищева чи мультифокальна"], ["2", "дифузна легка"], ["3", "дифузна помірна чи виражена"]];
const UT_NEC = [["0", "немає"], ["1", "некроз пухлинних клітин"], ["2", "некроз неясного типу"]];

/** "lms" | "stump" | "none" | "other" for a spindle cell smooth muscle tumour.
 * atyp 0–3 (UT_ATYP), mit per 2 mm², nec 0–2 (UT_NEC). */
export function uterineSmt(atyp, mit, nec) {
  const k = (atyp === 3 ? 1 : 0) + (mit >= 10 ? 1 : 0) + (nec === 1 ? 1 : 0);
  if (k >= 2) return "lms";
  if (atyp >= 1 && mit >= 5 && mit <= 9 && nec === 0) return "stump";
  if (atyp === 0 && nec >= 1) return "stump";
  if (atyp === 0 && nec === 0 && mit >= 15) return "stump";
  if (nec === 0 && (atyp === 0 ? mit < 15 : mit < 5)) return "none";
  return "other";
}
const UT_T = {
  lms: ["Лейоміосаркома (веретеноклітинна)", "bad", "щонайменше дві з трьох ознак лейоміосаркоми — відповідає веретеноклітинній лейоміосаркомі"],
  stump: ["STUMP", "warn", "відповідає гладком'язовій пухлині невизначеного злоякісного потенціалу (STUMP)"],
  none: ["Критеріїв STUMP чи лейоміосаркоми немає", "pos", "критеріїв STUMP чи лейоміосаркоми немає"],
  other: ["Поєднання не описане критеріями", "info", "поєднання ознак не описане критеріями ICCR — оцініть за ВООЗ"],
};

const UTERINE = {
  blocks: [{ title: "Ознаки (веретеноклітинна пухлина)", fields: [
    { k: "atyp", t: "pick", label: "Ядерна атипія", opts: UT_ATYP },
    { k: "mit", t: "num", label: "Мітози на 2 мм²", hint: "≈ 10 полів діаметром 0,55 мм; для свого мікроскопа — «Поля зору ↔ мм²»." },
    { k: "nec", t: "pick", label: "Некроз", opts: UT_NEC },
  ] }],
  calc: (v) => {
    const m = n(v.mit);
    if (!v.atyp || !v.nec || m == null) return null;
    const r = uterineSmt(Number(v.atyp), m, Number(v.nec));
    const [title, tone, concl] = UT_T[r];
    return {
      tone, title,
      sub: "Лейоміосаркома — ≥ 2 з 3: дифузна помірна чи виражена атипія, ≥ 10 мітозів на 2 мм², некроз пухлинних клітин.",
      notes: [
        ...(r === "stump" ? ["Діагноз STUMP слід ставити рідко: спершу виключіть варіанти лейоміоми, лейоміосаркому та інші пухлини з оманливо м'якою цитологією (PEComa, запальна міофібробластична пухлина, саркома з перебудовою NTRK)."] : []),
        "Для епітеліоїдних і міксоїдних пухлин критерії суворіші (див. «?»).",
      ],
      text: `Гладком'язова пухлина матки, веретеноклітинна: ядерна атипія — ${lab(UT_ATYP, v.atyp)}, мітози — ${N(m)} на 2 мм², некроз — ${lab(UT_NEC, v.nec)}; ${concl}.`,
    };
  },
  manual: {
    purpose: "Розмежування веретеноклітинних гладком'язових пухлин матки: лейоміосаркома, STUMP чи пухлина без їх критеріїв (за набором даних ICCR, що відповідає ВООЗ 2020).",
    method: [
      "Лейоміосаркома (веретеноклітинна): щонайменше дві з трьох ознак — дифузна помірна чи виражена ядерна атипія; ≥ 10 мітозів на 2 мм² (≥ 10 на 10 полів діаметром 0,55 мм); некроз пухлинних клітин.",
      "STUMP: вогнищева/мультифокальна чи дифузна атипія + 5–9 мітозів на 2 мм² без некрозу пухлинних клітин; або м'яка цитологія з некрозом пухлинних клітин чи некрозом неясного типу; або без атипії й некрозу, але ≥ 15 мітозів на 2 мм².",
      "Епітеліоїдна лейоміосаркома: зазвичай ≥ 4 мітозів на 2 мм², помірна чи виражена атипія і/або некроз пухлинних клітин.",
      "Міксоїдна лейоміосаркома: зазвичай інфільтративна межа і помірна чи виражена атипія, некроз пухлинних клітин або > 1 мітозу на 2 мм².",
    ],
    use: ["Інструмент оцінює лише веретеноклітинні пухлини; для епітеліоїдних і міксоїдних — критерії вище."],
    limits: ["Поєднання, не описані критеріями (наприклад, вогнищева атипія з ≥ 10 мітозами без некрозу), інструмент не класифікує.", "Корисні додаткові ознаки ризику рецидиву: атипові мітози, судинна інвазія, інфільтративна межа.", "Варіанти лейоміоми (з химерними ядрами, клітинна, FH-дефіцитна) визначають за морфологією."],
    sources: ["International Collaboration on Cancer Reporting (ICCR). Uterine malignant and potentially malignant mesenchymal tumours, histopathology reporting guide: Histological tumour type. За WHO Classification of Tumours: Female Genital Tumours, 5th ed., 2020."],
  },
};

/* ---------- Менінгіома (CNS WHO 2021) ---------- */

const MEN_SUB = [["", "інший"], ["cc", "світлоклітинна"], ["ch", "хордоїдна"]];
const MEN_FIVE = [
  ["cell", "підвищена клітинність"],
  ["small", "дрібні клітини з високим ядерно-цитоплазматичним співвідношенням"],
  ["nucl", "помітні ядерця"],
  ["sheet", "суцільний ріст (безструктурні пласти)"],
  ["nec", "вогнища спонтанного (не ятрогенного) некрозу"],
];
const MEN_G3 = [
  ["anap", "явна анаплазія (подібність до карциноми, меланоми чи саркоми високого ступеня)"],
  ["tert", "мутація промотора TERT"],
  ["cdkn", "гомозиготна делеція CDKN2A і/або CDKN2B"],
];

/** CNS WHO grade 1–3 and the criteria that set it. mit: mitoses per 1.6 mm² or null. */
export function meningioma({ mit, inv, sub, five, g3 }) {
  const r3 = [...(mit != null && mit >= 20 ? [`${N(mit)} мітозів на 1,6 мм²`] : []), ...g3];
  if (r3.length) return { grade: 3, why: r3 };
  const r2 = [
    ...(mit != null && mit >= 4 ? [`${N(mit)} мітозів на 1,6 мм²`] : []),
    ...(inv ? ["інвазія в мозок"] : []),
    ...(sub ? [`${sub} менінгіома`] : []),
    ...(five.length >= 3 ? [`${five.length} з 5 гістологічних ознак`] : []),
  ];
  if (r2.length) return { grade: 2, why: r2 };
  return { grade: 1, why: [] };
}

const MENINGIOMA = {
  blocks: [
    { title: "Ступінь 2", fields: [
      { k: "mit", t: "num", label: "Мітози на 1,6 мм²", hint: "10 послідовних полів по 0,16 мм²; площу саме 1,6 мм² оцінюють безпосередньо." },
      { k: "inv", t: "check", label: "Беззаперечна інвазія в мозок (прорив м'якої оболонки, не лише периваскулярне поширення)" },
      { k: "sub", t: "pick", label: "Підтип", opts: MEN_SUB },
      ...MEN_FIVE.map(([k, l]) => ({ k, t: "check", label: l[0].toUpperCase() + l.slice(1) })),
    ] },
    { title: "Ступінь 3", fields: MEN_G3.map(([k, l]) => ({ k, t: "check", label: l[0].toUpperCase() + l.slice(1) })) },
  ],
  calc: (v) => {
    const mit = n(v.mit);
    const five = MEN_FIVE.filter(([k]) => on(v[k])).map(([, l]) => l);
    const g3 = MEN_G3.filter(([k]) => on(v[k])).map(([, l]) => l);
    const touched = mit != null || on(v.inv) || v.sub || five.length || g3.length;
    if (!touched) return null;
    const r = meningioma({ mit, inv: on(v.inv), sub: v.sub ? lab(MEN_SUB, v.sub) : "", five, g3 });
    const warn = mit == null ? ["Кількість мітозів не вказано — критерій не враховано."] : [];
    return {
      tone: r.grade === 1 ? "pos" : r.grade === 2 ? "warn" : "bad",
      title: `Менінгіома, CNS WHO ступінь ${r.grade}`,
      sub: r.grade === 1 ? "Критеріїв ступеня 2 чи 3 немає." : `Підстава: ${join(r.why)}.`,
      warn,
      notes: five.length ? [`Гістологічні ознаки ступеня 2: ${five.length} з 5 (${join(five)}).`] : [],
      text: `Менінгіома, CNS WHO ступінь ${r.grade}${r.grade > 1 ? ` (${join(r.why)})` : ""}${mit != null ? `; мітози — ${N(mit)} на 1,6 мм²` : ""}.`,
    };
  },
  manual: {
    purpose: "Ступінь менінгіоми за класифікацією пухлин ЦНС ВООЗ 2021 (CNS5).",
    method: [
      "Ступінь 2 — будь-що з: 4–19 мітозів у 10 послідовних полях по 0,16 мм² (1,6 мм²; ≥ 2,5 на 1 мм²); беззаперечна інвазія в мозок; хордоїдний чи світлоклітинний підтип; щонайменше 3 з 5 ознак — підвищена клітинність, дрібні клітини з високим ядерно-цитоплазматичним співвідношенням, помітні ядерця, суцільний ріст, вогнища спонтанного некрозу.",
      "Ступінь 3 — будь-що з: ≥ 20 мітозів на 1,6 мм² (≥ 12,5 на 1 мм²); явна анаплазія (подібність до карциноми, меланоми чи саркоми високого ступеня); мутація промотора TERT; гомозиготна делеція CDKN2A і/або CDKN2B.",
      "Інакше — ступінь 1 (< 4 мітозів на 1,6 мм²).",
    ],
    limits: ["Інвазія в мозок — прорив м'якої мозкової оболонки; поширення вздовж периваскулярних просторів чи вдавлення мозку без прориву не рахують.", "Рабдоїдна й папілярна морфологія самі по собі не означають ступінь 3 (CNS WHO 2021); у частині оглядів їх ще наводять як підтипи ступеня 3 — звірте з книгою ВООЗ.", "Площу 1,6 мм² оцінюють безпосередньо, без екстраполяції з меншої площі."],
    sources: ["WHO Classification of Tumours Editorial Board. Central Nervous System Tumours. 5th ed. Lyon: IARC; 2021.", "Louis DN, Perry A, Wesseling P, et al. The 2021 WHO Classification of Tumors of the Central Nervous System: a summary. Neuro Oncol. 2021;23(8):1231–1251.", "Yarabarla V, Mylarapu A, Han TJ, et al. Intracranial meningiomas: an update of the 2021 World Health Organization classifications. Front Oncol. 2023;13:1137849 (табл. 1).", "Sahm F et al. cIMPACT-NOW update 8: clarifications on molecular risk parameters and recommendations for WHO grading of meningiomas. Neuro Oncol. 2025;27(2):319–330."],
  },
};

/* ---------- Метастази в лімфовузли, молочна залоза (AJCC 8 / UICC TNM) ---------- */

/** "macro" | "micro" | "itc" | null from the largest contiguous deposit (mm) and > 200 cells. */
export function breastLn(size, over200) {
  if (size != null && size > 2) return "macro";
  if ((size != null && size > 0.2) || over200) return "micro";
  if (size != null && size > 0) return "itc";
  return null;
}
const LN_T = {
  macro: ["Макрометастаз", "bad", "макрометастаз (> 2 мм)"],
  micro: ["Мікрометастаз", "warn", "мікрометастаз (> 0,2 мм до 2 мм чи > 200 клітин)"],
  itc: ["Ізольовані пухлинні клітини", "info", "ізольовані пухлинні клітини (≤ 0,2 мм і не більше 200 клітин)"],
};

const BREAST_LN = {
  blocks: [
    { title: "Найбільше вогнище", fields: [
      { k: "size", t: "num", label: "Найбільше суцільне скупчення пухлинних клітин, мм" },
      { k: "c200", t: "check", label: "Понад 200 пухлинних клітин в одному гістологічному зрізі вузла" },
    ] },
    { title: "Лімфовузли (необов'язково)", fields: [
      { k: "tot", t: "num", label: "Досліджено лімфовузлів" },
      { k: "mac", t: "num", label: "З макрометастазами" },
      { k: "mic", t: "num", label: "З мікрометастазами" },
      { k: "itc", t: "num", label: "З ізольованими пухлинними клітинами" },
    ] },
  ],
  calc: (v) => {
    const size = n(v.size);
    const cat = breastLn(size, on(v.c200));
    const [tot, mac, mic, itc] = ["tot", "mac", "mic", "itc"].map((k) => n(v[k]));
    const counts = tot != null ? `Досліджено лімфовузлів — ${N(tot)}: з макрометастазами — ${N(mac ?? 0)}, з мікрометастазами — ${N(mic ?? 0)}, з ізольованими пухлинними клітинами — ${N(itc ?? 0)}.` : "";
    if (!cat && !counts) return null;
    const warn = tot != null && (mac ?? 0) + (mic ?? 0) + (itc ?? 0) > tot ? ["Уражених вузлів більше, ніж досліджено."] : [];
    const [title, tone, concl] = cat ? LN_T[cat] : ["Лімфовузли", "info", ""];
    return {
      tone, title, warn,
      sub: cat ? `Найбільше скупчення — ${size != null ? `${N(size)} мм` : "розмір не вказано"}${on(v.c200) ? ", > 200 клітин в одному зрізі" : ""}.` : "",
      notes: ["Вимірюють найбільше суцільне скупчення в одному зрізі вузла; за сумніву обирають нижчу категорію. Ізольовані пухлинні клітини не збільшують категорію pN."],
      text: [cat ? `Найбільше вогнище в лімфовузлі${size != null ? ` — ${N(size)} мм` : ""}${on(v.c200) ? ", понад 200 пухлинних клітин в одному зрізі" : ""}: ${concl}.` : "", counts].filter(Boolean).join(" "),
    };
  },
  manual: {
    purpose: "Категорія метастазу раку молочної залози в лімфовузлі за розміром найбільшого вогнища: ізольовані пухлинні клітини, мікро- чи макрометастаз; підсумок кількості вузлів для висновку.",
    method: [
      "Ізольовані пухлинні клітини: поодинокі клітини чи скупчення ≤ 0,2 мм і не більше 200 клітин в одному гістологічному зрізі.",
      "Мікрометастаз: > 0,2 мм до 2,0 мм або > 200 клітин в одному зрізі.",
      "Макрометастаз: > 2,0 мм.",
    ],
    use: ["Виміряйте найбільше суцільне скупчення пухлинних клітин; позначте, якщо в одному зрізі вузла понад 200 клітин."],
    limits: ["Категорію pN інструмент не визначає: її встановлюють за TNM з урахуванням кількості й локалізації вузлів (вкладка TNM 9).", "Розсіяні клітини не сумують: вимірюють лише суцільне скупчення."],
    sources: ["AJCC Cancer Staging Manual, 8th ed. Breast (визначення ізольованих пухлинних клітин, мікро- й макрометастазу).", "Brierley JD et al. (eds). TNM Classification of Malignant Tumours (UICC).", "International Collaboration on Cancer Reporting (ICCR). Lymph node general information."],
  },
};

/** Own tools placed in the MORPHEOS categories: after = id of the tool they follow. */
export const OWN = [
  { cat: "grade", after: "fl", tool: { id: "adrenal", name: "Кора наднирника", desc: "Weiss, Lin–Weiss–Bisceglia, Wieneke, ретикулінова, Helsinki" }, def: ADRENAL },
  { cat: "grade", after: "adrenal", tool: { id: "phyllodes", name: "Філоїдна пухлина", desc: "Доброякісна, межова чи злоякісна, ВООЗ 2019" }, def: PHYLLODES },
  { cat: "grade", after: "phyllodes", tool: { id: "uterine-smt", name: "Гладком'язова пухлина матки", desc: "Лейоміосаркома чи STUMP, ICCR / ВООЗ 2020" }, def: UTERINE },
  { cat: "grade", after: "uterine-smt", tool: { id: "meningioma", name: "Менінгіома", desc: "CNS WHO 2021, ступінь 1–3" }, def: MENINGIOMA },
  { cat: "prog", after: "polyp", tool: { id: "breast-ln", name: "Лімфовузли при раку молочної залози", desc: "Ізольовані клітини, мікро- чи макрометастаз" }, def: BREAST_LN },
];
