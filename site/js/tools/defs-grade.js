// Ported from MORPHEOS apps/web/src/tools/defs-grade.ts (commit 5c275bb): types stripped by esbuild,
// code and Ukrainian wording unchanged. Do not edit by hand; re-port from MORPHEOS.
import { fieldArea } from "./calc.js";
import { f1, f2, lab, list, n, on } from "./engine.js";
const NOTT_TABLE = {
  "0.40": [4, 9],
  "0.41": [4, 9],
  "0.42": [5, 10],
  "0.43": [5, 10],
  "0.44": [5, 11],
  "0.45": [5, 11],
  "0.46": [6, 12],
  "0.47": [6, 12],
  "0.48": [6, 13],
  "0.49": [6, 13],
  "0.50": [7, 14],
  "0.51": [7, 15],
  "0.52": [7, 15],
  "0.53": [8, 16],
  "0.54": [8, 16],
  "0.55": [8, 17],
  "0.56": [8, 17],
  "0.57": [9, 18],
  "0.58": [9, 19],
  "0.59": [9, 19],
  "0.60": [10, 20],
  "0.61": [10, 21],
  "0.62": [11, 22],
  "0.63": [11, 22],
  "0.64": [11, 23],
  "0.65": [12, 24],
  "0.66": [12, 24],
  "0.67": [12, 25],
  "0.68": [13, 26],
  "0.69": [13, 27]
};
function nottMitCuts(d) {
  const t = NOTT_TABLE[d.toFixed(2)];
  if (t) return t;
  const k = fieldArea(d) / fieldArea(0.5);
  return [Math.round(7 * k), Math.round(14 * k)];
}
const nottMitScore = (count, d) => {
  const [a, b] = nottMitCuts(d);
  return count <= a ? 1 : count <= b ? 2 : 3;
};
const nottGrade = (sum) => sum <= 5 ? 1 : sum <= 7 ? 2 : 3;
const TUB = [["1", "1 — > 75 % пухлини"], ["2", "2 — 10–75 %"], ["3", "3 — < 10 %"]];
const PLEO = [["1", "1 — малі, рівномірні ядра"], ["2", "2 — помірне збільшення й варіабельність"], ["3", "3 — виражений плеоморфізм"]];
const NOTTINGHAM = {
  init: { diam: "" },
  blocks: [{ title: "Ознаки", fields: [
    { k: "tub", t: "pick", label: "Утворення тубул (залоз)", opts: TUB },
    { k: "pleo", t: "pick", label: "Ядерний плеоморфізм", opts: PLEO },
    { k: "mit", t: "num", label: "Мітози в 10 полях зору (найактивніша ділянка)" },
    { k: "diam", t: "diam", label: "Діаметр поля зору, мм", obj: 40, hint: "Пороги мітозів залежать від площі поля." }
  ] }],
  calc: (v) => {
    const t = n(v.tub);
    const p = n(v.pleo);
    const m = n(v.mit);
    const d = n(v.diam);
    if (!t || !p || m == null || !d || d <= 0) return null;
    const [a, b] = nottMitCuts(d);
    const ms = nottMitScore(m, d);
    const sum = t + p + ms;
    const g = nottGrade(sum);
    return {
      tone: g === 1 ? "pos" : g === 2 ? "warn" : "bad",
      title: `G${g} (сума ${sum})`,
      sub: `Тубули ${t} + плеоморфізм ${p} + мітози ${ms}`,
      kv: [["Пороги мітозів для поля", `≤ ${a} / ${a + 1}–${b} / ≥ ${b + 1}`], ["Бал мітозів", `${ms} (${m} у 10 полях)`]],
      text: `Ноттінгемський ступінь гістологічної злоякісності: G${g} (${sum} балів: утворення тубул — ${t}, ядерний плеоморфізм — ${p}, мітотичний індекс — ${ms}; ${m} мітозів у 10 полях зору діаметром ${f2(d)} мм).`
    };
  },
  manual: {
    purpose: "Гістологічний ступінь інвазивного раку молочної залози за Elston–Ellis (модифікація Scarff–Bloom–Richardson).",
    scope: ["Інвазивний рак молочної залози (усі типи, крім медулярного патерну — за чинними настановами градують усі).", "Складова NPI."],
    method: [
      "Тубули: 1 — > 75 % пухлини утворює тубули, 2 — 10–75 %, 3 — < 10 %.",
      "Плеоморфізм: 1 — ядра малі, рівномірні; 2 — помірне збільшення й варіабельність; 3 — виражена варіабельність, великі ядра з ядерцями.",
      "Мітози рахують у 10 послідовних полях на периферії найактивнішої ділянки. Пороги балів залежать від діаметра поля: для 0,50 мм — ≤ 7 (1), 8–14 (2), ≥ 15 (3); для 0,40–0,69 мм — таблиця Elston–Ellis (протокол CAP), поза нею — пропорційно площі поля.",
      "Сума 3–5 — G1, 6–7 — G2, 8–9 — G3."
    ],
    use: ["Кнопка «40×» підставляє діаметр поля з профілю мікроскопа."],
    limits: ["Рахувати лише безсумнівні мітотичні фігури; пікнотичні ядра й апоптоз не рахують.", "Таблицю порогів відтворено з протоколу CAP — звірте зі своєю редакцією."],
    sources: ["Elston CW, Ellis IO. Pathological prognostic factors in breast cancer. I. The value of histological grade. Histopathology. 1991;19:403–410.", "CAP Protocol: Invasive Carcinoma of the Breast."]
  }
};
const npi = (sizeCm, grade, nodes) => 0.2 * sizeCm + grade + (nodes === 0 ? 1 : nodes <= 3 ? 2 : 3);
function npiGroup(x) {
  if (x <= 2.4) return ["Відмінний прогноз (EPG)", "pos"];
  if (x <= 3.4) return ["Добрий прогноз (GPG)", "pos"];
  if (x <= 4.4) return ["Помірний прогноз I (MPG I)", "warn"];
  if (x <= 5.4) return ["Помірний прогноз II (MPG II)", "warn"];
  if (x <= 6.4) return ["Поганий прогноз (PPG)", "bad"];
  return ["Дуже поганий прогноз (VPG)", "bad"];
}
const NPI = {
  blocks: [{ title: "Дані", fields: [
    { k: "size", t: "num", label: "Розмір інвазивної пухлини, см" },
    { k: "grade", t: "pick", label: "Ноттінгемський ступінь", opts: [["1", "G1"], ["2", "G2"], ["3", "G3"]] },
    { k: "nodes", t: "num", label: "Уражених лімфовузлів" }
  ] }],
  calc: (v) => {
    const s = n(v.size);
    const g = n(v.grade);
    const k = n(v.nodes);
    if (s == null || !g || k == null) return null;
    const x = npi(s, g, k);
    const [name, tone] = npiGroup(x);
    return { tone, title: `NPI ${f2(x)}`, sub: name, text: `Ноттінгемський прогностичний індекс: ${f2(x)} (0,2 × ${f1(s)} см + ступінь ${g} + стадія вузлів ${k === 0 ? 1 : k <= 3 ? 2 : 3}) — ${name.toLowerCase()}.` };
  },
  manual: {
    purpose: "Ноттінгемський прогностичний індекс (NPI) операбельного раку молочної залози.",
    method: ["NPI = 0,2 × розмір (см) + ступінь (1–3) + стадія вузлів (1 — без уражених, 2 — 1–3, 3 — ≥ 4).", "Групи (Blamey 2007): ≤ 2,4 — відмінний; 2,41–3,4 — добрий; 3,41–4,4 — помірний I; 4,41–5,4 — помірний II; 5,41–6,4 — поганий; > 6,4 — дуже поганий."],
    limits: ["Не враховує рецепторний статус і HER2; для рішень — сучасні інструменти (PREDICT тощо)."],
    sources: ["Galea MH et al. The Nottingham Prognostic Index in primary breast cancer. Breast Cancer Res Treat. 1992;22:207–219.", "Blamey RW et al. Survival of invasive breast cancer according to the Nottingham Prognostic Index in cases diagnosed in 1990–1999. Eur J Cancer. 2007;43:1548–1555."]
  }
};
function vnpi(sizeMm, marginMm, cls, age) {
  const s = sizeMm <= 15 ? 1 : sizeMm <= 40 ? 2 : 3;
  const m = marginMm >= 10 ? 1 : marginMm >= 1 ? 2 : 3;
  const a = age > 60 ? 1 : age >= 40 ? 2 : 3;
  return { s, m, a, c: cls, total: s + m + cls + a };
}
const VNPI = {
  blocks: [{ title: "DCIS", fields: [
    { k: "size", t: "num", label: "Розмір, мм" },
    { k: "margin", t: "num", label: "Найближчий край, мм" },
    { k: "cls", t: "pick", label: "Патологічний клас", opts: [["1", "1 — не високий ступінь без некрозу"], ["2", "2 — не високий ступінь з некрозом"], ["3", "3 — високий ступінь (з некрозом чи без)"]] },
    { k: "age", t: "num", label: "Вік, років" }
  ] }],
  calc: (v) => {
    const s = n(v.size);
    const m = n(v.margin);
    const c = n(v.cls);
    const a = n(v.age);
    if (s == null || m == null || !c || a == null) return null;
    const r = vnpi(s, m, c, a);
    const rec = r.total <= 6 ? "лише широке висічення" : r.total <= 9 ? "висічення з променевою терапією" : "мастектомія";
    return {
      tone: r.total <= 6 ? "pos" : r.total <= 9 ? "warn" : "bad",
      title: `VNPI ${r.total}`,
      sub: `Розмір ${r.s} + край ${r.m} + клас ${r.c} + вік ${r.a}. Рекомендація авторів: ${rec}.`,
      text: `Прогностичний індекс Van Nuys (USC/VNPI): ${r.total} (розмір — ${r.s}, край — ${r.m}, патологічний клас — ${r.c}, вік — ${r.a}).`
    };
  },
  manual: {
    purpose: "Індекс USC/Van Nuys для протокової карциноми in situ — ризик локального рецидиву після органозберігаючої операції.",
    method: ["Розмір: ≤ 15 мм — 1, 16–40 — 2, ≥ 41 — 3. Край: ≥ 10 мм — 1, 1–9 — 2, < 1 — 3.", "Клас: 1 — не високий ступінь без некрозу, 2 — не високий з некрозом, 3 — високий ступінь. Вік: > 60 — 1, 40–60 — 2, < 40 — 3.", "Сума 4–6 — висічення, 7–9 — висічення + променева терапія, 10–12 — мастектомія (за Silverstein, 2003)."],
    limits: ["Індекс не валідовано проспективно; сучасні настанови щодо країв DCIS — ≥ 2 мм (SSO–ASTRO–ASCO 2016)."],
    sources: ["Silverstein MJ. The University of Southern California/Van Nuys prognostic index for ductal carcinoma in situ of the breast. Am J Surg. 2003;186:337–343."]
  }
};
const fnclccMit = (m) => m <= 9 ? 1 : m <= 19 ? 2 : 3;
const FNCLCC = {
  blocks: [{ title: "Ознаки", fields: [
    { k: "diff", t: "pick", label: "Диференціювання", opts: [["1", "1 — саркома, що дуже нагадує нормальну тканину"], ["2", "2 — гістологічний тип визначений"], ["3", "3 — ембріональні, синовіальні, недиференційовані саркоми, тип сумнівний"]] },
    { k: "mit", t: "num", label: "Мітози в 10 полях (1,7 мм²)", hint: "Поле FNCLCC — 0,1734 мм²; перерахунок для свого мікроскопа — «Поля зору ↔ мм²»." },
    { k: "nec", t: "pick", label: "Некроз пухлини", opts: [["0", "0 — немає"], ["1", "1 — < 50 %"], ["2", "2 — ≥ 50 %"]] }
  ] }],
  calc: (v) => {
    const d = n(v.diff);
    const m = n(v.mit);
    const c = n(v.nec);
    if (!d || m == null || c == null) return null;
    const ms = fnclccMit(m);
    const sum = d + ms + c;
    const g = sum <= 3 ? 1 : sum <= 5 ? 2 : 3;
    return { tone: g === 1 ? "pos" : g === 2 ? "warn" : "bad", title: `G${g} (сума ${sum})`, sub: `Диференціювання ${d} + мітози ${ms} + некроз ${c}`, text: `Ступінь злоякісності за FNCLCC: G${g} (${sum} балів: диференціювання — ${d}, мітотичний індекс — ${ms} (${m} на 10 полів), некроз — ${c}).` };
  },
  manual: {
    purpose: "Ступінь злоякісності сарком м'яких тканин дорослих за French Federation of Cancer Centers (FNCLCC).",
    method: ["Диференціювання 1–3 (за типом саркоми — таблиця FNCLCC/WHO).", "Мітози в 10 полях по 0,1734 мм²: 0–9 — 1, 10–19 — 2, ≥ 20 — 3.", "Некроз: 0 — немає, 1 — < 50 %, 2 — ≥ 50 % пухлини.", "Сума 2–3 — G1, 4–5 — G2, 6–8 — G3."],
    limits: ["Не застосовують до деяких типів (злоякісна пухлина оболонок периферичних нервів, ангіосаркома, екстраскелетна міксоїдна хондросаркома, альвеолярна м'якотканинна саркома, світлоклітинна, епітеліоїдна саркоми — за WHO).", "Оцінюють на матеріалі до лікування."],
    sources: ["Trojani M et al. Soft-tissue sarcomas of adults; study of pathological prognostic variables and definition of a histopathological grading system. Int J Cancer. 1984;33:37–42.", "Coindre JM. Grading of soft tissue sarcomas: review and update. Arch Pathol Lab Med. 2006;130:1448–1453."]
  }
};
const PAT = [["lep", "лепідний"], ["aci", "ацинарний"], ["pap", "папілярний"], ["mic", "мікропапілярний"], ["sol", "солідний"]];
function iaslc(p) {
  const hg = p.mic + p.sol + p.cx;
  const pre = [["lep", p.lep], ["aci", p.aci + p.cx], ["pap", p.pap], ["mic", p.mic], ["sol", p.sol]].reduce((a, b) => b[1] > a[1] ? b : a);
  const g = hg >= 20 ? 3 : pre[0] === "lep" ? 1 : 2;
  return { g, hg, pre: pre[0] };
}
const IASLC = {
  blocks: [{ title: "Частки патернів, %", fields: [
    { k: "lep", t: "num", label: "Лепідний" },
    { k: "aci", t: "num", label: "Ацинарний" },
    { k: "pap", t: "num", label: "Папілярний" },
    { k: "mic", t: "num", label: "Мікропапілярний" },
    { k: "sol", t: "num", label: "Солідний" },
    { k: "cx", t: "num", label: "Складні залози", hint: "Крибриформні, злиті залози, поодинокі клітини в десмопластичній стромі." }
  ] }],
  calc: (v) => {
    const k = ["lep", "aci", "pap", "mic", "sol", "cx"];
    const p = Object.fromEntries(k.map((x) => [x, n(v[x]) ?? 0]));
    const sum = k.reduce((a, x) => a + p[x], 0);
    if (!sum) return null;
    const r = iaslc(p);
    return {
      tone: r.g === 1 ? "pos" : r.g === 2 ? "warn" : "bad",
      title: `G${r.g}`,
      sub: `Переважає ${lab(PAT, r.pre)} патерн; високого ступеня — ${f1(r.hg)} %.`,
      warn: Math.abs(sum - 100) > 0.5 ? [`Сума часток — ${f1(sum)} %, а має бути 100 %.`] : void 0,
      text: `Інвазивна немуцинозна аденокарцинома легені, ступінь G${r.g} (IASLC 2020): переважає ${lab(PAT, r.pre)} патерн; ${k.filter((x) => p[x]).map((x) => `${x === "cx" ? "складні залози" : lab(PAT, x)} ${f1(p[x])} %`).join(", ")}; компонент високого ступеня — ${f1(r.hg)} %.`
    };
  },
  manual: {
    purpose: "Ступінь інвазивної немуцинозної аденокарциноми легені за IASLC (WHO 2021).",
    method: ["G1 — переважає лепідний патерн, високого ступеня < 20 %.", "G2 — переважає ацинарний чи папілярний, високого ступеня < 20 %.", "G3 — будь-яка пухлина з ≥ 20 % патернів високого ступеня (солідний, мікропапілярний, складні залози).", "Частки оцінюють з кроком 5 %, сума — 100 %. Складні залози для визначення переважного патерну враховано як ацинарний."],
    limits: ["Не застосовують до муцинозної аденокарциноми."],
    sources: ["Moreira AL et al. A grading system for invasive pulmonary adenocarcinoma: a proposal from the IASLC Pathology Committee. J Thorac Oncol. 2020;15:1599–1610."]
  }
};
const ISUP_K = [
  ["1", "Ядерця відсутні чи непомітні, базофільні при 400×"],
  ["2", "Ядерця помітні й еозинофільні при 400×, видимі, але не виразні при 100×"],
  ["3", "Ядерця помітні й еозинофільні при 100×"],
  ["4", "Виражений ядерний плеоморфізм, багатоядерні гігантські клітини, рабдоїдне чи саркоматоїдне диференціювання"]
];
const ISUP_KIDNEY = {
  init: { type: "cc" },
  blocks: [{ title: "Оцінка", fields: [
    { k: "type", t: "pick", label: "Гістотип", opts: [["cc", "Світлоклітинний"], ["pap", "Папілярний"], ["chr", "Хромофобний"], ["oth", "Інший"]] },
    { k: "g", t: "pick", label: "Найвищий ступінь в одному полі великого збільшення", opts: ISUP_K, when: (v) => v.type !== "chr" }
  ] }],
  calc: (v) => {
    if (v.type === "chr") return { tone: "info", title: "Не градується", sub: "Хромофобний нирково-клітинний рак за WHO/ISUP не градують.", text: "Хромофобний нирково-клітинний рак: градація WHO/ISUP не застосовується." };
    if (!v.g) return null;
    const g = Number(v.g);
    return {
      tone: g <= 2 ? "pos" : g === 3 ? "warn" : "bad",
      title: `WHO/ISUP G${g}`,
      sub: lab(ISUP_K, v.g),
      notes: v.type === "oth" ? ["Градацію WHO/ISUP валідовано для світлоклітинного й папілярного раку."] : void 0,
      text: `Ступінь WHO/ISUP: G${g}.`
    };
  },
  manual: {
    purpose: "Ядерний ступінь нирково-клітинного раку WHO/ISUP (замість Fuhrman).",
    method: ["G1–3 — за ядерцями при 100× і 400×; G4 — виражений плеоморфізм, гігантські клітини, рабдоїдне чи саркоматоїдне диференціювання.", "Ступінь визначають за найвищим у пухлині (одне поле великого збільшення достатньо)."],
    limits: ["Валідовано для світлоклітинного й папілярного раку; хромофобний не градують."],
    sources: ["Delahunt B et al. The International Society of Urological Pathology (ISUP) grading system for renal cell carcinoma and other prognostic parameters. Am J Surg Pathol. 2013;37:1490–1504.", "WHO Classification of Tumours: Urinary and Male Genital Tumours, 5th ed. (2022)."]
  }
};
const FL = {
  blocks: [{ title: "Підрахунок центробластів", fields: [
    { k: "cb", t: "list", label: "Центробласти в полі зору (по одному полю в кожному з 10 фолікулів)", item: "Фолікул" },
    { k: "diam", t: "diam", label: "Діаметр поля зору, мм", obj: 40, hint: "Стандартне поле — 0,159 мм² (діаметр 0,45 мм); інші перераховуються." },
    { k: "solid", t: "check", label: "Суцільні поля центробластів без центроцитів" }
  ] }],
  calc: (v) => {
    const xs = list(v.cb);
    const d = n(v.diam);
    if (!xs.length) return null;
    const k = d && d > 0 ? 0.159 / fieldArea(d) : 1;
    const avg = xs.reduce((a, x) => a + x, 0) / xs.length * k;
    const g = avg <= 5 ? "1" : avg <= 15 ? "2" : on(v.solid) ? "3B" : "3A";
    return {
      tone: g === "1" || g === "2" ? "pos" : "bad",
      title: g === "1" || g === "2" ? `Ступінь 1–2 (${g})` : `Ступінь ${g}`,
      sub: `У середньому ${f1(avg)} центробласта на поле 0,159 мм².`,
      warn: [xs.length < 10 ? `Підраховано ${xs.length} фолікулів — рекомендовано 10.` : "", !d ? "Діаметр поля не вказано — значення не перераховано на 0,159 мм²." : ""].filter(Boolean),
      notes: ["WHO 2022: для класичної фолікулярної лімфоми градація необов'язкова; 3B — фолікулярна великоклітинна В-клітинна лімфома. ICC 2022 зберігає ступені 1–2, 3A, 3B."],
      text: `Фолікулярна лімфома, ступінь ${g === "1" || g === "2" ? "1–2" : g}: у середньому ${f1(avg)} центробласта в полі зору великого збільшення (0,159 мм²), ${xs.length} фолікулів.`
    };
  },
  manual: {
    purpose: "Ступінь фолікулярної лімфоми за кількістю центробластів (метод Mann–Berard).",
    method: ["Центробласти рахують в одному полі великого збільшення (0,159 мм²) у кожному з 10 різних неопластичних фолікулів; беруть середнє.", "0–5 — ступінь 1, 6–15 — ступінь 2 (разом 1–2), > 15 — ступінь 3: 3A — центроцити присутні, 3B — суцільні поля центробластів.", "Підрахунок у полі іншої площі перераховується на 0,159 мм²."],
    limits: ["WHO 5-го видання (2022) градацію класичної ФЛ вважає необов'язковою; ICC 2022 її зберігає."],
    sources: ["Mann RB, Berard CW. Criteria for the cytologic subclassification of follicular lymphomas. Hematol Oncol. 1983;1:187–192.", "Alaggio R et al. The 5th edition of the WHO Classification of Haematolymphoid Tumours: Lymphoid Neoplasms. Leukemia. 2022;36:1720–1748.", "Campo E et al. The International Consensus Classification of Mature Lymphoid Neoplasms. Blood. 2022;140:1229–1253."]
  }
};
const GLEASON_MANUAL = {
  purpose: "Сума Gleason і група ISUP аденокарциноми передміхурової залози; зведення по стовпчиках біопсії.",
  scope: ["Голкові біопсії (по кожному стовпчику й загалом), радикальна простатектомія."],
  method: [
    "Група ISUP: ≤ 6 — 1; 3+4 — 2; 4+3 — 3; 8 (4+4, 3+5, 5+3) — 4; 9–10 — 5.",
    "Біопсія: переважний патерн + найвищий з решти, незалежно від кількості. Патерн нижчого ступеня < 5 % на тлі переважного вищого не враховують.",
    "Простатектомія: первинний + вторинний (≥ 5 %); третинний патерн вищого ступеня (< 5 %) зазначають окремо.",
    "Для 3+4 і 4+3 вказують частку патерну 4; наявність крибриформного патерну й інтрадуктальної карциноми — окремо (ISUP 2019, GUPS 2019 щодо IDC-P відрізняються).",
    "Зведення по стовпчиках: кількість позитивних, найвища група, сумарна довжина пухлини й частка від усієї тканини, максимальна частка в стовпчику."
  ],
  sources: [
    "Epstein JI et al. The 2014 ISUP Consensus Conference on Gleason Grading of Prostatic Carcinoma. Am J Surg Pathol. 2016;40:244–252.",
    "van Leenders GJLH et al. The 2019 ISUP Consensus Conference on Grading of Prostatic Carcinoma. Am J Surg Pathol. 2020;44:e87–e99.",
    "WHO Classification of Tumours: Urinary and Male Genital Tumours, 5th ed. (2022)."
  ]
};
export {
  FL,
  FNCLCC,
  GLEASON_MANUAL,
  IASLC,
  ISUP_KIDNEY,
  NOTTINGHAM,
  NPI,
  VNPI,
  fnclccMit,
  iaslc,
  nottGrade,
  nottMitCuts,
  nottMitScore,
  npi,
  npiGroup,
  vnpi
};
