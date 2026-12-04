// Microscope profiles, ported from MORPHEOS apps/web/src/tools/store.ts (commit 5c275bb).
// Kept in this browser only (localStorage "tools.scopes"); the active profile is used by
// "Поля зору ↔ мм²".
import { fieldArea, fieldDiameter } from "./calc.js";
import { load } from "./ui.js";

const STD_OBJ = [4, 10, 20, 40, 60, 100];
export const newScope = (n) => ({
  id: `m${Date.now()}`,
  name: n ? `Мікроскоп ${n + 1}` : "Мій мікроскоп",
  fn: "22",
  tube: "1",
  objectives: STD_OBJ.map((mag) => ({ mag, measured: "" })),
});
export const scopesInit = () => {
  const s = newScope(0);
  return { list: [s], active: s.id };
};
export const STORE_SCOPES = ["scopes", scopesInit];
export const loadScopes = () => load("scopes", scopesInit);

/** Field of an objective: the measured diameter if given, else FN / (objective × tube). */
export function scopeField(s, o) {
  const p = (x) => {
    const n = Number(x.trim().replace(",", "."));
    return Number.isFinite(n) && n > 0 ? n : null;
  };
  const m = p(o.measured);
  const fn = p(s.fn);
  const tube = p(s.tube) ?? 1;
  const d = m ?? (fn ? fieldDiameter(fn, o.mag, tube) : null);
  return d ? { d, area: fieldArea(d), measured: m != null } : null;
}
export const activeScope = (s) => s.list.find((x) => x.id === s.active) ?? s.list[0];
