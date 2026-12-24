// Shared engine for the tools described by data (MORPHEOS `Def`: blocks of fields, calc,
// manual), ported from MORPHEOS apps/web/src/tools/ScoreTool.tsx (commit 5c275bb).
// Field kinds: pick (buttons when ≤ 4 options of up to 40 characters, else a select), num, check, diam
// (field diameter with the "from the microscope profile" button), list (numbers kept as
// "a;b;c"). Values stay in localStorage "tools.s.<tool id>", as in MORPHEOS.
import { fmtN } from "./calc.js";
import { activeScope, loadScopes, scopeField } from "./store.js";
import { ICON, block, btn, check, esc, fieldDiv, kv, mount, numIn, resultText, seg, select, split, verdict } from "./ui.js";

const isSeg = (f) => f.opts.length <= 4 && f.opts.every((o) => o[1].length <= 40);
// Highest score of each part of the sum, for the bars in the result.
const PARTS = { nottingham: [3, 3, 3], fnclcc: [3, 3, 2] };
const hint = (f) => (f.hint ? `<small class="hint">${esc(f.hint)}</small>` : "");

function fieldHtml(f, v) {
  const k = `v.${f.k}`;
  if (f.t === "check") return check(k, v === "1", esc(f.label), "hrow tcheck", true);
  if (f.t === "pick")
    return fieldDiv(esc(f.label),
      isSeg(f) ? seg(k, v, f.opts, f.label) : select(k, v, [["", "Оберіть"], ...f.opts], { label: f.label }),
      f.hint ? esc(f.hint) : "", "twide");
  if (f.t === "num")
    return `<label class="f"><span>${esc(f.label)}</span>${numIn(k, v, { ph: f.ph ?? "" })}${hint(f)}</label>`;
  if (f.t === "diam") {
    const s = activeScope(loadScopes());
    const o = s.objectives.find((x) => x.mag === f.obj);
    const fld = o ? scopeField(s, o) : null;
    const b = fld
      ? `<button class="btn" type="button" data-a="diam" data-f="${esc(f.k)}" data-d="${fmtN(fld.d, 3)}" title="${esc(`${s.name}, об'єктив ${f.obj}×`)}">${f.obj}×: ${fmtN(fld.d, 3)}</button>`
      : "";
    return `<label class="f"><span>${esc(f.label)}</span><span class="hrow nowrap">${numIn(k, v, { ph: "мм" })}${b}</span>${hint(f)}</label>`;
  }
  // list: a variable number of values
  const items = v === "" ? [""] : v.split(";");
  return (
    `<div class="f twide"><span>${esc(f.label)}</span><div class="tfields">` +
    items.map((x, i) =>
      `<span class="hrow nowrap">${numIn(`L.${f.k}.${i}`, x, { ph: `${f.item} ${i + 1}`, label: `${f.item} ${i + 1}` })}` +
      `<button class="btn ghost icon" type="button" data-a="lrm" data-f="${esc(f.k)}" data-i="${i}" title="${esc(`Прибрати: ${f.item} ${i + 1}`)}" aria-label="${esc(`Прибрати: ${f.item} ${i + 1}`)}"${items.length < 2 ? " disabled" : ""}>${ICON.close}</button></span>`).join("") +
    `<button class="btn" type="button" data-a="ladd" data-f="${esc(f.k)}">${ICON.plus} ${esc(f.item)}</button>` +
    `</div>${hint(f)}</div>`
  );
}

/** A data-described tool screen. */
export function scoreTool(id, def) {
  const init = () => ({ ...(def.init ?? {}) });
  const listOf = (S, k) => (S.v[k] ?? "") === "" ? [""] : S.v[k].split(";");
  const putList = (S, k, xs) => ({ ...S, v: { ...S.v, [k]: xs.join(";") } });
  return (root) =>
    mount(root, {
      stores: { v: [`s.${id}`, init] },
      // List items: "L.<field>.<i>" -> the field's "a;b;c" string.
      set: (S, path, x) => {
        const [, k, i] = path.split(".");
        return putList(S, k, listOf(S, k).map((z, j) => (j === Number(i) ? x.replace(/;/g, "") : z)));
      },
      act: {
        clear: (S) => ({ ...S, v: init() }),
        diam: (S, _i, b) => ({ ...S, v: { ...S.v, [b.dataset.f]: b.dataset.d } }),
        ladd: (S, _i, b) => putList(S, b.dataset.f, [...listOf(S, b.dataset.f), ""]),
        lrm: (S, i, b) => putList(S, b.dataset.f, listOf(S, b.dataset.f).filter((_, j) => j !== i)),
      },
      view: ({ v }) => {
        const r = def.calc(v);
        const i0 = def.init ?? {};
        const touched = Object.keys(v).some((k) => v[k] !== i0[k]);
        const blocks = def.blocks.map((b, i) =>
          block(esc(b.title),
            `<div class="tform">${b.fields.filter((f) => !f.when || f.when(v)).map((f) => fieldHtml(f, v[f.k] ?? "")).join("")}</div>`,
            i === 0 && touched ? btn("clear", "Очистити", { cls: "ghost" }) : "")).join("");
        const res = r
          ? verdict(r.tone, esc(r.title), r.sub ?? "", PARTS[id]) +
            (r.kv && r.kv.length ? kv(r.kv) : "") +
            (r.warn ?? []).map((w) => `<p class="why">${esc(w)}</p>`).join("") +
            (r.notes ?? []).map((w) => `<p class="ro">${esc(w)}</p>`).join("")
          : `<p class="muted">Заповніть поля — тут з'явиться результат.</p>`;
        return split(blocks, res + resultText(r?.text ?? "", "Тут з'явиться формулювання для висновку."));
      },
    });
}

/** Manual described by data (MORPHEOS ManualView). */
export function manualHtml(m) {
  const L = (xs) => `<ul>${xs.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>`;
  return (
    `<h3>Призначення</h3><p>${esc(m.purpose)}</p>` +
    (m.scope ? `<h3>Сфера застосування</h3>${L(m.scope)}` : "") +
    `<h3>Методологія</h3>${L(m.method)}` +
    (m.use ? `<h3>Як користуватися</h3>${L(m.use)}` : "") +
    (m.limits ? `<h3>Обмеження</h3>${L(m.limits)}` : "") +
    `<h3>Джерела</h3>${L(m.sources)}`
  );
}
