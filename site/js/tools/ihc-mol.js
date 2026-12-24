// MMR / MSI, p53 / p16 and endometrial molecular classification, ported from MORPHEOS
// apps/web/src/tools/IhcMol.tsx (commit 5c275bb). Wording unchanged.
import { fmtN, num } from "./calc.js";
import { endoClass, mmrInterpret, p53Pattern } from "./ihc.js";
import { block, check, esc, field, mount, numIn, resultText, seg, select, split, verdict } from "./ui.js";

/* ---------- MMR ---------- */

const MMR_KEYS = ["MLH1", "PMS2", "MSH2", "MSH6"];
const MMR_OPTS = [["kept", "збережена"], ["lost", "втрачена"], ["sub", "субклональна втрата"], ["na", "не досліджено"]];
const MMR_WORD = { kept: "збережена", lost: "втрачена", sub: "субклональна втрата", na: "не досліджено" };

export function mmrTool(root) {
  mount(root, {
    stores: { s: ["mmr", () => ({ site: "crc", m: { MLH1: "kept", PMS2: "kept", MSH2: "kept", MSH6: "kept" } })] },
    view: ({ s: st }) => {
      const r = mmrInterpret(st.m, st.site);
      const tone = r.status === "pMMR" ? "pos" : r.status === "dMMR" ? "bad" : "warn";
      const title = { pMMR: "pMMR — експресію збережено", dMMR: "dMMR — дефіцит репарації неспарених основ", unclear: "Нетиповий результат", incomplete: "Неповна панель" }[r.status];
      const text = `Імуногістохімічне дослідження білків MMR: ${MMR_KEYS.filter((k) => st.m[k] !== "na").map((k) => `${k} — ${MMR_WORD[st.m[k]]}`).join(", ")}. ` +
        `${r.status === "pMMR" ? "" : r.status === "dMMR" ? `Дефіцит MMR (dMMR): ${r.pattern.charAt(0).toLowerCase()}${r.pattern.slice(1)}. ` : `${r.pattern}. `}${r.next.join(" ")}`;
      return split(block("Ядерна експресія в пухлині",
        `<div class="mmr">` +
          MMR_KEYS.map((k) => `<div class="mmr-row"><span class="mk">${k}</span>${seg(`s.m.${k}`, st.m[k], MMR_OPTS, k)}</div>`).join("") +
        `</div>` +
        `<p class="hint">Збережена — ядерне забарвлення пухлинних клітин при позитивному внутрішньому контролі (строма, лімфоцити, нормальні крипти). Втрата — відсутність ядерного забарвлення в пухлині при позитивному внутрішньому контролі.</p>`,
        seg("s.site", st.site, [["crc", "Колоректальний рак"], ["endo", "Ендометрій"], ["other", "Інше"]], "Локалізація")),
        verdict(tone, title, r.pattern) +
        `<ul class="next">${r.next.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` +
        resultText(text, ""));
    },
  });
}

/* ---------- p53 / p16 ---------- */

export function p53Tool(root) {
  mount(root, {
    stores: { s: ["p53", () => ({ strong: "", anyNuclear: true, cyto: false, control: true, area: "100", p16ctx: "sil", p16pat: "", p16ext: "third", opx: "" })] },
    view: ({ s: st }) => {
      const strong = num(st.strong);
      const area = num(st.area) ?? 100;
      const ready = st.strong !== "" || !st.anyNuclear || st.cyto;
      const r = ready ? p53Pattern({ strong: strong ?? 0, anyNuclear: st.anyNuclear, cytoplasmic: st.cyto, control: st.control, abnormalArea: area }) : null;
      const KIND = { wt: ["Дикий тип (нормальний патерн)", "pos"], over: ["Аберантний: гіперекспресія", "bad"], null: ["Аберантний: повна відсутність (нуль)", "bad"], cyto: ["Аберантний: цитоплазматичний", "bad"], invalid: ["Неінформативний", "warn"] };
      const p53Text = r ? (r.kind === "invalid"
        ? "p53: ядерного забарвлення немає, внутрішній контроль не забарвився — результат неінформативний."
        : `p53: ${r.kind === "wt" ? "патерн дикого типу" : `аберантний патерн мутантного типу — ${{ over: "гіперекспресія", null: "повна відсутність ядерного забарвлення", cyto: "цитоплазматичне забарвлення" }[r.kind]}`}${r.subclonal ? ` (субклональний, ${fmtN(area, 0)} % пухлини)` : ""}.`) : "";

      const opx = num(st.opx);
      const p16pos = st.p16ctx === "sil" ? (st.p16pat ? st.p16pat === "block" && st.p16ext !== "basal" : null) : opx != null ? opx >= 70 : null;
      const extW = { basal: "лише базальний шар", third: "нижня третина епітелію", two: "до двох третин епітелію", full: "уся товща епітелію" }[st.p16ext];
      const p16Text = st.p16ctx === "sil" && !st.p16pat ? "" : st.p16ctx === "sil"
        ? `p16: ${st.p16pat === "block" ? `блоковий патерн (${extW})` : st.p16pat === "mosaic" ? "мозаїчне (плямисте) забарвлення" : "негативний"} — ${p16pos ? "блок-позитивний, підтримує HSIL (LAST)." : "не блок-позитивний; не підтримує HSIL."}`
        : opx != null ? `p16: ядерне й цитоплазматичне забарвлення помірної чи сильної інтенсивності в ${fmtN(opx, 0)} % пухлинних клітин — ${p16pos ? "позитивний (≥ 70 %), сурогатний маркер HPV-асоційованої пухлини." : "негативний (< 70 %)."}` : "";

      return (
        split(block("p53",
          `<div class="fgrid g3">` +
            field("Сильне ядерне забарвлення, % пухлинних клітин", numIn("s.strong", st.strong)) +
            field("Частка пухлини з цим патерном, %", numIn("s.area", st.area), "100 — уся пухлина; 10–99 — субклональний аберантний патерн.") +
          `</div>` +
          `<div class="checks">` +
            check("s.anyNuclear", st.anyNuclear, "Є ядерне забарвлення пухлинних клітин (будь-якої інтенсивності)") +
            check("s.control", st.control, "Внутрішній контроль (строма, лімфоцити) забарвлений") +
            check("s.cyto", st.cyto, "Виразне цитоплазматичне забарвлення пухлинних клітин") +
          `</div>`),
          (r ? verdict(KIND[r.kind][1], KIND[r.kind][0], r.subclonal ? `Субклональний: ${fmtN(area, 0)} % пухлини — описати у висновку.` : r.kind === "wt" ? "Мозаїчне ядерне забарвлення різної інтенсивності." : "") : "") +
          resultText(p53Text, "Вкажіть частку клітин із сильним ядерним забарвленням — тут з'явиться формулювання.")) +
        split(block("p16",
          (st.p16ctx === "sil"
            ? `<div class="fgrid g3">` +
                field("Патерн", select("s.p16pat", st.p16pat, [["", "Оберіть патерн"], ["block", "Блоковий: суцільне сильне ядерне / ядерно-цитоплазматичне з базального шару"], ["mosaic", "Мозаїчне (плямисте)"], ["neg", "Негативне"]])) +
                (st.p16pat === "block" ? field("Висота забарвлення", select("s.p16ext", st.p16ext, [["basal", "Лише базальний шар"], ["third", "Нижня третина епітелію"], ["two", "До двох третин"], ["full", "Уся товща"]])) : "") +
              `</div>`
            : field("Ядерне й цитоплазматичне забарвлення помірної чи сильної інтенсивності, % пухлинних клітин", numIn("s.opx", st.opx, { cls: "narrow" }), "", "site")),
          seg("s.p16ctx", st.p16ctx, [["sil", "Сквамозне інтраепітеліальне ураження"], ["opx", "Орофарингеальна карцинома"]], "Контекст p16")),
          (p16pos != null ? verdict(p16pos ? "pos" : "neg", p16pos ? "p16 позитивний" : "p16 негативний",
            st.p16ctx === "sil" ? (p16pos ? "Блок-позитивний (LAST): підтримує HSIL." : "Не блок-позитивний: не підтримує HSIL.") : "Поріг CAP — ≥ 70 % пухлинних клітин.") : "") +
          resultText(p16Text, "Оцініть патерн — тут з'явиться формулювання."))
      );
    },
  });
}

/* ---------- endometrial molecular classification ---------- */

const TRI = (yes, no) => [["yes", yes], ["no", no], ["na", "не досліджено"]];
const INFO = {
  POLEmut: ["pos", "Сприятливий прогноз. FIGO 2023: у стадіях I–II — IAmPOLEmut."],
  MMRd: ["info", "Проміжний прогноз; кандидати на імунотерапію; потрібна оцінка на синдром Лінча (див. MMR)."],
  p53abn: ["bad", "Несприятливий прогноз. FIGO 2023: обмежена тілом матки з будь-якою інвазією міометрія — IICmp53abn."],
  NSMP: ["info", "Проміжний прогноз; уточнюється морфологією, ступенем, ER, L1CAM."],
};

export function endomolTool(root) {
  mount(root, {
    stores: { s: ["endomol", () => ({ pole: "na", mmr: "na", p53: "na" })] },
    view: ({ s: st }) => {
      const r = endoClass(st.pole, st.mmr, st.p53);
      const text = r.cls
        ? `Молекулярна група карциноми ендометрія (WHO 2020): ${r.cls === "NSMP" && st.pole === "na" ? "ймовірно NSMP" : r.cls}. POLE — ${{ yes: "патогенна мутація", no: "без мутації", na: "не досліджено" }[st.pole]}; MMR — ${{ yes: "дефіцит (dMMR)", no: "збережено (pMMR)", na: "не досліджено" }[st.mmr]}; p53 — ${{ yes: "аберантний", no: "дикий тип", na: "не досліджено" }[st.p53]}.${r.caveat ? ` ${r.caveat}` : ""}`
        : "";
      return split(block("Класифікатори",
        `<div class="mmr">` +
          `<div class="mmr-row"><span class="mk">POLE (екзонуклеазний домен)</span>${seg("s.pole", st.pole, TRI("патогенна мутація", "без мутації"), "POLE")}</div>` +
          `<div class="mmr-row"><span class="mk">MMR (ІГХ)</span>${seg("s.mmr", st.mmr, TRI("дефіцит (dMMR)", "збережено (pMMR)"), "MMR")}</div>` +
          `<div class="mmr-row"><span class="mk">p53 (ІГХ)</span>${seg("s.p53", st.p53, TRI("аберантний", "дикий тип"), "p53")}</div>` +
        `</div>`),
        (r.cls ? verdict(INFO[r.cls][0], r.cls === "NSMP" && st.pole === "na" ? "Ймовірно NSMP" : r.cls, INFO[r.cls][1]) : verdict("warn", "Недостатньо даних", r.caveat)) +
        (r.cls && r.caveat ? `<p class="why">${esc(r.caveat)}</p>` : "") +
        resultText(text, "Вкажіть результати MMR і p53 (і POLE, якщо досліджено)."));
    },
  });
}
