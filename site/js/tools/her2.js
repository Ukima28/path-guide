// "HER2", ported from MORPHEOS apps/web/src/tools/Her2.tsx (commit 5c275bb): IHC and ISH —
// breast (ASCO/CAP 2018/2023), stomach and GEJ, colon (HERACLES).
import { fmtN, num } from "./calc.js";
import { her2BreastIhc, her2Crc, her2GastricResection, ishFinal, ishGroup } from "./ihc.js";
import { block, check, field, fieldDiv, kv, mount, numIn, resultText, seg, select, split, verdict } from "./ui.js";

const p = (s) => {
  const x = num(s);
  return x != null && x >= 0 && x <= 100 ? x : null;
};
const pos = (s) => {
  const x = num(s);
  return x != null && x > 0 ? x : null;
};

const BREAST_IHC = {
  "3+": ["HER2 3+", "pos", "HER2-позитивний."],
  "2+": ["HER2 2+", "warn", "Сумнівний (equivocal): потрібне дослідження ISH. Якщо ISH негативна — HER2-low."],
  "1+": ["HER2 1+", "neg", "HER2-негативний, HER2-low."],
  "0+": ["HER2 0 з мембранним забарвленням", "neg", "HER2-негативний, HER2-ultralow (неповне ледь помітне забарвлення в ≤ 10 % клітин)."],
  "0": ["HER2 0", "neg", "HER2-негативний, без забарвлення (HER2-null)."],
};
const OTHER_IHC = {
  "3+": ["HER2 3+", "pos", "HER2-позитивний."],
  "2+": ["HER2 2+", "warn", "Сумнівний: потрібне дослідження ISH (позитивне — HER2:CEP17 ≥ 2,0)."],
  "1+": ["HER2 1+", "neg", "HER2-негативний."],
  "0+": ["HER2 0", "neg", "HER2-негативний."],
  "0": ["HER2 0", "neg", "HER2-негативний."],
};
const CRC = {
  pos: ["HER2-позитивний", "pos", "3+ у ≥ 50 % пухлинних клітин (HERACLES)."],
  ish: ["Сумнівний", "warn", "2+ (або 2+ і 3+ разом) у ≥ 50 % клітин: потрібне ISH, позитивне — HER2:CEP17 ≥ 2,0 у ≥ 50 % клітин."],
  neg: ["HER2-негативний", "neg", "Забарвлення 2+–3+ менш ніж у 50 % пухлинних клітин."],
};

export default function her2(root) {
  mount(root, {
    stores: { s: ["her2", () => ({
      organ: "breast", ci: "", cwm: "", inc: "",
      spec: "res", gs: "", gm: "", gf: "", bx: "0",
      c3: "", c2: "",
      cells: "", her2: "", cep: "", recount: false, ihcManual: "",
    })] },
    view: ({ s: st }) => {
      /* IHC */
      let ihc = null;
      if (st.organ === "breast" && (st.ci || st.cwm || st.inc)) ihc = her2BreastIhc(p(st.ci) ?? 0, p(st.cwm) ?? 0, p(st.inc) ?? 0);
      if (st.organ === "gastric") ihc = st.spec === "bx" ? st.bx : st.gs || st.gm || st.gf ? her2GastricResection(p(st.gs) ?? 0, p(st.gm) ?? 0, p(st.gf) ?? 0) : null;
      const crc = st.organ === "crc" && (st.c3 || st.c2) ? her2Crc(p(st.c3) ?? 0, p(st.c2) ?? 0) : null;
      const sumBad = st.organ === "breast" ? (p(st.ci) ?? 0) + (p(st.cwm) ?? 0) + (p(st.inc) ?? 0) > 100
        : st.organ === "gastric" && st.spec === "res" ? (p(st.gs) ?? 0) + (p(st.gm) ?? 0) + (p(st.gf) ?? 0) > 100
        : st.organ === "crc" ? (p(st.c3) ?? 0) + (p(st.c2) ?? 0) > 100 : false;

      /* ISH */
      const cells = pos(st.cells);
      const h = pos(st.her2);
      const c = pos(st.cep);
      const avgH = cells && h != null ? h / cells : null;
      const avgC = cells && c != null ? c / cells : null;
      const ratio = avgH != null && avgC ? avgH / avgC : null;
      const group = st.organ === "breast" && ratio != null && avgH != null ? ishGroup(ratio, avgH) : null;
      const ihcForIsh = ihc ?? (st.ihcManual || null);
      const fin = group ? ishFinal(group, ihcForIsh, st.recount) : null;
      const ishPosOther = st.organ !== "breast" && ratio != null ? ratio >= 2 : null;

      const v = ihc ? (st.organ === "breast" ? BREAST_IHC : OTHER_IHC)[ihc] : null;
      const crcV = crc ? CRC[crc] : null;
      const ishText = ratio != null && avgH != null
        ? `ISH (двозондовий метод, ${fmtN(cells, 0)} клітин): HER2 ${fmtN(avgH, 2)} сигналу на клітину, CEP17 ${fmtN(avgC, 2)}, співвідношення HER2/CEP17 ${fmtN(ratio, 2)}` +
          (group ? ` — група ${group}. ${fin.text}${fin.status === "neg" && ihcForIsh === "2+" ? " Категорія HER2-low (ІГХ 2+, ISH негативна)." : ""}` : `. ${ishPosOther ? "Ампліфікація HER2 (HER2-позитивний)." : "Ампліфікації HER2 немає."}`)
        : "";
      const organName = { breast: "молочна залоза", gastric: "шлунок / стравохідно-шлунковий перехід", crc: "товста кишка" }[st.organ];
      // With ISH present, "сумнівний" is enough for 2+: ISH gives the conclusion.
      const ihcText = v ? `HER2 (ІГХ, ${organName}): ${v[0].replace("HER2 ", "")}. ${ihc === "2+" && ishText ? "Сумнівний (equivocal)." : v[2]}` : crcV ? `HER2 (ІГХ, ${organName}): ${crcV[0].toLowerCase()} — ${crcV[2]}` : "";
      const text = [ihcText, ishText].filter(Boolean).join(" ");

      let ihcBody = "";
      if (st.organ === "breast")
        ihcBody = `<div class="fgrid g3">` +
          field("Повне сильне мембранне, % клітин", numIn("s.ci", st.ci)) +
          field("Повне слабке чи помірне, % клітин", numIn("s.cwm", st.cwm)) +
          field("Неповне ледь помітне, % клітин", numIn("s.inc", st.inc)) + `</div>`;
      if (st.organ === "gastric")
        ihcBody = fieldDiv("Матеріал", seg("s.spec", st.spec, [["res", "Резекція"], ["bx", "Біопсія"]], "Матеріал")) +
          (st.spec === "res"
            ? `<div class="fgrid g3">` +
                field("Сильне, % клітин", numIn("s.gs", st.gs)) +
                field("Слабке чи помірне, % клітин", numIn("s.gm", st.gm)) +
                field("Ледь помітне, % клітин", numIn("s.gf", st.gf)) +
                `<p class="hint wide">Мембранне забарвлення повне, базолатеральне чи латеральне (ледь помітне — у будь-якій частині мембрани); поріг — 10 % пухлинних клітин.</p></div>`
            : field("Найсильніше забарвлення в кластері ≥ 5 когезивних пухлинних клітин",
                select("s.bx", st.bx, [["0", "Немає"], ["1+", "Ледь помітне (1+)"], ["2+", "Слабке чи помірне повне / базолатеральне / латеральне (2+)"], ["3+", "Сильне повне / базолатеральне / латеральне (3+)"]]), "", "site"));
      if (st.organ === "crc")
        ihcBody = `<div class="fgrid g3">` +
          field("Сильне (3+), % клітин", numIn("s.c3", st.c3)) +
          field("Помірне (2+), % клітин", numIn("s.c2", st.c2)) +
          `<p class="hint wide">Мембранне забарвлення повне, базолатеральне чи латеральне.</p></div>`;

      return split(
        block("Імуногістохімія",
          ihcBody +
          (sumBad ? `<p class="errbox">Сума часток більша за 100 %.</p>` : ""),
          seg("s.organ", st.organ, [["breast", "Молочна залоза"], ["gastric", "Шлунок"], ["crc", "Товста кишка"]], "Орган")) +
        block("In situ гібридизація (ISH)",
          `<div class="fgrid g3">` +
            field("Підраховано клітин", numIn("s.cells", st.cells, { ph: "щонайменше 20" })) +
            field("Сигналів HER2 (сума)", numIn("s.her2", st.her2)) +
            field("Сигналів CEP17 (сума)", numIn("s.cep", st.cep)) +
          `</div>` +
          (cells != null && cells < 20 ? `<p class="why">Настанови вимагають підрахунку щонайменше 20 клітин.</p>` : "") +
          (group && group >= 2 && group <= 4
            ? (!ihc ? field("ІГХ на тому самому зразку", select("s.ihcManual", st.ihcManual, [["", "Не вказано"], ["0", "0"], ["1+", "1+"], ["2+", "2+"], ["3+", "3+"]]), "", "site") : "") +
              (ihcForIsh === "2+" ? check("s.recount", st.recount, "Повторний сліпий підрахунок (≥ 20 клітин у ділянці ІГХ 2+) підтвердив ту саму групу", "hrow small") : "")
            : "")),
          (v && !sumBad ? verdict(v[1], v[0], v[2]) : "") +
          (crcV && !sumBad ? verdict(crcV[1], crcV[0], crcV[2]) : "") +
          (ratio != null
            ? kv([
                ["HER2 на клітину", fmtN(avgH, 2)],
                ["CEP17 на клітину", fmtN(avgC, 2)],
                ["HER2 / CEP17", fmtN(ratio, 2)],
                ...(group ? [["Група ISH", String(group)]] : []),
              ])
            : "") +
          (fin ? verdict(fin.status === "pos" ? "pos" : fin.status === "neg" ? "neg" : "warn", `Група ${group}`, fin.text) : "") +
          (ishPosOther != null ? verdict(ishPosOther ? "pos" : "neg", ishPosOther ? "Ампліфікація HER2" : "Ампліфікації немає",
            `HER2/CEP17 ${fmtN(ratio, 2)} (поріг ≥ 2,0)${st.organ === "crc" ? "; для HERACLES — у ≥ 50 % клітин" : ""}.`) : "") +
          resultText(text, "Заповніть ІГХ і/або ISH — тут з'явиться формулювання."),
      );
    },
  });
}
