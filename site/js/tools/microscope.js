// "Профіль мікроскопа", ported from MORPHEOS apps/web/src/tools/Microscope.tsx (commit 5c275bb):
// field diameter and area for each objective. The active profile is used by other tools.
import { fieldsFor, fmtN } from "./calc.js";
import { STORE_SCOPES, activeScope, newScope, scopeField } from "./store.js";
import { ICON, block, btn, confirmClick, field, mount, numIn, select, textIn } from "./ui.js";

export default function microscope(root) {
  const upd = (S, fn) => {
    const s = activeScope(S.sc);
    return { ...S, sc: { ...S.sc, list: S.sc.list.map((x) => (x.id === s.id ? fn(x) : x)) } };
  };
  const objs = (S, fn) => upd(S, (x) => ({ ...x, objectives: fn(x.objectives) }));

  mount(root, {
    stores: { sc: STORE_SCOPES },
    act: {
      add: (S) => {
        const n = newScope(S.sc.list.length);
        return { ...S, sc: { list: [...S.sc.list, n], active: n.id } };
      },
      remove: (S, _i, b, h) =>
        confirmClick(b, "Видалити профіль?", () => {
          const cur = h.get();
          const s = activeScope(cur.sc);
          const list = cur.sc.list.filter((x) => x.id !== s.id);
          h.put({ ...cur, sc: { list, active: list[0].id } });
        }),
      addObj: (S) => objs(S, (os) => [...os, { mag: 0, measured: "" }]),
      delObj: (S, i) => objs(S, (os) => os.filter((_, j) => j !== i)),
    },
    view: (S) => {
      const st = S.sc;
      const s = activeScope(st);
      const si = st.list.indexOf(s);
      const k = `sc.list.${si}`;
      const pick = st.list.length > 1
        ? select("sc.active", s.id, st.list.map((x) => [x.id, x.name]), { label: "Мікроскоп", cls: "pick" })
        : "";
      const head =
        pick + btn("add", `${ICON.plus} Мікроскоп`) +
        (st.list.length > 1 ? btn("remove", "Видалити", { cls: "danger" }) : "");
      const rows = s.objectives.map((o, i) => {
        const f = o.mag > 0 ? scopeField(s, o) : null;
        return (
          `<tr><td><span class="mag">${numIn(`${k}.objectives.${i}.mag`, o.mag ? String(o.mag) : "", { label: "Збільшення об'єктива", tonum: true })}×</span></td>` +
          `<td>${numIn(`${k}.objectives.${i}.measured`, o.measured, { ph: "не виміряно", label: `Виміряний діаметр поля, об'єктив ${o.mag}×` })}</td>` +
          `<td class="num">${f ? `${fmtN(f.d, 3)}${f.measured ? ' <span class="pg-badge pg-badge--success">виміряно</span>' : ""}` : "—"}</td>` +
          `<td class="num">${f ? fmtN(f.area, 4) : "—"}</td>` +
          `<td class="num">${f ? fieldsFor(1, f.area) : "—"}</td>` +
          `<td class="num">${f ? fieldsFor(2, f.area) : "—"}</td>` +
          `<td class="num">${f ? fieldsFor(5, f.area) : "—"}</td>` +
          `<td class="num">${btn("delObj", ICON.close, { i, cls: "pg-btn--ghost icon", title: "Прибрати об'єктив", disabled: s.objectives.length < 2 })}</td></tr>`
        );
      });
      return (
        block("Мікроскоп",
          `<div class="fgrid g3">` +
            field("Назва", textIn(`${k}.name`, s.name)) +
            field("Field number окуляра, мм", numIn(`${k}.fn`, s.fn, { ph: "напр. 22" }), "Друге число на окулярі: «10×/22» — 22.") +
            field("Коефіцієнт тубуса", numIn(`${k}.tube`, s.tube, { ph: "1" }), "Зазвичай 1; інший — якщо є проміжна лінза (напр. 1,25).") +
          `</div>`, head) +
        block("Поле зору за об'єктивами",
          `<div class="tablebox"><table class="tbl"><thead><tr>` +
            `<th>Об'єктив</th><th>Виміряний діаметр, мм</th><th class="num">Діаметр поля, мм</th><th class="num">Площа поля, мм²</th>` +
            `<th class="num">Полів на 1 мм²</th><th class="num">на 2 мм²</th><th class="num">на 5 мм²</th><th></th>` +
          `</tr></thead><tbody>${rows.join("")}</tbody></table></div>` +
          `<p class="ro">Профіль зберігається в цьому браузері. Активний мікроскоп використовує інструмент «Поля зору ↔ мм²»; кількість полів округлено вгору.</p>`,
          btn("addObj", `${ICON.plus} Об'єктив`))
      );
    },
  });
}
