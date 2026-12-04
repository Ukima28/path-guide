// "Gleason / ISUP", ported from MORPHEOS apps/web/src/tools/Gleason.tsx (commit 5c275bb): the
// final grade (biopsy or prostatectomy) and the summary of biopsy cores. Wording unchanged.
import { fmtN, num } from "./calc.js";
import { coresSummary, isupGroup } from "./gleason.js";
import { ICON, block, btn, check, esc, field, fieldDiv, kv, mount, numIn, resultText, seg, verdict } from "./ui.js";

const PAT = [["3", "3"], ["4", "4"], ["5", "5"]];
const blank = (i) => ({ name: `Стовпчик ${i + 1}`, len: "", tum: "", p: "", s: "" });
const patSel = (k, v, label) =>
  `<select class="pg-field__input pat" data-k="${k}" aria-label="${label}"><option value="">—</option>` +
  PAT.map(([a]) => `<option${a === v ? " selected" : ""}>${a}</option>`).join("") + "</select>";

export default function gleasonTool(root) {
  mount(root, {
    stores: { g: ["gleason", () => ({ spec: "bx", p: "", s: "", t: "", p4: "", crib: false, idc: false, rows: Array.from({ length: 6 }, (_, i) => blank(i)) })] },
    act: {
      addRow: (S) => ({ ...S, g: { ...S.g, rows: [...S.g.rows, blank(S.g.rows.length)] } }),
      delRow: (S, i) => ({ ...S, g: { ...S.g, rows: S.g.rows.filter((_, j) => j !== i) } }),
    },
    view: ({ g: st }) => {
      const p = Number(st.p) || 0;
      const s = Number(st.s) || 0;
      const t = Number(st.t) || 0;
      const gg = p && s ? isupGroup(p, s) : null;
      const p4 = num(st.p4);
      const tertiary = st.spec === "rp" && t > Math.max(p, s) ? t : 0;
      const text = gg
        ? `Ацинарна аденокарцинома передміхурової залози, сума Gleason ${p}+${s}=${p + s}${tertiary ? ` (третинний патерн ${tertiary})` : ""}, група ISUP ${gg}.` +
          (p + s === 7 && p4 != null ? ` Частка патерну 4 — ${fmtN(p4, 0)} %.` : "") +
          (st.crib ? " Крибриформний патерн присутній." : "") + (st.idc ? " Інтрадуктальна карцинома присутня." : "")
        : "";
      const cores = st.rows.map((r) => ({ name: r.name, len: num(r.len), tum: num(r.tum), p: Number(r.p) || null, s: Number(r.s) || null }));
      const sum = coresSummary(cores);
      const coresText = sum.positive
        ? `Пухлина в ${sum.positive} з ${sum.total} стовпчиків${sum.worst ? `; найвища група ISUP ${sum.worst.gg} (${sum.worst.p}+${sum.worst.s}, ${sum.worst.name.toLowerCase()})` : ""}` +
          (sum.pct != null ? `; сумарна довжина пухлини ${fmtN(sum.tum, 1)} мм з ${fmtN(sum.len, 1)} мм тканини (${fmtN(sum.pct, 0)} %), максимум у стовпчику — ${fmtN(sum.maxPct, 0)} %.` : ".") +
          " " + cores.filter((c) => (c.tum ?? 0) > 0 || (c.p && c.s)).map((c) => `${c.name}: ${c.p && c.s ? `${c.p}+${c.s}=${c.p + c.s} (ISUP ${isupGroup(c.p, c.s)})` : "пухлина"}${c.tum ? `, ${fmtN(c.tum, 1)} мм${c.len ? ` (${fmtN((c.tum / c.len) * 100, 0)} %)` : ""}` : ""}`).join("; ") + "."
        : "";

      const main = block("Підсумкова оцінка",
        `<div class="tform">` +
          fieldDiv(st.spec === "bx" ? "Переважний патерн" : "Первинний патерн", seg("g.p", st.p, PAT, "Первинний")) +
          fieldDiv(st.spec === "bx" ? "Найвищий з решти" : "Вторинний патерн", seg("g.s", st.s, PAT, "Вторинний")) +
          (st.spec === "rp" ? fieldDiv("Третинний патерн (&lt; 5 %)", seg("g.t", st.t, [["", "немає"], ["4", "4"], ["5", "5"]], "Третинний")) : "") +
          (p + s === 7 ? field("Частка патерну 4, %", numIn("g.p4", st.p4)) : "") +
          check("g.crib", st.crib, "Крибриформний патерн", "hrow tcheck") +
          check("g.idc", st.idc, "Інтрадуктальна карцинома (IDC-P)", "hrow tcheck") +
        `</div>` +
        (gg ? verdict(gg <= 1 ? "pos" : gg <= 3 ? "warn" : "bad", `Gleason ${p}+${s}=${p + s} · ISUP ${gg}`,
          tertiary ? `Третинний патерн ${tertiary} зазначається окремо, у суму не входить.` : st.spec === "bx" ? "Біопсія: переважний патерн + найвищий з решти (будь-якої кількості)." : "") : "") +
        (st.spec === "bx" && p && s && s < p ? `<p class="ro">У біопсії патерн вищого ступеня будь-якої кількості входить у суму як вторинний; нижчий за 5 % — не враховують, якщо переважає вищий.</p>` : "") +
        resultText(text, "Оберіть патерни — тут з'явиться формулювання."),
        seg("g.spec", st.spec, [["bx", "Біопсія"], ["rp", "Простатектомія"]], "Матеріал"));

      if (st.spec !== "bx") return main;
      const rows = st.rows.map((r, i) => {
        const c = cores[i];
        return (
          `<tr><td><input class="pg-field__input" type="text" autocomplete="off" data-k="g.rows.${i}.name" value="${esc(r.name)}" aria-label="Назва стовпчика"></td>` +
          `<td class="num">${numIn(`g.rows.${i}.len`, r.len, { label: "Довжина стовпчика, мм", cls: "narrow" })}</td>` +
          `<td class="num">${numIn(`g.rows.${i}.tum`, r.tum, { label: "Довжина пухлини, мм", cls: "narrow" })}</td>` +
          `<td>${patSel(`g.rows.${i}.p`, r.p, "Первинний патерн")}</td>` +
          `<td>${patSel(`g.rows.${i}.s`, r.s, "Вторинний патерн")}</td>` +
          `<td>${c.p && c.s ? isupGroup(c.p, c.s) : "—"}</td>` +
          `<td class="num">${btn("delRow", ICON.close, { i, cls: "pg-btn--ghost icon", title: "Прибрати стовпчик", disabled: st.rows.length < 2 })}</td></tr>`
        );
      }).join("");
      return main + block("Стовпчики біопсії",
        `<div class="tablebox"><table class="tbl cores"><thead><tr><th>Стовпчик</th><th class="num">Довжина, мм</th><th class="num">Пухлина, мм</th><th>Первинний</th><th>Вторинний</th><th>ISUP</th><th></th></tr></thead>` +
        `<tbody>${rows}</tbody></table></div>` +
        (sum.positive > 0
          ? kv([
              ["Позитивних стовпчиків", `${sum.positive} з ${sum.total}`],
              ["Найвища група ISUP", sum.worst ? `${sum.worst.gg} (${sum.worst.p}+${sum.worst.s})` : "—"],
              ["Сумарно пухлини", `${fmtN(sum.tum, 1)} мм`],
              ["Частка пухлини", sum.pct != null ? `${fmtN(sum.pct, 0)} %` : "—"],
              ["Максимум у стовпчику", sum.maxPct != null ? `${fmtN(sum.maxPct, 0)} %` : "—"],
            ])
          : "") +
        resultText(coresText, "Заповніть стовпчики з пухлиною — тут з'явиться зведення."),
        btn("addRow", `${ICON.plus} Стовпчик`));
    },
  });
}
