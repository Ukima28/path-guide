// Ported from MORPHEOS apps/web/test/ihc.test.ts (commit 5c275bb): types stripped by esbuild,
// same cases and expected values. Run by tests/test_tools_calc.py (node --test).
import { test } from "node:test";
import assert from "node:assert/strict";
import { allred, allredPS, cps, endoClass, erprCategory, her2BreastIhc, her2Crc, her2GastricResection, hScore, ishFinal, ishGroup, ki67, mmrInterpret, netGradeKi67, netGradeMit, p53Pattern, round5, tps, tpsBand } from "../../site/js/tools/ihc.js";
test("H-score", () => {
  assert.equal(hScore(10, 20, 30), 140);
  assert.equal(hScore(0, 0, 100), 300);
});
test("Allred і категорії ER/PR (ASCO/CAP 2020)", () => {
  assert.deepEqual([0, 0.5, 1, 10, 11, 33, 34, 66, 67, 100].map(allredPS), [0, 1, 2, 2, 3, 3, 4, 4, 5, 5]);
  assert.equal(allred(0, 3), 0);
  assert.equal(allred(5, 1), 3);
  assert.equal(allred(90, 3), 8);
  assert.deepEqual([0.5, 1, 10, 11].map((p) => erprCategory("ER", p)), ["neg", "low", "low", "pos"]);
  assert.equal(erprCategory("PR", 5), "pos");
});
test("Ki-67 і ступінь НЕП (WHO 2019)", () => {
  assert.equal(ki67(25, 500), 5);
  assert.equal(ki67(1, 0), null);
  assert.deepEqual([2.9, 3, 20, 20.1].map(netGradeKi67), [1, 2, 2, 3]);
  assert.deepEqual([1, 2, 20, 21].map(netGradeMit), [1, 2, 2, 3]);
});
test("PD-L1: TPS, CPS з обмеженням 100", () => {
  assert.equal(tps(30, 200), 15);
  assert.equal(cps(30, 20, 200), 25);
  assert.equal(cps(150, 100, 200), 100);
  assert.deepEqual([0.5, 1, 49, 50].map(tpsBand), ["< 1 %", "1–49 %", "1–49 %", "≥ 50 %"]);
});
test("HER2 ІГХ: молочна залоза, шлунок, кишка", () => {
  assert.equal(her2BreastIhc(11, 0, 0), "3+");
  assert.equal(her2BreastIhc(5, 0, 0), "2+");
  assert.equal(her2BreastIhc(0, 15, 0), "2+");
  assert.equal(her2BreastIhc(0, 0, 30), "1+");
  assert.equal(her2BreastIhc(0, 0, 5), "0+");
  assert.equal(her2BreastIhc(0, 0, 0), "0");
  assert.equal(her2GastricResection(10, 0, 0), "3+");
  assert.equal(her2GastricResection(5, 5, 0), "2+");
  assert.equal(her2GastricResection(0, 0, 9), "0");
  assert.equal(her2Crc(50, 0), "pos");
  assert.equal(her2Crc(20, 40), "ish");
  assert.equal(her2Crc(10, 10), "neg");
});
test("HER2 ISH: групи 1–5 і підсумок з ІГХ", () => {
  assert.deepEqual([[2.2, 5], [2.2, 3.5], [1.5, 7], [1.5, 4.5], [1.5, 3]].map(([r, h]) => ishGroup(r, h)), [1, 2, 3, 4, 5]);
  assert.equal(ishFinal(1, null, false).status, "pos");
  assert.equal(ishFinal(3, null, false).status, "pending");
  assert.equal(ishFinal(3, "3+", false).status, "pos");
  assert.equal(ishFinal(2, "1+", false).status, "neg");
  assert.equal(ishFinal(3, "2+", false).status, "pending");
  assert.equal(ishFinal(3, "2+", true).status, "pos");
  assert.equal(ishFinal(4, "2+", true).status, "neg");
});
test("MMR: основні патерни", () => {
  const m = (MLH1, PMS2, MSH2, MSH6) => ({ MLH1, PMS2, MSH2, MSH6 });
  assert.equal(mmrInterpret(m("kept", "kept", "kept", "kept"), "crc").status, "pMMR");
  const r = mmrInterpret(m("lost", "lost", "kept", "kept"), "crc");
  assert.equal(r.status, "dMMR");
  assert.match(r.next[0], /BRAF/);
  assert.match(mmrInterpret(m("lost", "lost", "kept", "kept"), "endo").next[0], /метилювання/);
  assert.equal(mmrInterpret(m("kept", "kept", "lost", "lost"), "crc").pattern, "Втрата MSH2 і MSH6");
  assert.equal(mmrInterpret(m("kept", "lost", "kept", "kept"), "crc").pattern, "Ізольована втрата PMS2");
  assert.equal(mmrInterpret(m("kept", "kept", "kept", "lost"), "crc").pattern, "Ізольована втрата MSH6");
  assert.equal(mmrInterpret(m("na", "kept", "na", "kept"), "crc").status, "pMMR");
  assert.match(mmrInterpret(m("na", "lost", "na", "kept"), "crc").next[0], /MLH1/);
  assert.equal(mmrInterpret(m("lost", "kept", "kept", "kept"), "crc").status, "unclear");
  assert.equal(mmrInterpret(m("sub", "kept", "kept", "kept"), "crc").status, "unclear");
  assert.equal(mmrInterpret(m("kept", "na", "kept", "na"), "crc").status, "incomplete");
});
test("p53: патерни", () => {
  const b = { strong: 30, anyNuclear: true, cytoplasmic: false, control: true, abnormalArea: 100 };
  assert.equal(p53Pattern(b).kind, "wt");
  assert.equal(p53Pattern({ ...b, strong: 85 }).kind, "over");
  assert.equal(p53Pattern({ ...b, strong: 0, anyNuclear: false }).kind, "null");
  assert.equal(p53Pattern({ ...b, strong: 0, anyNuclear: false, control: false }).kind, "invalid");
  assert.equal(p53Pattern({ ...b, cytoplasmic: true }).kind, "cyto");
  assert.deepEqual(p53Pattern({ ...b, strong: 90, abnormalArea: 40 }), { kind: "over", subclonal: true });
  assert.equal(p53Pattern({ ...b, strong: 90, abnormalArea: 5 }).kind, "wt");
});
test("Молекулярна класифікація ендометрія", () => {
  assert.equal(endoClass("yes", "yes", "yes").cls, "POLEmut");
  assert.equal(endoClass("no", "yes", "yes").cls, "MMRd");
  assert.equal(endoClass("no", "no", "yes").cls, "p53abn");
  assert.equal(endoClass("no", "no", "no").cls, "NSMP");
  assert.equal(endoClass("na", "no", "no").cls, "NSMP");
  assert.notEqual(endoClass("na", "no", "no").caveat, "");
  assert.equal(endoClass("na", "na", "no").cls, null);
});
test("TILs: округлення до 5", () => {
  assert.deepEqual([12, 13, 47.4, 47.6].map(round5), [10, 15, 45, 50]);
});
