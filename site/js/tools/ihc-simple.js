// H-score, ER / PR, Ki-67 panel and TILs, ported from MORPHEOS apps/web/src/tools/IhcSimple.tsx
// (commit 5c275bb). Wording unchanged.
import { fmtN, num } from "./calc.js";
import { allred, allredPS, erprCategory, hScore, ki67, mean, netGradeKi67, netGradeMit, round5 } from "./ihc.js";
import { ICON, block, btn, check, field, fieldDiv, mount, numIn, resultText, seg, select, split, verdict } from "./ui.js";

const pctOk = (x) => x != null && x >= 0 && x <= 100;
const INT = { 0: "немає", 1: "слабка", 2: "помірна", 3: "сильна" };

/* ---------- H-score ---------- */

export function hscoreTool(root) {
  mount(root, {
    stores: { s: ["hscore", () => ({ w: "", m: "", s: "" })] },
    view: ({ s: st }) => {
      const [w, m, s] = [num(st.w) ?? 0, num(st.m) ?? 0, num(st.s) ?? 0];
      const sum = w + m + s;
      const bad = [w, m, s].some((x) => x < 0) || sum > 100;
      const any = !!(st.w || st.m || st.s);
      const h = any && !bad ? hScore(w, m, s) : null;
      const text = h != null ? `H-score ${fmtN(h, 0)} (слабке забарвлення — ${fmtN(w, 1)} %, помірне — ${fmtN(m, 1)} %, сильне — ${fmtN(s, 1)} %, без забарвлення — ${fmtN(100 - sum, 1)} %).` : "";
      return split(block("Частки пухлинних клітин за інтенсивністю",
        `<div class="fgrid g4">` +
          field("Слабке (1+), %", numIn("s.w", st.w)) +
          field("Помірне (2+), %", numIn("s.m", st.m)) +
          field("Сильне (3+), %", numIn("s.s", st.s)) +
          `<div class="f"><span>Без забарвлення, %</span><output class="big">${any && !bad ? fmtN(100 - sum, 1) : "—"}</output></div>` +
        `</div>` +
        (bad ? `<p class="errbox">Сума часток більша за 100 % або є від'ємне значення.</p>` : "")),
        (h != null ? verdict("info", `H-score ${fmtN(h, 0)}`, "з 300 можливих") : "") +
        resultText(text, "Вкажіть частки клітин за інтенсивністю — тут з'явиться формулювання."));
    },
  });
}

/* ---------- ER / PR ---------- */

export function erprTool(root) {
  mount(root, {
    stores: { s: ["erpr", () => ({ marker: "ER", p: "", i: "3", ctl: "ok" })] },
    view: ({ s: st }) => {
      const p = num(st.p);
      const ok = pctOk(p);
      const i = Number(st.i);
      const cat = ok ? erprCategory(st.marker, p) : null;
      const invalid = cat !== null && cat !== "pos" && st.ctl === "failed";
      const score = ok ? allred(p, p > 0 ? i : 0) : null;
      const name = { neg: "негативний", low: "низькопозитивний (ER-low)", pos: "позитивний" };
      const text = !ok ? "" : invalid
        ? `${st.marker}: результат неінформативний — внутрішній позитивний контроль не забарвився; рекомендовано повторити на іншому блоці.`
        : p < 1
          ? `${st.marker}: негативний (${p > 0 ? `${fmtN(p, 1)} %, ` : ""}< 1 % пухлинних клітин; Allred ${score}/8).${st.ctl === "absent" ? " Внутрішнього контролю в зразку немає." : ""}`
          : `${st.marker}: ${name[cat]}, ${fmtN(p, 0)} % пухлинних клітин, інтенсивність ${INT[i]} (Allred ${score}/8).${cat === "low" ? " Пухлини ER-low неоднорідні; користь ендокринної терапії обмежена." : ""}${cat === "low" && st.ctl === "absent" ? " Внутрішнього контролю в зразку немає." : ""}`;
      return split(block("Оцінка",
        `<div class="fgrid g3">` +
          field("Пухлинних клітин з ядерним забарвленням, %", numIn("s.p", st.p)) +
          fieldDiv("Середня інтенсивність", seg("s.i", st.i, [["1", "слабка"], ["2", "помірна"], ["3", "сильна"]], "Інтенсивність")) +
          field("Внутрішній контроль (нормальні епітеліальні клітини)",
            select("s.ctl", st.ctl, [["ok", "Є, забарвлений"], ["absent", "Немає в зразку"], ["failed", "Є, але не забарвлений"]])) +
        `</div>` +
        (st.p && !ok ? `<p class="errbox">Частка — від 0 до 100 %.</p>` : ""),
        seg("s.marker", st.marker, [["ER", "ER"], ["PR", "PR"]], "Маркер")),
        (ok
          ? invalid
            ? verdict("bad", "Неінформативний", "внутрішній контроль не забарвився")
            : verdict(cat === "pos" ? "pos" : cat === "low" ? "warn" : "neg", `${st.marker} ${name[cat]}`,
                `Allred ${score}/8 (частка ${allredPS(p)} + інтенсивність ${p > 0 ? i : 0})${score >= 3 ? " — позитивний за Allred" : ""}`)
          : "") +
        resultText(text, "Вкажіть частку забарвлених ядер — тут з'явиться формулювання."));
    },
  });
}

/* ---------- Ki-67 (inside "Лічильник клітин і Ki-67") ---------- */

export const KI67_STORE = ["ki67", () => ({ pos: "", total: "", method: "hot", ctx: "none", mit: "", manual: false })];

/** Ki-67 index from the count (preset "Ki-67") or from typed numbers, and its interpretation:
    breast (IKWG 2021) or GI / pancreatic NET (WHO 2019). Store name "k". Returns the block of
    fields and the result for the panel. */
export function ki67Panel(st, counted) {
  const pos = st.manual ? num(st.pos) : counted.total ? counted.pos : null;
  const total = st.manual ? num(st.total) : counted.total || null;
  const bad = pos != null && total != null && pos > total;
  const k = pos != null && total != null && total > 0 && !bad ? ki67(pos, total) : null;
  const mit = num(st.mit);
  const gK = k != null ? netGradeKi67(k) : null;
  const gM = mit != null && mit >= 0 ? netGradeMit(mit) : null;
  const g = gK && gM ? Math.max(gK, gM) : gK ?? gM;
  const meth = { hot: "у «гарячій точці»", global: "глобальна оцінка (середнє за пухлиною)" }[st.method] ?? "";
  const text = k != null
    ? `Ki-67: ${fmtN(k, 1)} % (${fmtN(pos, 0)} з ${fmtN(total, 0)} пухлинних клітин, ${meth}).` +
      (st.ctx === "net" && g ? ` Ступінь НЕП: G${g}${gM ? ` (Ki-67 — G${gK}, мітози ${fmtN(mit, 0)} на 2 мм² — G${gM})` : " (за Ki-67)"}.` : "")
    : "";
  let v = "";
  if (k != null) {
    if (st.ctx === "net" && g)
      v = verdict(g === 3 ? "bad" : g === 2 ? "warn" : "pos", `G${g} <span class="muted">· Ki-67 ${fmtN(k, 1)} %</span>`,
        "Остаточний ступінь — вищий із двох (Ki-67 і мітози); НЕК (низькодиференційована карцинома) визначається морфологічно.");
    else if (st.ctx === "breast")
      v = verdict(k <= 5 ? "pos" : k >= 30 ? "bad" : "info", `Ki-67 ${fmtN(k, 1)} %`,
        k <= 5 ? "Низький (≤ 5 %, IKWG 2021): прогностично значущий для ER+/HER2− T1–2, N0–1." : k >= 30 ? "Високий (≥ 30 %, IKWG 2021): прогностично значущий для ER+/HER2− T1–2, N0–1." : "Проміжний (6–29 %): за IKWG прогностично ненадійний, рішення — з урахуванням інших чинників.");
    else v = verdict("info", `Ki-67 ${fmtN(k, 1)} %`);
  }
  const fields = block("Ki-67",
    `<div class="fgrid g3">` +
      (st.manual
        ? field("Позитивних пухлинних клітин", numIn("k.pos", st.pos)) + field("Усього пухлинних клітин", numIn("k.total", st.total))
        : `<p class="muted small kisrc">З підрахунку вище: позитивні — <b>${counted.pos}</b>, усього — <b>${counted.total}</b>.</p>`) +
      field("Метод", select("k.method", st.method, [["hot", "«Гаряча точка»"], ["global", "Глобальна оцінка"]])) +
    `</div>` +
    fieldDiv("Інтерпретація", seg("k.ctx", st.ctx, [["none", "Без інтерпретації"], ["breast", "Молочна залоза"], ["net", "НЕП ШКТ і підшлункової"]], "Інтерпретація")) +
    (st.ctx === "net" ? field("Мітози на 2 мм² (необов'язково)", numIn("k.mit", st.mit, { cls: "narrow" }), "", "site") : "") +
    (bad ? `<p class="errbox">Позитивних клітин більше, ніж усього.</p>` : "") +
    (k != null && total < 500 ? `<p class="why">Підраховано менше 500 клітин — настанови радять щонайменше 500.</p>` : ""),
    check("k.manual", st.manual, "Ввести числа вручну", "hrow small snd"));
  const result = v +
    resultText(text, st.manual ? "Вкажіть кількість позитивних і всіх клітин — тут з'явиться формулювання." : "Рахуйте клавішами 1 (Ki-67+) і 2 (Ki-67−) — тут з'явиться формулювання.");
  return { fields, result };
}

/* ---------- TILs ---------- */

export function tilsTool(root) {
  mount(root, {
    stores: { s: ["tils", () => ({ ctx: "tnbc", rows: ["", "", ""] })] },
    act: {
      addRow: (S) => ({ ...S, s: { ...S.s, rows: [...S.s.rows, ""] } }),
      delRow: (S, i) => ({ ...S, s: { ...S.s, rows: S.s.rows.filter((_, j) => j !== i) } }),
    },
    view: ({ s: st }) => {
      const vals = st.rows.map(num).filter((x) => x != null && x >= 0 && x <= 100);
      const m = mean(vals);
      const r = m != null ? round5(m) : null;
      const note = {
        tnbc: "Тричі негативний рак: вищі TILs асоціюються з кращим прогнозом (кожні +10 %); ≥ 30 % на ранній стадії — сприятливий прогноз.",
        her2: "HER2-позитивний рак: вищі TILs асоціюються з кращою відповіддю й прогнозом.",
        er: "ER-позитивний рак: прогностичне значення TILs не встановлене.",
      }[st.ctx];
      const text = r != null ? `Стромальні TILs: ${r} %${vals.length > 1 ? ` (середнє за ${vals.length} полями — ${fmtN(m, 1)} %)` : ""}; оцінено за рекомендаціями Міжнародної робочої групи з TILs.` : "";
      return split(block("Оцінка за полями",
        fieldDiv("Підтип", seg("s.ctx", st.ctx, [["tnbc", "Тричі негативний"], ["her2", "HER2-позитивний"], ["er", "ER-позитивний"]], "Підтип")) +
        `<div class="fields">` +
          st.rows.map((v, i) =>
            field(`Поле ${i + 1}, % строми`,
              `<span class="hrow nowrap">${numIn(`s.rows.${i}`, v)}` +
              btn("delRow", ICON.close, { i, cls: "ghost icon", title: "Прибрати поле", disabled: st.rows.length < 2 }) + `</span>`)).join("") +
        `</div>`,
        btn("addRow", `${ICON.plus} Поле`)),
        (r != null ? verdict("info", `Стромальні TILs ${r} %`, note) : "") +
        resultText(text, "Вкажіть частку строми, зайнятої мононуклеарами, у кількох полях — тут з'явиться середнє."));
    },
  });
}

