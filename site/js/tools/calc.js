// Ported from MORPHEOS apps/web/src/tools/calc.ts (commit 5c275bb): types stripped by esbuild,
// code and Ukrainian wording unchanged. Do not edit by hand; re-port from MORPHEOS.
function num(s) {
  const t = s.trim().replace(",", ".");
  if (!t) return null;
  const n = Number(t);
  return Number.isFinite(n) ? n : null;
}
const fmtN = (x, d = 2) => x.toLocaleString("uk-UA", { maximumFractionDigits: d, useGrouping: false });
function plural(n, [one, few, many]) {
  const a = Math.abs(n) % 100, b = a % 10;
  return a > 10 && a < 20 ? many : b === 1 ? one : b >= 2 && b <= 4 ? few : many;
}
const pct = (part, whole, d = 1) => whole > 0 ? `${fmtN(part / whole * 100, d)} %` : "—";
const fieldDiameter = (fn, objective, tube = 1) => fn / (objective * tube);
const fieldArea = (diameter) => Math.PI * diameter * diameter / 4;
const fieldsFor = (target, area) => Math.ceil(target / area - 1e-9);
const perMm2 = (n, k, area) => n / (k * area);
const per100 = (a, b) => b > 0 ? a / b * 100 : null;
export {
  fieldArea,
  fieldDiameter,
  fieldsFor,
  fmtN,
  num,
  pct,
  per100,
  perMm2,
  plural
};
