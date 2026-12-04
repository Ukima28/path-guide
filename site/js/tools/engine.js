// Ported from MORPHEOS apps/web/src/tools/engine.ts (commit 5c275bb): types stripped by esbuild,
// code and Ukrainian wording unchanged. Do not edit by hand; re-port from MORPHEOS.
import { fmtN } from "./calc.js";
const n = (s) => {
  const t = (s ?? "").trim().replace(",", ".");
  if (!t) return null;
  const x = Number(t);
  return Number.isFinite(x) ? x : null;
};
const on = (s) => s === "1";
const list = (s) => (s ?? "").split(";").map((x) => n(x)).filter((x) => x != null);
const f1 = (x) => fmtN(x, 1);
const f2 = (x) => fmtN(x, 2);
const lab = (opts, v) => opts.find((o) => o[0] === v)?.[1] ?? "";
export {
  f1,
  f2,
  lab,
  list,
  n,
  on
};
