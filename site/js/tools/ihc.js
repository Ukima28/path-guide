// Ported from MORPHEOS apps/web/src/tools/ihc.ts (commit 5c275bb): types stripped by esbuild,
// code and Ukrainian wording unchanged. Do not edit by hand; re-port from MORPHEOS.
const hScore = (weak, moderate, strong) => weak + 2 * moderate + 3 * strong;
function allredPS(p) {
  if (p <= 0) return 0;
  if (p < 1) return 1;
  if (p <= 10) return 2;
  if (p <= 100 / 3) return 3;
  if (p <= 200 / 3) return 4;
  return 5;
}
const allred = (p, i) => p <= 0 || i === 0 ? 0 : allredPS(p) + i;
function erprCategory(marker, p) {
  if (p < 1) return "neg";
  if (marker === "ER" && p <= 10) return "low";
  return "pos";
}
const ki67 = (pos, total) => total > 0 ? pos / total * 100 : null;
const netGradeKi67 = (k) => k < 3 ? 1 : k <= 20 ? 2 : 3;
const netGradeMit = (m) => m < 2 ? 1 : m <= 20 ? 2 : 3;
const tps = (tcPos, tc) => tc > 0 ? tcPos / tc * 100 : null;
const cps = (tcPos, icPos, tc) => tc > 0 ? Math.min(100, (tcPos + icPos) / tc * 100) : null;
const PD_INDICATIONS = [
  { id: "", name: "Без порогів (лише розрахунок)", cuts: [] },
  { id: "nsclc", name: "Недрібноклітинний рак легені", cuts: [
    { score: "TPS", cut: 1, clone: "22C3 / SP263 / 28-8", note: "PD-L1-позитивний" },
    { score: "TPS", cut: 50, clone: "22C3 / SP263", note: "висока експресія" }
  ] },
  { id: "hnscc", name: "Плоскоклітинний рак голови й шиї", cuts: [
    { score: "CPS", cut: 1, clone: "22C3", note: "пембролізумаб" },
    { score: "CPS", cut: 20, clone: "22C3", note: "висока експресія" }
  ] },
  { id: "gastric", name: "Аденокарцинома шлунка й стравохідно-шлункового переходу", cuts: [
    { score: "CPS", cut: 1, clone: "22C3 / 28-8", note: "пембролізумаб, ніволумаб" },
    { score: "CPS", cut: 5, clone: "28-8", note: "ніволумаб" },
    { score: "CPS", cut: 10, clone: "22C3", note: "" },
    { score: "TAP", cut: 5, clone: "SP263", note: "тислелізумаб" }
  ] },
  { id: "esophagus", name: "Рак стравоходу", cuts: [
    { score: "CPS", cut: 10, clone: "22C3", note: "пембролізумаб" },
    { score: "TPS", cut: 1, clone: "28-8", note: "ніволумаб, плоскоклітинний рак (TC ≥ 1 %)" }
  ] },
  { id: "cervix", name: "Рак шийки матки", cuts: [{ score: "CPS", cut: 1, clone: "22C3", note: "пембролізумаб" }] },
  { id: "tnbc", name: "Тричі негативний рак молочної залози", cuts: [
    { score: "CPS", cut: 10, clone: "22C3", note: "пембролізумаб" },
    { score: "IC", cut: 1, clone: "SP142", note: "атезолізумаб" }
  ] },
  { id: "urothelial", name: "Уротеліальна карцинома", cuts: [
    { score: "CPS", cut: 10, clone: "22C3", note: "пембролізумаб, пацієнти, яким не можна цисплатин" },
    { score: "IC", cut: 5, clone: "SP142", note: "атезолізумаб" }
  ] }
];
const tpsBand = (t) => t < 1 ? "< 1 %" : t < 50 ? "1–49 %" : "≥ 50 %";
function her2BreastIhc(ci, cwm, inc) {
  if (ci > 10) return "3+";
  if (ci + cwm > 10 || ci > 0) return "2+";
  if (cwm + inc > 10) return "1+";
  if (cwm + inc > 0) return "0+";
  return "0";
}
function her2GastricResection(strong, mod, faint) {
  if (strong >= 10) return "3+";
  if (strong + mod >= 10) return "2+";
  if (strong + mod + faint >= 10) return "1+";
  return "0";
}
function her2Crc(s3, s2) {
  if (s3 >= 50) return "pos";
  if (s3 + s2 >= 50) return "ish";
  return "neg";
}
function ishGroup(ratio, her2) {
  if (ratio >= 2) return her2 >= 4 ? 1 : 2;
  if (her2 >= 6) return 3;
  if (her2 >= 4) return 4;
  return 5;
}
function ishFinal(g, ihc, recounted) {
  if (g === 1) return { status: "pos", text: "HER2-позитивний (ампліфікація)." };
  if (g === 5) return { status: "neg", text: "HER2-негативний (ампліфікації немає)." };
  if (!ihc) return { status: "pending", text: `Група ${g}: потрібна оцінка ІГХ на тому самому зразку.` };
  if (ihc === "3+") return { status: "pos", text: `Група ${g} з ІГХ 3+: HER2-позитивний.` };
  if (ihc !== "2+") return { status: "neg", text: `Група ${g} з ІГХ ${ihc === "0+" ? "0" : ihc}: HER2-негативний${g === 2 || g === 4 ? " (з коментарем)" : ""}.` };
  if (!recounted) return { status: "pending", text: `Група ${g} з ІГХ 2+: потрібен повторний сліпий підрахунок щонайменше 20 клітин другим спостерігачем у ділянці ІГХ 2+.` };
  return g === 3 ? { status: "pos", text: "Група 3 з ІГХ 2+, підтверджена повторним підрахунком: HER2-позитивний." } : { status: "neg", text: `Група ${g} з ІГХ 2+, підтверджена повторним підрахунком: HER2-негативний з коментарем${g === 4 ? " (невизначеність щодо користі анти-HER2 терапії)" : ""}.` };
}
function mmrInterpret(m, site) {
  const L = (k) => m[k] === "lost";
  const K = (k) => m[k] === "kept";
  const lostKeys = Object.keys(m).filter((k) => m[k] === "lost");
  const subKeys = Object.keys(m).filter((k) => m[k] === "sub");
  const mlh1Next = site === "crc" ? ["Дослідити BRAF V600E (або метилювання промотора MLH1): мутація BRAF / метилювання — ймовірно спорадична пухлина.", "Без мутації BRAF і без метилювання — консультація генетика, германінальне тестування (синдром Лінча)."] : site === "endo" ? ["Дослідити метилювання промотора MLH1 (BRAF при раку ендометрія неінформативний): метилювання — ймовірно спорадична пухлина.", "Без метилювання — консультація генетика, германінальне тестування (синдром Лінча)."] : ["Дослідити метилювання промотора MLH1; без метилювання — консультація генетика (синдром Лінча)."];
  if (subKeys.length && !lostKeys.length)
    return { status: "unclear", pattern: `Субклональна втрата ${subKeys.join(", ")}`, next: ["Субклональна втрата (найчастіше MLH1 через метилювання промотора) — описати у висновку й підтвердити тестуванням MSI (ПЛР / NGS)."] };
  if (L("PMS2") && m.MLH1 === "na") return { status: "dMMR", pattern: "Втрата PMS2", next: ["Дофарбувати MLH1: разом із PMS2 — патерн MLH1/PMS2, ізольовано — PMS2."] };
  if (L("MSH6") && m.MSH2 === "na") return { status: "dMMR", pattern: "Втрата MSH6", next: ["Дофарбувати MSH2: разом із MSH6 — патерн MSH2/MSH6, ізольовано — MSH6."] };
  if (lostKeys.length === 0) {
    if (K("PMS2") && K("MSH6"))
      return {
        status: "pMMR",
        pattern: m.MLH1 === "na" || m.MSH2 === "na" ? "PMS2 і MSH6 збережені (скринінг двома антитілами)" : "Експресію MLH1, PMS2, MSH2 і MSH6 збережено",
        next: ["MMR-сталий фенотип (pMMR). Не виключає синдром Лінча повністю (≈ 5–10 % германінальних мутацій зберігають антиген) — за високої клінічної підозри тестування MSI чи консультація генетика."]
      };
    const miss = Object.keys(m).filter((k) => m[k] === "na");
    return { status: "incomplete", pattern: "Досліджено не всі білки", next: [`Дофарбувати: ${miss.join(", ")} (мінімум — скринінг двома антитілами PMS2 і MSH6).`] };
  }
  const only = (...ks) => lostKeys.length === ks.length && ks.every(L);
  if (only("MLH1", "PMS2")) return { status: "dMMR", pattern: "Втрата MLH1 і PMS2", next: mlh1Next };
  if (only("MSH2", "MSH6")) return { status: "dMMR", pattern: "Втрата MSH2 і MSH6", next: ["Підозра на синдром Лінча (MSH2 чи EPCAM) — консультація генетика, германінальне тестування."] };
  if (only("MSH6")) return { status: "dMMR", pattern: "Ізольована втрата MSH6", next: ["Підозра на германінальну мутацію MSH6 — консультація генетика. Після неоад'ювантної терапії забарвлення MSH6 може слабшати — оцінювати обережно."] };
  if (only("PMS2")) return { status: "dMMR", pattern: "Ізольована втрата PMS2", next: ["Підозра на германінальну мутацію PMS2 (рідше — MLH1) — консультація генетика."] };
  if (only("MLH1")) return { status: "unclear", pattern: "Ізольована втрата MLH1 зі збереженим PMS2", next: ["Нетиповий патерн: перевірити забарвлення й контролі, повторити; підтвердити тестуванням MSI."] };
  if (only("MSH2")) return { status: "unclear", pattern: "Ізольована втрата MSH2 зі збереженим MSH6", next: ["Нетиповий патерн: перевірити забарвлення й контролі, повторити; підтвердити тестуванням MSI."] };
  return { status: "unclear", pattern: `Втрата ${lostKeys.join(", ")}`, next: ["Нетиповий патерн (втрата білків з різних пар): перевірити якість забарвлення й контролі, підтвердити тестуванням MSI / NGS, консультація генетика."] };
}
function p53Pattern(x) {
  const kind = x.cytoplasmic ? "cyto" : x.strong >= 80 ? "over" : !x.anyNuclear ? x.control ? "null" : "invalid" : "wt";
  if (kind === "wt" || kind === "invalid") return { kind, subclonal: false };
  if (x.abnormalArea < 10) return { kind: "wt", subclonal: false };
  return { kind, subclonal: x.abnormalArea < 100 };
}
function endoClass(pole, mmrd, p53abn) {
  if (pole === "yes") return { cls: "POLEmut", caveat: mmrd === "yes" || p53abn === "yes" ? "Множинний класифікатор: пухлини з патогенною мутацією POLE відносять до POLEmut незалежно від MMR і p53." : "" };
  if (mmrd === "yes") return { cls: "MMRd", caveat: p53abn === "yes" ? "Множинний класифікатор: MMRd з аберантним p53 відносять до MMRd." : "" };
  if (p53abn === "yes") return { cls: "p53abn", caveat: pole === "na" ? "POLE не досліджено: частина пухлин з аберантним p53 насправді POLEmut — для остаточної групи потрібен аналіз POLE." : "" };
  if (mmrd === "na" || p53abn === "na") return { cls: null, caveat: "Для класифікації потрібні щонайменше MMR (ІГХ) і p53 (ІГХ)." };
  if (pole === "na") return { cls: "NSMP", caveat: "POLE не досліджено: NSMP встановлюють після виключення мутації POLE; без аналізу — «ймовірно NSMP»." };
  return { cls: "NSMP", caveat: "" };
}
const mean = (xs) => xs.length ? xs.reduce((a, x) => a + x, 0) / xs.length : null;
const round5 = (x) => Math.round(x / 5) * 5;
export {
  PD_INDICATIONS,
  allred,
  allredPS,
  cps,
  endoClass,
  erprCategory,
  hScore,
  her2BreastIhc,
  her2Crc,
  her2GastricResection,
  ishFinal,
  ishGroup,
  ki67,
  mean,
  mmrInterpret,
  netGradeKi67,
  netGradeMit,
  p53Pattern,
  round5,
  tps,
  tpsBand
};
