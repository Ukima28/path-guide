// Ported from MORPHEOS apps/web/src/tools/gleason.ts (commit 5c275bb): types stripped by esbuild,
// code and Ukrainian wording unchanged. Do not edit by hand; re-port from MORPHEOS.
function isupGroup(p, s) {
  const sum = p + s;
  if (sum <= 6) return 1;
  if (sum === 7) return p === 3 ? 2 : 3;
  if (sum === 8) return 4;
  return 5;
}
function coresSummary(cores) {
  const withLen = cores.filter((c) => c.len != null && c.len > 0);
  const pos = cores.filter((c) => (c.tum ?? 0) > 0 || c.p && c.s);
  const graded = pos.filter((c) => c.p && c.s).map((c) => ({ ...c, gg: isupGroup(c.p, c.s) }));
  const worst = graded.reduce((a, c) => !a || c.gg > a.gg || c.gg === a.gg && c.p + c.s > a.p + a.s ? c : a, null);
  const len = withLen.reduce((a, c) => a + c.len, 0);
  const tum = cores.reduce((a, c) => a + (c.tum ?? 0), 0);
  const maxPct = withLen.reduce((a, c) => Math.max(a, (c.tum ?? 0) / c.len * 100), 0);
  return { total: cores.length, positive: pos.length, worst, len, tum, pct: len > 0 ? tum / len * 100 : null, maxPct: withLen.length ? maxPct : null };
}
export {
  coresSummary,
  isupGroup
};
