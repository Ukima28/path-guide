// Path Guide: TOOLS tab — the pathologist's calculators ported from MORPHEOS (SPEC "Tools").
// Home: categories with tool cards and a search box (name, description, category).
// "Обране": a star on each card and on the tool screen; favourite tiles on top of the home,
// in the order they were added (localStorage "tools.fav", a list of tool ids).
// Tool screen: the tool, "?" with its manual, the reference-aid line. Ukrainian wording as in
// MORPHEOS (apps/web/src/pages/Tools.tsx). Values stay in this browser (localStorage).
// URL: #tools, #tools/<tool id>. Independent module: reads nothing from the other tabs.
import { CATS as MORPHEOS_CATS } from "./catalog.js";
import counter from "./counter.js";
import * as DG from "./defs-grade.js";
import * as DN from "./defs-nonneo.js";
import { OWN } from "./defs-own.js";
import * as DP from "./defs-prog.js";
import * as DR from "./defs-resp.js";
import gleason from "./gleason-tool.js";
import her2 from "./her2.js";
import hpf from "./hpf.js";
import { endomolTool, mmrTool, p53Tool } from "./ihc-mol.js";
import { erprTool, hscoreTool, tilsTool } from "./ihc-simple.js";
import { MANUALS } from "./manuals.js";
import microscope from "./microscope.js";
import pdl1 from "./pdl1.js";
import { manualHtml, scoreTool } from "./score-tool.js";
import { dialog, esc } from "./ui.js";

/** Tool screens by id; a catalog tool without a screen is shown as "незабаром" (MORPHEOS). */
const SCREENS = {
  microscope, hpf, counter,
  pdl1, erpr: erprTool, her2, hscore: hscoreTool, mmr: mmrTool, p53: p53Tool, endomol: endomolTool, tils: tilsTool,
  gleason,
};
// Catalog: MORPHEOS order, with Path Guide's own tools (defs-own.js) placed after the tool
// they follow in their category.
const CATS = MORPHEOS_CATS.map((c) => ({ ...c, tools: [...c.tools] }));
for (const o of OWN) {
  const tools = CATS.find((c) => c.id === o.cat).tools;
  const at = tools.findIndex((t) => t.id === o.after);
  if (at < 0) throw new Error(`Tools: no ${o.after} for ${o.tool.id}`);
  tools.splice(at + 1, 0, { ...o.tool, own: o.def });
}
// Data-described tools: the Def object named in the catalog, rendered by the shared engine.
const DEFS = { ...DG, ...DN, ...DP, ...DR };
for (const c of CATS)
  for (const t of c.tools)
    if (t.own) SCREENS[t.id] = scoreTool(t.id, t.own);
    else if (t.def) {
      if (!DEFS[t.def]) throw new Error(`Tools: no ${t.def} for ${t.id}`);
      SCREENS[t.id] = scoreTool(t.id, DEFS[t.def]);
    }

/** Manual of a tool: from its Def, a named Manual, or the HTML of a custom screen. */
const manualOf = (t) =>
  t.own ? manualHtml(t.own.manual) : t.def ? manualHtml(DEFS[t.def].manual) : t.manual ? manualHtml(DEFS[t.manual]) : MANUALS[t.id];

let query = ""; // search text, kept while the tab is open

/* ---------- Обране ---------- */

const FAV_KEY = "tools.fav";
function loadFav() {
  try {
    const v = JSON.parse(localStorage.getItem(FAV_KEY) ?? "[]");
    return Array.isArray(v) ? v.filter((id) => typeof id === "string") : [];
  } catch {
    return [];
  }
}
function toggleFav(id) {
  const fav = loadFav();
  const next = fav.includes(id) ? fav.filter((x) => x !== id) : [...fav, id];
  try {
    localStorage.setItem(FAV_KEY, JSON.stringify(next));
  } catch {
    /* private mode: the star works until the page is closed */
  }
  return next;
}
// Pixel star (9×9 grid): outline when off, filled when on.
const STAR_PTS = "4.5,0.5 5.7,3.3 8.6,3.4 6.3,5.3 7.1,8.4 4.5,6.7 1.9,8.4 2.7,5.3 0.4,3.4 3.3,3.3";
const starBtn = (t, on, cls = "") =>
  `<button class="pg-btn star${cls}" type="button" data-fav="${esc(t.id)}" aria-pressed="${on}" ` +
  `aria-label="${esc(t.name)}: ${on ? "прибрати з обраного" : "додати в обране"}" title="${on ? "Прибрати з обраного" : "Додати в обране"}">` +
  `<svg viewBox="0 0 9 9" aria-hidden="true"><polygon points="${STAR_PTS}"/></svg></button>`;

function findTool(id) {
  for (const c of CATS) {
    const t = c.tools.find((x) => x.id === id && SCREENS[x.id]);
    if (t) return { cat: c, tool: t };
  }
  return null;
}

const matches = (t, c, q) => !q || `${t.name} ${t.desc} ${c.name}`.toLowerCase().includes(q);

function cardHtml(t, fav, where) {
  if (!SCREENS[t.id])
    return `<div class="tcard pg-window soon" aria-disabled="true"><span class="tn">${esc(t.name)}</span><span class="td">${esc(t.desc)}</span><span class="pg-badge">незабаром</span></div>`;
  return (
    `<div class="tcw"><a class="tcard pg-window" href="#tools/${t.id}"><span class="tn">${esc(t.name)}</span><span class="td">${esc(t.desc)}</span></a>` +
    starBtn(t, fav.includes(t.id), ` ${where}`) + `</div>`
  );
}

function cardsHtml() {
  const q = query.trim().toLowerCase();
  const fav = loadFav();
  const favTools = fav.map(findTool).filter((f) => f && matches(f.tool, f.cat, q));
  const cats = CATS.map((c) => ({ ...c, tools: c.tools.filter((t) => matches(t, c, q)) })).filter((c) => c.tools.length);
  if (!cats.length) return `<p class="muted">Нічого не знайдено.</p>`;
  const favHtml = favTools.length
    ? `<section class="tcat fav"><div class="tch"><h3>Обране</h3></div><div class="tgrid">` +
      favTools.map((f) => cardHtml(f.tool, fav, "in-fav")).join("") + `</div></section>`
    : "";
  return favHtml + cats.map((c) => {
    const ready = CATS.find((x) => x.id === c.id).tools.filter((t) => SCREENS[t.id]).length;
    return (
      `<section class="tcat"><div class="tch"><h3>${esc(c.name)}</h3>${ready ? "" : '<span class="pg-badge">у розробці</span>'}</div>` +
      `<div class="tgrid">${c.tools.map((t) => cardHtml(t, fav, "in-cat")).join("")}</div></section>`
    );
  }).join("");
}

function renderHome(view) {
  view.innerHTML =
    `<section class="tools">` +
    `<div class="thead"><h2>Інструменти</h2>` +
    `<p class="muted">Калькулятори й розрахунки для щоденної роботи. Значення зберігаються лише в цьому браузері.</p>` +
    `<p class="muted small">Довідкові інструменти для фахівців: не замінюють професійного судження — перевіряйте за першоджерелом (кнопка «?» на екрані інструмента).</p></div>` +
    `<div class="bar"><div class="pg-field field">` +
    `<label class="pg-field__label" for="tlq">Пошук інструмента</label>` +
    `<input class="pg-field__input" id="tlq" type="search" autocomplete="off" spellcheck="false" enterkeyhint="search" placeholder="Пошук: назва чи призначення інструмента"></div>` +
    `<button class="pg-btn clr" type="button"${query ? "" : " hidden"}>× Скинути фільтри</button></div>` +
    `<div class="tcats">${cardsHtml()}</div></section>`;
  const input = view.querySelector("#tlq");
  const clr = view.querySelector(".clr");
  const cats = view.querySelector(".tcats");
  input.value = query;
  const show = () => {
    cats.innerHTML = cardsHtml();
    clr.hidden = !query.trim();
  };
  // Star: toggle, redraw, keep the keyboard focus on the same star.
  cats.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-fav]");
    if (!b) return;
    const where = b.classList.contains("in-fav") ? "in-fav" : "in-cat";
    toggleFav(b.dataset.fav);
    show();
    const same = cats.querySelector(`button[data-fav="${CSS.escape(b.dataset.fav)}"].${where}`) ??
      cats.querySelector(`button[data-fav="${CSS.escape(b.dataset.fav)}"]`);
    same?.focus();
  });
  input.addEventListener("input", () => {
    query = input.value;
    show();
  });
  clr.addEventListener("click", () => {
    query = "";
    input.value = "";
    show();
    input.focus();
  });
}

function renderTool(view, cat, tool) {
  view.innerHTML =
    `<section class="tools tool">` +
    `<a class="pg-btn pg-btn--sm back" href="#tools">◀ Назад</a>` +
    `<div class="thead row-h"><div><h2>${esc(tool.name)}</h2><p class="muted">${esc(cat.name)} · ${esc(tool.desc)}</p></div>` +
    `<div class="tbtns">${starBtn(tool, loadFav().includes(tool.id))}` +
    `<button class="pg-btn help" type="button" aria-label="Методологія й сфера застосування" title="Методологія й сфера застосування">?</button></div></div>` +
    `<div class="tbody"></div>` +
    `<p class="muted small">Довідковий інструмент для фахівців; не замінює професійного судження. Методологія й джерела — кнопка «?».</p>` +
    `</section>`;
  view.querySelector(".help").addEventListener("click", () =>
    dialog(tool.name, `<div class="man">${manualOf(tool) ?? '<p class="muted">Опис готується.</p>'}</div>`));
  const st = view.querySelector(".tbtns .star");
  st.addEventListener("click", () => {
    const on = toggleFav(tool.id).includes(tool.id);
    st.setAttribute("aria-pressed", String(on));
    st.setAttribute("aria-label", `${tool.name}: ${on ? "прибрати з обраного" : "додати в обране"}`);
    st.title = on ? "Прибрати з обраного" : "Додати в обране";
  });
  SCREENS[tool.id](view.querySelector(".tbody"));
}

VIEWS.tools = (view) => {
  const id = decodeURIComponent(location.hash.slice(1)).split("/")[1] || "";
  const f = id ? findTool(id) : null;
  if (id && !f) {
    location.replace("#tools");
    return;
  }
  if (f) renderTool(view, f.cat, f.tool);
  else renderHome(view);
  window.scrollTo(0, 0);
};
