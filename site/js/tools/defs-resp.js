// Ported from MORPHEOS apps/web/src/tools/defs-resp.ts (commit 5c275bb): types stripped by esbuild,
// code and Ukrainian wording unchanged. Do not edit by hand; re-port from MORPHEOS.
import { f1, f2, lab, n, on } from "./engine.js";
function rcb(d1, d2, ca, cis, ln, dmet) {
  const dprim = Math.sqrt(d1 * d2);
  const finv = (1 - cis / 100) * (ca / 100);
  const index = 1.4 * Math.pow(finv * dprim, 0.17) + Math.pow(4 * (1 - Math.pow(0.75, ln)) * dmet, 0.17);
  const cls = index === 0 ? 0 : index <= 1.36 ? 1 : index <= 3.28 ? 2 : 3;
  return { index, cls };
}
const RCB = {
  blocks: [
    { title: "Ложе первинної пухлини", fields: [
      { k: "d1", t: "num", label: "Розмір ложа 1, мм" },
      { k: "d2", t: "num", label: "Розмір ложа 2, мм" },
      { k: "ca", t: "num", label: "Клітинність пухлини в ложі, %", hint: "Частка площі ложа, зайнята пухлиною (інвазивною й in situ)." },
      { k: "cis", t: "num", label: "Частка in situ серед пухлини, %" }
    ] },
    { title: "Лімфовузли", fields: [
      { k: "ln", t: "num", label: "Уражених лімфовузлів" },
      { k: "dmet", t: "num", label: "Найбільший метастаз, мм" }
    ] }
  ],
  calc: (v) => {
    const d1 = n(v.d1);
    const d2 = n(v.d2);
    const ca = n(v.ca);
    const cis = n(v.cis) ?? 0;
    const ln = n(v.ln) ?? 0;
    const dm = n(v.dmet) ?? 0;
    if (d1 == null || d2 == null || ca == null) return null;
    if (ln > 0 !== dm > 0) return { tone: "warn", title: "Перевірте вузли", sub: "Кількість уражених вузлів і розмір метастазу мають бути або обидва нульові, або обидва більші за нуль.", text: "" };
    const r = rcb(d1, d2, ca, cis, ln, dm);
    const names = ["RCB-0 (pCR)", "RCB-I", "RCB-II", "RCB-III"];
    return {
      tone: r.cls <= 1 ? "pos" : r.cls === 2 ? "warn" : "bad",
      title: names[r.cls],
      sub: `Індекс RCB ${f2(r.index)}`,
      text: `Залишкове пухлинне навантаження (RCB): індекс ${f2(r.index)}, клас ${names[r.cls]} (ложе ${f1(d1)}×${f1(d2)} мм, клітинність ${f1(ca)} %, in situ ${f1(cis)} %, уражених вузлів ${ln}${ln ? `, найбільший метастаз ${f1(dm)} мм` : ""}).`
    };
  },
  manual: {
    purpose: "Залишкове пухлинне навантаження (Residual Cancer Burden) після неоад'ювантної терапії раку молочної залози.",
    method: [
      "d_prim = √(d1 × d2) — розміри ложа пухлини, мм; f_inv = (1 − % in situ / 100) × (% клітинності / 100).",
      "RCB = 1,4 × (f_inv × d_prim)^0,17 + [4 × (1 − 0,75^LN) × d_met]^0,17, де LN — уражені вузли, d_met — найбільший метастаз, мм.",
      "Класи: RCB-0 (pCR) — 0; RCB-I — ≤ 1,36; RCB-II — 1,36–3,28; RCB-III — > 3,28."
    ],
    use: ["Клітинність — середня частка площі ложа, зайнята пухлиною, за всіма зрізами ложа."],
    sources: ["Symmans WF et al. Measurement of residual breast cancer burden to predict survival after neoadjuvant chemotherapy. J Clin Oncol. 2007;25:4414–4422.", "MD Anderson Cancer Center: Residual Cancer Burden Calculator."]
  }
};
const MP = [["1", "1 — без змін клітинності"], ["2", "2 — незначне зменшення (≤ 30 %)"], ["3", "3 — зменшення на 30–90 %"], ["4", "4 — зменшення > 90 %, лише невеликі гнізда"], ["5", "5 — інвазивної пухлини немає (in situ може бути)"]];
const MPN = [["", "Не оцінено"], ["A", "A — вузли без метастазів і без змін"], ["B", "B — метастази без ознак відповіді"], ["C", "C — метастази з ознаками відповіді"], ["D", "D — метастазів немає, є ознаки відповіді (фіброз)"]];
const MILLER_PAYNE = {
  blocks: [{ title: "Оцінка", fields: [
    { k: "g", t: "pick", label: "Первинна пухлина (порівняно з біопсією до лікування)", opts: MP },
    { k: "n", t: "pick", label: "Лімфовузли", opts: MPN }
  ] }],
  calc: (v) => {
    if (!v.g) return null;
    const g = Number(v.g);
    return {
      tone: g >= 4 ? "pos" : g === 3 ? "warn" : "bad",
      title: `Miller-Payne ${g}${v.n ? `, вузли ${v.n}` : ""}`,
      sub: lab(MP, v.g).slice(4),
      text: `Відповідь на неоад'ювантну терапію за Miller-Payne: ступінь ${g} (${lab(MP, v.g).slice(4)})${v.n ? `; лімфовузли — категорія ${v.n} (${lab(MPN, v.n).slice(4)})` : ""}.`
    };
  },
  manual: {
    purpose: "Ступінь відповіді раку молочної залози на неоад'ювантну хіміотерапію за зменшенням клітинності (Miller–Payne).",
    method: ["1 — без змін; 2 — зменшення клітинності ≤ 30 %; 3 — 30–90 %; 4 — > 90 %; 5 — інвазивної пухлини немає (протокова карцинома in situ може залишатися).", "Вузли: A — без метастазів і змін; B — метастази без відповіді; C — метастази з відповіддю; D — без метастазів, з ознаками відповіді."],
    limits: ["Потрібне порівняння з біопсією до лікування."],
    sources: ["Ogston KN et al. A new histological grading system to assess response of breast cancers to primary chemotherapy. Breast. 2003;12:320–327."]
  }
};
const CAP = [["0", "0 — повна: життєздатних пухлинних клітин немає"], ["1", "1 — майже повна: поодинокі клітини чи малі групи"], ["2", "2 — часткова: залишкова пухлина з явною регресією"], ["3", "3 — слабка чи відсутня: значна залишкова пухлина"]];
const MANDARD = [["1", "TRG1 — повна регресія, фіброз без пухлини"], ["2", "TRG2 — поодинокі пухлинні клітини у фіброзі"], ["3", "TRG3 — більше пухлинних клітин, переважає фіброз"], ["4", "TRG4 — пухлина переважає над фіброзом"], ["5", "TRG5 — регресивних змін немає"]];
const becker = (pct) => pct === 0 ? "1a" : pct < 10 ? "1b" : pct <= 50 ? "2" : "3";
const TRG = {
  init: { sys: "cap" },
  blocks: [{ title: "Оцінка", fields: [
    { k: "sys", t: "pick", label: "Система", opts: [["cap", "CAP (Ryan), пряма кишка"], ["mandard", "Mandard, стравохід"], ["becker", "Becker, шлунок"]] },
    { k: "cap", t: "pick", label: "Залишкова пухлина", opts: CAP, when: (v) => v.sys === "cap" },
    { k: "mandard", t: "pick", label: "Залишкова пухлина", opts: MANDARD, when: (v) => v.sys === "mandard" },
    { k: "pct", t: "num", label: "Залишкова пухлина, % ложа", when: (v) => v.sys === "becker" }
  ] }],
  calc: (v) => {
    if (v.sys === "cap" && v.cap) {
      const g = Number(v.cap);
      return { tone: g <= 1 ? "pos" : g === 2 ? "warn" : "bad", title: `TRG ${g} (CAP)`, sub: lab(CAP, v.cap).slice(4), text: `Ступінь регресії пухлини за CAP (модифікація Ryan): ${g} — ${lab(CAP, v.cap).slice(4)}.` };
    }
    if (v.sys === "mandard" && v.mandard) {
      const g = Number(v.mandard);
      return { tone: g <= 2 ? "pos" : g === 3 ? "warn" : "bad", title: `TRG${g} (Mandard)`, sub: lab(MANDARD, v.mandard).slice(7), text: `Ступінь регресії пухлини за Mandard: TRG${g} — ${lab(MANDARD, v.mandard).slice(7)}.` };
    }
    const p = n(v.pct);
    if (v.sys === "becker" && p != null) {
      const g = becker(p);
      return { tone: g.startsWith("1") ? "pos" : g === "2" ? "warn" : "bad", title: `Becker ${g}`, sub: `Залишкова пухлина ${f1(p)} % ложа`, text: `Ступінь регресії пухлини за Becker: ${g} (залишкова пухлина ${f1(p)} % ложа пухлини).` };
    }
    return null;
  },
  manual: {
    purpose: "Ступінь регресії пухлини (TRG) після неоад'ювантної терапії шлунково-кишкових карцином.",
    method: [
      "CAP (модифікація Ryan), пряма кишка: 0 — немає життєздатних клітин; 1 — поодинокі клітини чи малі групи; 2 — залишкова пухлина з явною регресією; 3 — значна залишкова пухлина без явної регресії.",
      "Mandard, стравохід: TRG1 — повна регресія; TRG2 — поодинокі клітини; TRG3 — більше клітин, переважає фіброз; TRG4 — пухлина переважає; TRG5 — без регресії.",
      "Becker, шлунок: 1a — 0 % залишкової пухлини; 1b — < 10 %; 2 — 10–50 %; 3 — > 50 % ложа."
    ],
    limits: ["Ацелюлярні озера муцину не вважають залишковою пухлиною.", "Оцінюють лише первинну пухлину; вузли — окремо."],
    sources: ["Ryan R et al. Pathological response following long-course neoadjuvant chemoradiotherapy for locally advanced rectal cancer. Histopathology. 2005;47:141–146.", "Mandard AM et al. Pathologic assessment of tumor regression after preoperative chemoradiotherapy of esophageal carcinoma. Cancer. 1994;73:2680–2686.", "Becker K et al. Histomorphology and grading of regression in gastric carcinoma treated with neoadjuvant chemotherapy. Cancer. 2003;98:1521–1530.", "CAP Protocol: Colon and Rectum."]
  }
};
const CRS_O = [["1", "CRS 1 — відповіді немає чи мінімальна"], ["2", "CRS 2 — помітна відповідь, пухлина легко виявляється"], ["3", "CRS 3 — повна чи майже повна відповідь"]];
const CRS = {
  blocks: [{ title: "Сальник", fields: [
    { k: "g", t: "pick", label: "Відповідь у сальнику (ділянка найменшої регресії)", opts: CRS_O },
    { k: "adnex", t: "check", label: "Оцінено лише придатки (сальник не досліджено)" }
  ] }],
  calc: (v) => {
    if (!v.g) return null;
    const g = Number(v.g);
    return {
      tone: g === 3 ? "pos" : g === 2 ? "warn" : "bad",
      title: `CRS ${g}`,
      sub: lab(CRS_O, v.g).slice(8),
      warn: on(v.adnex) ? ["CRS валідовано для сальника; в яєчниках відтворюваність і прогностичне значення нижчі."] : void 0,
      notes: g === 3 ? ["CRS 3 асоціюється з довшою виживаністю без прогресування; доцільне тестування BRCA/HRD незалежно від CRS."] : void 0,
      text: `Оцінка відповіді на хіміотерапію (CRS, Böhm): ${g} — ${lab(CRS_O, v.g).slice(8)}${on(v.adnex) ? " (за придатками)" : " (за сальником)"}.`
    };
  },
  manual: {
    purpose: "Chemotherapy response score (Böhm) для високосерозної карциноми яєчника, труби, очеревини після неоад'ювантної хіміотерапії.",
    method: [
      "Оцінюють один блок сальника з найменшою регресією.",
      "CRS 1 — переважно життєздатна пухлина з мінімальними фіброзно-запальними змінами регресії.",
      "CRS 2 — мультифокальна чи дифузна регресія з життєздатною пухлиною від пластів до вузлів.",
      "CRS 3 — пухлини немає або мінімальні розсіяні вогнища (поодинокі клітини, групи, вузли ≤ 2 мм)."
    ],
    sources: ["Böhm S et al. Chemotherapy response score: development and validation of a system to quantify histopathologic response to neoadjuvant chemotherapy in tubo-ovarian high-grade serous carcinoma. J Clin Oncol. 2015;33:2457–2463.", "ICCR Dataset: Ovary, Fallopian Tube and Primary Peritoneal Carcinoma."]
  }
};
export {
  CRS,
  MILLER_PAYNE,
  RCB,
  TRG,
  becker,
  rcb
};
