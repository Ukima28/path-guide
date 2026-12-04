// Ported from MORPHEOS apps/web/test/tools.test.ts (commit 5c275bb): types stripped by esbuild,
// same cases and expected values. Run by tests/test_tools_calc.py (node --test).
import { test } from "node:test";
import assert from "node:assert/strict";
import { fieldArea, fieldDiameter, fieldsFor, fmtN, num, per100, perMm2, plural } from "../../site/js/tools/calc.js";
const near = (a, b, eps = 1e-3) => assert.ok(Math.abs(a - b) < eps, `${a} ≉ ${b}`);
test("поле зору: FN 22 / 40× = 0,55 мм, 0,2376 мм²; FN 18 → 0,159 мм²", () => {
  near(fieldDiameter(22, 40), 0.55);
  near(fieldArea(0.55), 0.2376);
  near(fieldArea(fieldDiameter(18, 40)), 0.159);
  near(fieldDiameter(22, 40, 1.25), 0.44);
  near(fieldArea(1), 0.7854);
});
test("скільки полів: округлення вгору, точне кратне — без зайвого поля", () => {
  assert.equal(fieldsFor(2, 0.2376), 9);
  assert.equal(fieldsFor(5, 0.2376), 22);
  assert.equal(fieldsFor(1.734, 0.1734), 10);
  near(perMm2(10, 10, 0.2), 5);
});
test("числа: кома й крапка, українське форматування, множина", () => {
  assert.equal(num("0,55"), 0.55);
  assert.equal(num(" 3.5 "), 3.5);
  assert.equal(num(""), null);
  assert.equal(num("abc"), null);
  assert.equal(fmtN(0.2376, 3), "0,238");
  assert.deepEqual(
    [1, 2, 5, 11, 21, 22, 25].map((n) => plural(n, ["клітину", "клітини", "клітин"])),
    ["клітину", "клітини", "клітин", "клітин", "клітину", "клітини", "клітин"]
  );
  assert.equal(per100(30, 100), 30);
  assert.equal(per100(3, 0), null);
});
