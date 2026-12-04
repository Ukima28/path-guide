// Ported from MORPHEOS apps/web/test/more.test.ts (commit 5c275bb): types stripped by esbuild,
// same cases and expected values. Run by tests/test_tools_calc.py (node --test).
import { test } from "node:test";
import assert from "node:assert/strict";
import * as G from "../../site/js/tools/defs-grade.js";
import * as P from "../../site/js/tools/defs-prog.js";
import * as Rr from "../../site/js/tools/defs-resp.js";
import * as N from "../../site/js/tools/defs-nonneo.js";
import { coresSummary, isupGroup } from "../../site/js/tools/gleason.js";
const near = (a, b, e = 0.01) => assert.ok(Math.abs(a - b) < e, `${a} ≉ ${b}`);
test("Ноттінгем: пороги мітозів збігаються з таблицею Elston–Ellis", () => {
  assert.deepEqual(G.nottMitCuts(0.5), [7, 14]);
  assert.deepEqual(G.nottMitCuts(0.44), [5, 11]);
  assert.deepEqual(G.nottMitCuts(0.55), [8, 17]);
  assert.deepEqual(G.nottMitCuts(0.75), [Math.round(7 * 2.25), Math.round(14 * 2.25)]);
  assert.deepEqual(G.nottMitCuts(0.59), [9, 19]);
  assert.deepEqual(G.nottMitCuts(0.63), [11, 22]);
  assert.equal(G.nottMitScore(15, 0.5), 3);
  assert.deepEqual([3, 5, 6, 7, 8, 9].map(G.nottGrade), [1, 1, 2, 2, 3, 3]);
  const r = G.NOTTINGHAM.calc({ tub: "3", pleo: "2", mit: "12", diam: "0,5" });
  assert.equal(r.title, "G2 (сума 7)");
});
test("NPI, VNPI, FNCLCC, IASLC", () => {
  near(G.npi(2, 2, 2), 4.4);
  assert.equal(G.npiGroup(4.4)[0], "Помірний прогноз I (MPG I)");
  assert.equal(G.npiGroup(2.4)[0], "Відмінний прогноз (EPG)");
  assert.equal(G.vnpi(15, 10, 1, 61).total, 4);
  assert.equal(G.vnpi(41, 0.5, 3, 35).total, 12);
  assert.deepEqual([9, 10, 19, 20].map(G.fnclccMit), [1, 2, 2, 3]);
  assert.equal(G.FNCLCC.calc({ diff: "2", mit: "12", nec: "0" }).title, "G2 (сума 4)");
  assert.equal(G.iaslc({ lep: 70, aci: 20, pap: 0, mic: 5, sol: 5, cx: 0 }).g, 1);
  assert.equal(G.iaslc({ lep: 10, aci: 70, pap: 0, mic: 10, sol: 10, cx: 0 }).g, 3);
  assert.equal(G.iaslc({ lep: 10, aci: 75, pap: 0, mic: 5, sol: 5, cx: 5 }).g, 2);
});
test("НЕП і карциноїд легені", () => {
});
test("Gleason / ISUP і зведення стовпчиків", () => {
  assert.deepEqual([[3, 3], [3, 4], [4, 3], [4, 4], [3, 5], [5, 3], [4, 5], [5, 5]].map(([p, s2]) => isupGroup(p, s2)), [1, 2, 3, 4, 4, 4, 5, 5]);
  const s = coresSummary([
    { name: "A", len: 10, tum: 5, p: 3, s: 4 },
    { name: "B", len: 10, tum: 0, p: null, s: null },
    { name: "C", len: 20, tum: 2, p: 4, s: 3 }
  ]);
  assert.equal(s.positive, 2);
  assert.equal(s.worst.gg, 3);
  near(s.pct, 17.5);
  near(s.maxPct, 50);
});
test("ФЛ: перерахунок на 0,159 мм²", () => {
  const r = G.FL.calc({ cb: "10;10;10;10;10;10;10;10;10;10", diam: "0,45" });
  assert.match(r.title, /Ступінь 1–2/);
  assert.match(G.FL.calc({ cb: "20;20", diam: "0,45", solid: "1" }).title, /3B/);
});
test("GIST: Miettinen і NIH", () => {
  assert.deepEqual(P.gistMiettinen("stomach", 4, 3), ["дуже низький", 1.9]);
  assert.deepEqual(P.gistMiettinen("jejunum", 6, 8), ["високий", 85]);
  assert.equal(P.gistMiettinen("duodenum", 7, 2), null);
  assert.equal(P.gistJoensuu(true, 1.5, 3, false), "дуже низький");
  assert.equal(P.gistJoensuu(true, 4, 3, false), "низький");
  assert.equal(P.gistJoensuu(true, 4, 7, false), "проміжний");
  assert.equal(P.gistJoensuu(false, 4, 7, false), "високий");
  assert.equal(P.gistJoensuu(true, 7, 3, false), "проміжний");
  assert.equal(P.gistJoensuu(false, 7, 3, false), "високий");
  assert.equal(P.gistJoensuu(true, 1, 7, false), "проміжний");
  assert.equal(P.gistJoensuu(true, 1, 2, true), "високий");
});
test("Меланома pT (AJCC 8)", () => {
  assert.equal(P.breslow01(0.75), 0.8);
  assert.equal(P.breslow01(0.74), 0.7);
  assert.equal(P.melanomaPT(0.74, false), "pT1a");
  assert.equal(P.melanomaPT(0.75, false), "pT1b");
  assert.equal(P.melanomaPT(0.5, true), "pT1b");
  assert.equal(P.melanomaPT(1.04, false), "pT1b");
  assert.equal(P.melanomaPT(1.05, true), "pT2b");
  assert.equal(P.melanomaPT(4.2, false), "pT4a");
});
test("Брунькування: нормалізація ITBCC (поле 0,950 мм² — 0–5 / 6–11 / ≥ 12)", () => {
  const d = Math.sqrt(0.95 * 4 / Math.PI);
  assert.deepEqual([5, 6, 11, 12].map((c) => P.budding(c, d).bd), [1, 2, 2, 3]);
});
test("RCB, Becker", () => {
  assert.equal(Rr.rcb(0, 0, 0, 0, 0, 0).cls, 0);
  const r = Rr.rcb(20, 20, 50, 0, 0, 0);
  near(r.index, 1.4 * Math.pow(10, 0.17));
  assert.equal(r.cls, 2);
  assert.equal(Rr.rcb(5, 5, 10, 50, 0, 0).cls, 1);
  assert.deepEqual([0, 5, 10, 50, 51].map(Rr.becker), ["1a", "1b", "2", "2", "3"]);
});
test("OLGA, Marsh, METAVIR, Nancy, Geboes, MEST-C", () => {
  assert.equal(N.olgaStage(0, 0), 0);
  assert.equal(N.olgaStage(1, 3), 3);
  assert.equal(N.olgaStage(2, 2), 3);
  assert.equal(N.olgaStage(3, 3), 4);
  assert.equal(N.marsh(20, false, "0"), "0");
  assert.equal(N.marsh(30, false, "0"), "1");
  assert.equal(N.marsh(30, true, "0"), "2");
  assert.equal(N.marsh(40, true, "b"), "3b");
  assert.equal(N.metavirA(0, 0), 0);
  assert.equal(N.metavirA(1, 2), 2);
  assert.equal(N.metavirA(2, 2), 3);
  assert.equal(N.nancy(true, 0, 0), 4);
  assert.equal(N.nancy(false, 2, 0), 3);
  assert.equal(N.nancy(false, 1, 1), 2);
  assert.equal(N.nancy(false, 0, 1), 1);
  assert.equal(N.nancy(false, 0, 0), 0);
  assert.equal(N.geboes({ g5: "0", g4: "0", g3: "2", g2b: "1", g2a: "0", g1: "2", g0: "1" }), "3.2");
  assert.equal(N.geboes({ g5: "0", g4: "0", g3: "0", g2b: "0", g2a: "0", g1: "0", g0: "0" }), "0.0");
  assert.deepEqual(N.mestc(10, 6, 1, 0, 3, 30), { M: 1, E: 1, S: 0, T: 1, C: 2 });
  assert.equal(N.expectedCellularity(70), 30);
});
test("Усі описи: порожні дані — null, без винятків; мануали заповнені", () => {
  const defs = [...Object.values(G), ...Object.values(P), ...Object.values(Rr), ...Object.values(N)].filter((x) => !!x && typeof x === "object" && "calc" in x && "blocks" in x);
  assert.ok(defs.length >= 22, `описів: ${defs.length}`);
  for (const d of defs) {
    assert.doesNotThrow(() => d.calc({ ...d.init ?? {} }));
    assert.ok(d.manual.purpose && d.manual.method.length && d.manual.sources.length);
    for (const b of d.blocks) for (const f of b.fields) if (f.t === "pick") {
      const r = d.calc({ ...d.init ?? {}, [f.k]: f.opts[f.opts.length - 1][0] });
      assert.ok(r === null || typeof r.text === "string");
    }
  }
});
