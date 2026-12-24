// "Лічильник клітин і Ki-67", ported from MORPHEOS apps/web/src/tools/Counter.tsx (commit 5c275bb):
// categories on keys 1–9, 0; Backspace / Ctrl+Z undo the last count; a target with a sound;
// shares and "per 100"; with the "Ki-67" preset the Ki-67 panel below gives the index.
import { fmtN, pct, per100, plural } from "./calc.js";
import { KI67_STORE, ki67Panel } from "./ihc-simple.js";
import { ICON, block, btn, check, esc, field, kv, mount, resultText, select, split, toast } from "./ui.js";

const KEYS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"];
const PRESETS = [
  { id: "ki67", name: "Ki-67", cats: ["Ki-67+ пухлинні", "Ki-67− пухлинні"], target: 500 },
  { id: "two", name: "Два класи", cats: ["Позитивні", "Негативні"], target: 500 },
  { id: "three", name: "Три класи", cats: ["Клас 1", "Клас 2", "Клас 3"] },
  { id: "iel", name: "Інтраепітеліальні лімфоцити", cats: ["Ентероцити", "Лімфоцити (IEL)"], base: 0, target: 100 },
  { id: "myelo", name: "Мієлограма", target: 500,
    cats: ["Бласти", "Промієлоцити", "Мієлоцити", "Метамієлоцити", "Нейтрофіли (паличко- і сегментоядерні)", "Еозинофіли й базофіли", "Моноцити", "Лімфоцити", "Плазмоцити", "Еритроїдні"] },
];
const fromPreset = (id) => {
  const p = PRESETS.find((x) => x.id === id) ?? PRESETS[0];
  return { preset: p.id, cats: [...p.cats], counts: p.cats.map(() => 0), log: [], target: p.target ?? 0, base: p.base ?? -1, sound: true };
};

/** Click on each count and two tones at the target, to count without looking up. */
let ac = null;
function beep(kind) {
  try {
    ac ??= new AudioContext();
    const tones = kind === "tick" ? [[1400, 0, 0.03]] : [[880, 0, 0.12], [1320, 0.14, 0.18]];
    for (const [f, at, len] of tones) {
      const o = ac.createOscillator();
      const g = ac.createGain();
      o.frequency.value = f;
      o.connect(g);
      g.connect(ac.destination);
      const t = ac.currentTime + at;
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(kind === "tick" ? 0.08 : 0.18, t + 0.005);
      g.gain.exponentialRampToValueAtTime(0.0001, t + len);
      o.start(t);
      o.stop(t + len + 0.02);
    }
  } catch {
    /* no sound in this browser */
  }
}

const inField = (e) => !!e.target?.closest?.("input:not([type=checkbox]), textarea, select, [contenteditable]");

export default function counter(root) {
  let edit = false;
  let hit = -1;
  const total = (st) => st.counts.reduce((a, x) => a + x, 0);

  const h = mount(root, {
    stores: { c: ["counter", () => fromPreset("ki67")], k: KI67_STORE },
    act: {
      edit: () => { edit = !edit; h.paint(); },
      bump: (S, i) => bump(i),
      undo: () => undo(),
      reset: (S) => replace({ ...S.c, counts: S.c.counts.map(() => 0), log: [] }, "Підрахунок скинуто"),
      addCat: (S) => ({ ...S, c: { ...S.c, cats: [...S.c.cats, `Клас ${S.c.cats.length + 1}`], counts: [...S.c.counts, 0] } }),
      delCat: (S, i) => {
        const st = S.c;
        replace({ ...st, cats: st.cats.filter((_, j) => j !== i), counts: st.counts.filter((_, j) => j !== i), log: st.log.filter((x) => x !== i).map((x) => (x > i ? x - 1 : x)), base: st.base === i ? -1 : st.base > i ? st.base - 1 : st.base }, "Категорію прибрано");
      },
    },
    view: (S) => view(S),
  });

  // Changing the preset resets the count (with "Повернути" in the toast).
  root.addEventListener("change", (e) => {
    if (!e.target.matches?.("[data-preset]")) return;
    replace({ ...fromPreset(e.target.value), sound: h.get().c.sound }, "Набір змінено, підрахунок скинуто");
  });

  const putC = (c) => h.put({ ...h.get(), c });
  function bump(i) {
    const s = h.get().c;
    if (i >= s.cats.length) return;
    const t = total(s) + 1;
    putC({ ...s, counts: s.counts.map((x, j) => (j === i ? x + 1 : x)), log: [...s.log, i].slice(-5000) });
    hit = i;
    root.querySelector(`.key[data-i="${i}"]`)?.classList.add("hit");
    setTimeout(() => {
      if (hit === i) {
        hit = -1;
        root.querySelector(`.key[data-i="${i}"]`)?.classList.remove("hit");
      }
    }, 140);
    if (s.sound) beep(s.target > 0 && t === s.target ? "done" : "tick");
  }
  function undo() {
    const s = h.get().c;
    const i = s.log[s.log.length - 1];
    if (i == null) return;
    putC({ ...s, counts: s.counts.map((x, j) => (j === i ? Math.max(0, x - 1) : x)), log: s.log.slice(0, -1) });
  }
  /** Reset (or another preset), with the old count recoverable from the toast. */
  function replace(next, msg) {
    const prev = h.get().c;
    putC(next);
    if (prev.counts.some((x) => x > 0)) toast(msg, { ms: 7000, action: { label: "Повернути", run: () => putC(prev) } });
  }

  const onKey = (e) => {
    if (!root.isConnected) {
      window.removeEventListener("keydown", onKey);
      return;
    }
    if (e.ctrlKey || e.metaKey || e.altKey) {
      if ((e.ctrlKey || e.metaKey) && e.code === "KeyZ" && !inField(e)) {
        e.preventDefault();
        undo();
      }
      return;
    }
    if (inField(e) || document.querySelector("dialog[open]")) return;
    const i = KEYS.indexOf(e.key);
    if (i >= 0) {
      e.preventDefault();
      if (!e.repeat) bump(i);
    } else if (e.key === "Backspace") {
      e.preventDefault();
      undo();
    }
  };
  window.addEventListener("keydown", onKey);

  function view(S) {
    const st = S.c;
    const tot = total(st);
    const done = st.target > 0 && tot >= st.target;
    const baseN = st.base >= 0 ? st.counts[st.base] ?? 0 : 0;
    const per = st.base >= 0 && baseN ? st.cats.flatMap((c, i) => (i === st.base ? [] : [`${c}: ${fmtN(per100(st.counts[i], baseN), 1)} на 100 (${st.cats[st.base]})`])) : [];
    const text = tot ? `Підраховано ${tot} ${plural(tot, ["клітину", "клітини", "клітин"])}: ${st.cats.map((c, i) => `${c} — ${st.counts[i]} (${pct(st.counts[i], tot)})`).join(", ")}.${per.length ? ` ${per.join("; ")}.` : ""}` : "";
    const editor = edit
      ? `<div class="cats-edit">` +
          st.cats.map((c, i) =>
            `<div class="hrow"><kbd class="kbd">${KEYS[i]}</kbd>` +
            `<input class="inp" type="text" autocomplete="off" data-k="c.cats.${i}" value="${esc(c)}" aria-label="Назва категорії ${KEYS[i]}">` +
            btn("delCat", ICON.close, { i, cls: "ghost icon", title: "Прибрати категорію", disabled: st.cats.length < 2 }) + `</div>`).join("") +
          (st.cats.length < KEYS.length ? btn("addCat", `${ICON.plus} Категорія`) : "") +
        `</div>`
      : "";
    const keys = st.cats.map((c, i) =>
      `<button type="button" class="key${hit === i ? " hit" : ""}" data-a="bump" data-i="${i}">` +
      `<kbd class="kbd">${KEYS[i]}</kbd><span class="kn">${st.counts[i]}</span><span class="kname">${esc(c)}</span><span class="kp">${pct(st.counts[i], tot)}</span></button>`).join("");
    const ki = st.preset === "ki67" ? ki67Panel(S.k, { pos: st.counts[0] ?? 0, total: (st.counts[0] ?? 0) + (st.counts[1] ?? 0) }) : null;
    const per100Kv = st.base >= 0 && baseN > 0 ? kv(st.cats.flatMap((c, i) => (i === st.base ? [] : [[`${c} на 100 (${st.cats[st.base]})`, fmtN(per100(st.counts[i], baseN), 1)]]))) : "";
    return split(
      block("Набір категорій",
        `<div class="fgrid g3">` +
          field("Набір", `<select class="inp" data-preset>${PRESETS.map((p) => `<option value="${p.id}"${p.id === st.preset ? " selected" : ""}>${esc(p.name)}</option>`).join("")}</select>`) +
          field("Ціль, клітин", select("c.target", st.target, [[0, "Без цілі"], ...[100, 200, 300, 500, 1000, 2000].map((n) => [n, String(n)])], { numeric: true })) +
          field("Показник «на 100»", select("c.base", st.base, [[-1, "Не показувати"], ...st.cats.map((c, i) => [i, `на 100: ${c}`])], { numeric: true })) +
        `</div>` + editor,
        btn("edit", "Налаштувати", { cls: edit ? "on" : "", pressed: edit })) +
      block("Підрахунок",
        `<div class="keys">${keys}</div>` +
        `<div class="total"><span>Усього: <b>${tot}</b>${st.target > 0 ? `<span class="muted"> із ${st.target}</span>` : ""}</span>` +
        (st.target > 0 ? `<span class="bar-t" aria-hidden="true"><i style="width:${Math.min(100, (tot / st.target) * 100)}%"></i></span>` : "") + `</div>` +
        (done ? `<p class="ok">Ціль досягнуто: ${tot} ${plural(tot, ["клітина", "клітини", "клітин"])}. Можна рахувати далі.</p>` : "") +
        `<p class="hint">Клавіші 1–9 і 0 — категорії (працюють, коли курсор не в полі введення); Backspace — скасувати останнє. Підрахунок зберігається в браузері й переживає оновлення сторінки.</p>`,
        check("c.sound", st.sound, "Звук", "hrow small snd") +
        btn("undo", "Скасувати останнє", { title: "Backspace або Ctrl+Z", disabled: !st.log.length }) +
        btn("reset", "Скинути", { cls: "danger", disabled: !tot })) +
      (ki ? ki.fields : ""),
      per100Kv + (ki ? ki.result : resultText(text, "Почніть рахувати — тут з'явиться формулювання.")),
    );
  }
}
