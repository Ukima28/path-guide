// "PD-L1", ported from MORPHEOS apps/web/src/tools/Pdl1.tsx (commit 5c275bb): TPS and CPS (by a
// count or as a percentage estimate), TAP and IC (by area); thresholds by indication.
import { fmtN, num } from "./calc.js";
import { PD_INDICATIONS, cps, tps, tpsBand } from "./ihc.js";
import { block, esc, field, fieldDiv, kv, mount, numIn, resultText, seg, select } from "./ui.js";

export default function pdl1(root) {
  mount(root, {
    stores: { s: ["pdl1", () => ({ ind: "", mode: "count", tcPos: "", icPos: "", tc: "", tpsPct: "", ic100: "", tap: "", icArea: "" })] },
    view: ({ s: st }) => {
      const ind = PD_INDICATIONS.find((x) => x.id === st.ind) ?? PD_INDICATIONS[0];
      const n = (s) => {
        const x = num(s);
        return x != null && x >= 0 ? x : null;
      };
      let T = null;
      let C = null;
      const tc = n(st.tc);
      if (st.mode === "count") {
        const a = n(st.tcPos);
        const b = n(st.icPos) ?? 0;
        if (a != null && tc) {
          T = tps(a, tc);
          C = cps(a, b, tc);
        }
      } else {
        const t = n(st.tpsPct);
        const i = n(st.ic100) ?? 0;
        if (t != null && t <= 100) {
          T = t;
          C = Math.min(100, t + i);
        }
      }
      const tooMuch = st.mode === "count" && n(st.tcPos) != null && tc != null && n(st.tcPos) > tc;
      const vals = { TPS: tooMuch ? null : T, CPS: tooMuch ? null : C, TAP: n(st.tap), IC: n(st.icArea) };
      // One decimal: rounding to a whole number could cross a threshold (CPS 9,6 ≠ 10).
      const show = (s, v) => (s === "CPS" ? fmtN(v, 1) : `${fmtN(v, 1)} %`);
      const cuts = ind.cuts.map((c) => ({ ...c, v: vals[c.score] }));
      const SC = ["TPS", "CPS", "TAP", "IC"];
      const parts = SC.filter((s) => vals[s] != null).map((s) => `${s} ${show(s, vals[s])}`);
      const text = parts.length
        ? `PD-L1: ${parts.join(", ")}${st.mode === "count" && tc ? ` (оцінено ${fmtN(tc, 0)} життєздатних пухлинних клітин)` : ""}.` +
          (ind.id === "nsclc" && vals.TPS != null ? ` Категорія TPS: ${tpsBand(vals.TPS)}.` : "") +
          (cuts.some((c) => c.v != null) ? ` ${cuts.filter((c) => c.v != null).map((c) => `${c.score} ${c.v >= c.cut ? "≥" : "<"} ${c.cut}${c.score === "CPS" ? "" : " %"} (${c.clone})`).join("; ")}.` : "")
        : "";
      const inputs = st.mode === "count"
        ? `<div class="fgrid g3">` +
            field("PD-L1+ пухлинних клітин", numIn("s.tcPos", st.tcPos), "Часткове чи повне мембранне забарвлення будь-якої інтенсивності.") +
            field("PD-L1+ лімфоцитів і макрофагів", numIn("s.icPos", st.icPos), "Лише для CPS: мембранне й/або цитоплазматичне, у межах пухлини й прилеглої строми.") +
            field("Усього життєздатних пухлинних клітин", numIn("s.tc", st.tc), "Щонайменше 100.") +
          `</div>`
        : `<div class="fgrid g3">` +
            field("TPS — PD-L1+ пухлинних клітин, %", numIn("s.tpsPct", st.tpsPct)) +
            field("PD-L1+ імунних клітин на 100 пухлинних", numIn("s.ic100", st.ic100), "Для CPS: CPS = TPS + це число, не більше 100.") +
          `</div>`;
      const table = cuts.length
        ? `<div class="tablebox"><table class="tbl"><thead><tr><th>Поріг</th><th>Клон</th><th>Примітка</th><th>Результат</th></tr></thead><tbody>` +
          cuts.map((c) =>
            `<tr><td>${c.score} ≥ ${c.cut}${c.score === "CPS" ? "" : " %"}</td><td>${esc(c.clone)}</td><td class="muted">${esc(c.note)}</td>` +
            `<td>${c.v == null ? '<span class="muted">не оцінено</span>' : c.v >= c.cut ? '<span class="pg-badge pg-badge--success">досягнуто</span>' : '<span class="pg-badge">не досягнуто</span>'}</td></tr>`).join("") +
          `</tbody></table></div>`
        : "";
      return (
        block("Показання й метод",
          field("Пухлина (пороги)", select("s.ind", st.ind, PD_INDICATIONS.map((x) => [x.id, x.name])), "", "site") +
          fieldDiv("Як оцінено", seg("s.mode", st.mode, [["count", "Підрахунок клітин"], ["pct", "Оцінка у відсотках"]], "Метод")) +
          inputs +
          `<div class="fgrid g3">` +
            field("TAP (SP263), % площі пухлини", numIn("s.tap", st.tap, { ph: "необов'язково" }), "Площа, вкрита PD-L1+ пухлинними й імунними клітинами.") +
            field("IC (SP142), % площі пухлини", numIn("s.icArea", st.icArea, { ph: "необов'язково" }), "Площа, зайнята PD-L1+ імунними клітинами.") +
          `</div>` +
          (tooMuch ? `<p class="errbox">PD-L1+ пухлинних клітин більше, ніж усього.</p>` : "") +
          (st.mode === "count" && tc != null && tc > 0 && tc < 100 ? `<p class="why">Менше 100 життєздатних пухлинних клітин — для 22C3 зразок вважають неадекватним.</p>` : "")) +
        block("Результат",
          kv([
            ...SC.map((s) => [s, vals[s] != null ? show(s, vals[s]) : "—"]),
            ...(ind.id === "nsclc" && vals.TPS != null ? [["Категорія TPS", tpsBand(vals.TPS)]] : []),
          ]) +
          table +
          (cuts.length ? `<p class="ro">Поріг чинний лише для свого клону й препарату; перевірте інструкцію до препарату, зареєстровану в Україні.</p>` : "") +
          resultText(text, "Введіть підрахунок або оцінку — тут з'явиться формулювання."))
      );
    },
  });
}
