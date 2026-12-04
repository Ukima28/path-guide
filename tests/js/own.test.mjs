// Path Guide's own tools (docs/plans/step-14-own-tools.md): every threshold below / at / above.
import assert from "node:assert/strict";
import { test } from "node:test";
import { adrenal, breastLn, meningioma, phMitLevel, phyllodes, uterineSmt } from "../../site/js/tools/defs-own.js";

const F = (...ks) => Object.fromEntries(ks.map((k) => [k, true]));

test("Weiss: 3 of 9 is carcinoma, 2 is not; mitoses count only above 5 per 10 mm²", () => {
  assert.equal(adrenal("weiss", F("nec", "cap"), 5, null, null).ca, false);
  assert.equal(adrenal("weiss", F("nec", "cap"), 5, null, null).score, 2);
  assert.equal(adrenal("weiss", F("nec", "cap"), 6, null, null).score, 3);
  assert.equal(adrenal("weiss", F("nec", "cap"), 6, null, null).ca, true);
  assert.equal(adrenal("weiss", F("grade", "atyp", "nec", "diff", "clear", "cap", "ven", "sin"), 9, null, null).score, 9);
});

test("modified Weiss: mitoses and clear cells weigh 2; 3 is carcinoma", () => {
  assert.equal(adrenal("mweiss", F("clear"), 5, null, null).score, 2);
  assert.equal(adrenal("mweiss", F("clear"), 5, null, null).ca, false);
  assert.equal(adrenal("mweiss", F("clear", "nec"), 5, null, null).ca, true);
  assert.equal(adrenal("mweiss", F("clear", "nec", "atyp", "cap"), 6, null, null).score, 7);
  // features outside the modified system do not count
  assert.equal(adrenal("mweiss", F("ven", "sin", "grade"), null, null, null).score, 0);
});

test("Lin-Weiss-Bisceglia: any major is carcinoma, only minor is uncertain, none is adenoma", () => {
  assert.equal(adrenal("lwb", {}, 5, null, null).cat, "ad");
  assert.equal(adrenal("lwb", F("big"), 5, null, null).cat, "ump");
  assert.equal(adrenal("lwb", F("big", "nec", "cap", "sin"), 5, null, null).cat, "ump");
  assert.equal(adrenal("lwb", {}, 6, null, null).cat, "ca");
  assert.equal(adrenal("lwb", F("ven"), null, null, null).cat, "ca");
  assert.equal(adrenal("lwb", F("atyp"), null, null, null).cat, "ca");
});

test("Wieneke: <=2 benign, 3 uncertain, >=4 malignant; mitoses > 15 per 4 mm²", () => {
  assert.equal(adrenal("wieneke", F("w400", "s105"), null, 15, null).cat, "ben");
  assert.equal(adrenal("wieneke", F("w400", "s105"), null, 16, null).cat, "ump");
  assert.equal(adrenal("wieneke", F("w400", "s105", "nec"), null, 16, null).cat, "ca");
  assert.equal(adrenal("wieneke", F("w400", "s105", "ext", "vc", "vasc", "cap", "nec", "atyp"), null, 16, null).score, 9);
});

test("reticulin: altered framework plus one of mitoses > 5, necrosis, vascular invasion", () => {
  assert.equal(adrenal("reticulin", F("ret"), 5, null, null).ca, false);
  assert.equal(adrenal("reticulin", F("ret"), 6, null, null).ca, true);
  assert.equal(adrenal("reticulin", F("ret", "nec"), null, null, null).ca, true);
  assert.equal(adrenal("reticulin", F("ret", "vasc"), null, null, null).ca, true);
  assert.equal(adrenal("reticulin", F("nec", "vasc"), 9, null, null).ca, false);
});

test("Helsinki: 3 x mitoses + 5 x necrosis + Ki-67; > 8.5 carcinoma, > 17 adverse", () => {
  assert.equal(adrenal("helsinki", {}, 3, null, 5).score, 5);
  assert.equal(adrenal("helsinki", {}, 3, null, null), null);
  assert.equal(adrenal("helsinki", F("nec"), 3, null, 3.5).score, 8.5);
  assert.equal(adrenal("helsinki", F("nec"), 3, null, 3.5).ca, false);
  assert.equal(adrenal("helsinki", F("nec"), 3, null, 3.6).ca, true);
  assert.equal(adrenal("helsinki", F("nec"), 6, null, 9).score, 17);
  assert.equal(adrenal("helsinki", F("nec"), 6, null, 9).adverse, false);
  assert.equal(adrenal("helsinki", F("nec"), 6, null, 9.1).adverse, true);
});

test("phyllodes: mitoses per mm² levels at 2.5 and 5", () => {
  assert.deepEqual([2.4, 2.5, 4.9, 5, 5.1].map(phMitLevel), [0, 1, 1, 2, 2]);
});

test("phyllodes: all benign, all malignant, mixed is borderline, heterologous is malignant", () => {
  assert.equal(phyllodes([0, 0, 0, 0, 0], false), "ben");
  assert.equal(phyllodes([2, 2, 2, 2, 2], false), "mal");
  assert.equal(phyllodes([2, 2, 2, 2, 1], false), "bord");
  assert.equal(phyllodes([0, 0, 0, 1, 0], false), "bord");
  assert.equal(phyllodes([0, 0, 0, 0, 0], true), "mal");
});

test("uterine: leiomyosarcoma needs 2 of 3 (atypia, >= 10 mitoses per 2 mm², tumour cell necrosis)", () => {
  assert.equal(uterineSmt(3, 9, 0), "stump");
  assert.equal(uterineSmt(3, 10, 0), "lms");
  assert.equal(uterineSmt(3, 0, 1), "lms");
  assert.equal(uterineSmt(0, 10, 1), "lms");
  assert.equal(uterineSmt(2, 10, 1), "lms");
  assert.equal(uterineSmt(3, 4, 2), "other"); // necrosis of uncertain type does not count for LMS
});

test("uterine: STUMP combinations and their edges", () => {
  // atypia + 5-9 mitoses, no necrosis
  assert.equal(uterineSmt(1, 4, 0), "none");
  assert.equal(uterineSmt(1, 5, 0), "stump");
  assert.equal(uterineSmt(2, 9, 0), "stump");
  assert.equal(uterineSmt(1, 10, 0), "other");
  // bland with necrosis (tumour cell or uncertain type)
  assert.equal(uterineSmt(0, 0, 1), "stump");
  assert.equal(uterineSmt(0, 9, 2), "stump");
  // bland, no necrosis, >= 15 mitoses
  assert.equal(uterineSmt(0, 14, 0), "none");
  assert.equal(uterineSmt(0, 15, 0), "stump");
  // atypia with necrosis that is not 2 of 3
  assert.equal(uterineSmt(1, 2, 1), "other");
});

test("meningioma: mitoses 4 and 20 per 1.6 mm²", () => {
  const g = (mit, o = {}) => meningioma({ mit, inv: false, sub: "", five: [], g3: [], ...o }).grade;
  assert.deepEqual([3, 4, 19, 20].map((m) => g(m)), [1, 2, 2, 3]);
  assert.equal(g(null), 1);
});

test("meningioma: other grade 2 and grade 3 criteria", () => {
  const g = (o) => meningioma({ mit: 0, inv: false, sub: "", five: [], g3: [], ...o }).grade;
  assert.equal(g({ five: ["a", "b"] }), 1);
  assert.equal(g({ five: ["a", "b", "c"] }), 2);
  assert.equal(g({ inv: true }), 2);
  assert.equal(g({ sub: "хордоїдна" }), 2);
  assert.equal(g({ g3: ["мутація промотора TERT"] }), 3);
  assert.equal(g({ inv: true, g3: ["x"] }), 3);
});

test("breast lymph node: 0.2 mm, 2 mm and 200 cells", () => {
  assert.deepEqual([0.1, 0.2, 0.21, 2, 2.1].map((s) => breastLn(s, false)), ["itc", "itc", "micro", "micro", "macro"]);
  assert.equal(breastLn(0.2, true), "micro");
  assert.equal(breastLn(2.5, true), "macro");
  assert.equal(breastLn(null, true), "micro");
  assert.equal(breastLn(null, false), null);
  assert.equal(breastLn(0, false), null);
});
