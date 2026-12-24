// "Поля зору ↔ мм²", ported from MORPHEOS apps/web/src/tools/Hpf.tsx (commit 5c275bb): how many
// fields to count for a target area, and a count in fields converted to per mm².
import { fieldArea, fieldsFor, fmtN, num, perMm2 } from "./calc.js";
import { activeScope, loadScopes, scopeField } from "./store.js";
import { block, field, kv, mount, numIn, resultText, select, split } from "./ui.js";

/** Standard counting areas from the guidelines (mm²). */
const TARGETS = [
  { area: 1, what: "Меланома: мітози на 1 мм²" },
  { area: 2, what: "Нейроендокринні пухлини ШКТ, підшлункової залози й легень: мітози на 2 мм²" },
  { area: 5, what: "GIST: мітози на 5 мм²" },
  { area: 0.785, what: "Брунькування пухлини (ITBCC): «гаряча точка» 0,785 мм²" },
  { area: 1.734, what: "FNCLCC: 10 полів по 0,1734 мм²" },
];

export default function hpf(root) {
  mount(root, {
    stores: { h: ["hpf", () => ({ src: "40", diam: "", target: "", n: "", k: "" })] },
    view: (S) => {
      const st = S.h;
      const s = activeScope(loadScopes());
      const objs = s.objectives.filter((o) => o.mag > 0);
      const obj = objs.find((o) => String(o.mag) === st.src);
      const manualD = num(st.diam);
      const fld = st.src === "manual" ? (manualD && manualD > 0 ? { d: manualD, area: fieldArea(manualD) } : null) : obj ? scopeField(s, obj) : null;
      const area = fld?.area ?? null;
      const target = num(st.target);
      const n = num(st.n);
      const k = num(st.k);
      const dens = area && n != null && k && k > 0 && n >= 0 ? perMm2(n, k, area) : null;
      const text = dens != null && area
        ? `Нараховано ${fmtN(n, 0)} у ${fmtN(k, 0)} полях зору (площа поля ${fmtN(area, 4)} мм², разом ${fmtN(k * area, 2)} мм²): ${fmtN(dens, 2)} на 1 мм², ${fmtN(dens * 2, 1)} на 2 мм², ${fmtN(dens * 5, 1)} на 5 мм².`
        : "";
      const src = select("h.src", st.src, null, {
        groups: [
          { label: s.name, options: objs.map((o) => [String(o.mag), `Об'єктив ${o.mag}×`]) },
          { options: [["manual", "Задати діаметр поля вручну"]] },
        ],
      });
      const rows = TARGETS.map((t) =>
        `<tr><td class="num">${fmtN(t.area, 4)}</td><td>${t.what}</td>` +
        `<td class="num strong">${area ? fieldsFor(t.area, area) : "—"}</td>` +
        `<td class="num muted">${area ? fmtN(t.area / area, 2) : "—"}</td></tr>`).join("");
      const own = area && target && target > 0;
      return split(
        block("Поле зору",
          `<div class="fgrid g3">` +
            field("Джерело", src, `Об'єктиви — з <a href="#tools/microscope">профілю мікроскопа</a>.`) +
            (st.src === "manual" ? field("Діаметр поля, мм", numIn("h.diam", st.diam, { ph: "напр. 0,55" })) : "") +
            `<div class="f"><span>Площа поля</span><output class="big">${area ? `${fmtN(area, 4)} мм² <span class="muted small">(діаметр ${fmtN(fld.d, 3)} мм)</span>` : "—"}</output></div>` +
          `</div>` +
          (st.src !== "manual" && obj && !fld ? `<p class="why">У профілі мікроскопа не вказано field number окуляра або виміряний діаметр для цього об'єктива.</p>` : "")) +
        block("Скільки полів рахувати",
          `<div class="tablebox"><table class="tbl"><thead><tr><th class="num">Площа, мм²</th><th>Де застосовується</th><th class="num">Полів</th><th class="num">Точно</th></tr></thead><tbody>` +
          rows +
          `<tr><td class="num">${numIn("h.target", st.target, { ph: "мм²", label: "Власна площа, мм²", cls: "narrow" })}</td><td class="muted">Власна площа</td>` +
          `<td class="num strong">${own ? fieldsFor(target, area) : "—"}</td><td class="num muted">${own ? fmtN(target / area, 2) : "—"}</td></tr>` +
          `</tbody></table></div>`) +
        block("Перерахунок нарахованого",
          `<div class="fgrid g3">` +
            field("Нараховано (мітозів, клітин)", numIn("h.n", st.n)) +
            field("У скількох полях зору", numIn("h.k", st.k)) +
          `</div>`),
          (dens != null
            ? kv([
                ["На 1 мм²", fmtN(dens, 2)],
                ["На 2 мм²", fmtN(dens * 2, 1)],
                ["На 5 мм²", fmtN(dens * 5, 1)],
                ["На 10 полів FNCLCC (1,734 мм²)", fmtN(dens * 1.734, 1)],
                ["Переглянута площа", `${fmtN(k * area, 2)} мм²`],
              ])
            : "") +
          resultText(text, "Вкажіть кількість і число полів — тут з'явиться формулювання."),
      );
    },
  });
}
