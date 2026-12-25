// Path Guide: search shared by the WHO groups and TNM 9 viewers (SPEC "Search in WHO groups and
// TNM 9"). Results over all systems stand in place of the page; a click opens the place.
"use strict";

// Words that alone never tie a line to a query ("tumours of the lung").
const SMALL_WORDS = /^(a|an|and|by|in|of|on|or|the|to|with)$/;

const goTo = (hash, show) => {
  if (location.hash === hash) show();
  else location.hash = hash; // the router draws the page
};

// finder: units = sections or sites in book order, {system, name, href, under}: under = normalised
// names of the system and the unit, words of which alone do not find every line below; entries = their lines in
// book order, {unit, own, ctx}: normalised text of the line and of what it stands under; name =
// the entry is the unit itself; forms = code forms (WHO).
// Returns the units with hits, those found by their own name first, then by their system.
function findUnits(entries, q, isCode) {
  const words = norm(q).trim().replace(/\b(c\d\d)(\d)\b/g, "$1.$2").split(/\s+/);
  const key = words.join("");
  let hits = isCode?.(key) ? entries.filter((e) => e.forms?.some((f) => f.startsWith(key))) : [];
  if (!hits.length) {
    const strong = words.filter((w) => !SMALL_WORDS.test(w));
    hits = entries.filter(
      (e) =>
        words.every((w) => e.own.includes(w) || e.ctx.includes(w)) &&
        (e.name ||
          words.every((w) => e.own.includes(w)) ||
          strong.some((w) => e.own.includes(w) && !e.unit.under.includes(w))),
    );
  }
  const units = new Map();
  for (const e of hits) {
    if (!units.has(e.unit)) units.set(e.unit, { unit: e.unit, rank: 2, rows: [] });
    const u = units.get(e.unit);
    if (e.name) u.rank = words.every((w) => e.own.includes(w)) ? 0 : 1;
    else u.rows.push(e);
  }
  return { count: hits.length, units: [...units.values()].sort((a, b) => a.rank - b.rank) };
}

// Search of one viewer. rowsHtml(rows, link) draws the found lines of a unit, link(entry, html)
// makes a line clickable; open(entry) shows its place. The query is kept while switching tabs.
function createFinder({ entries, isCode, rowsHtml, open, show }) {
  let query = "";
  let last = ""; // query of the opened result, for the way back
  let limit = PAGE_SIZE;
  let shown = []; // entries of the drawn links
  let els = null;

  const link = (entry, html, cls = "fr") =>
    `<a class="${cls}" href="${entry.unit.href}" data-hit="${shown.push(entry) - 1}">${html}</a>`;

  function draw() {
    const on = Boolean(query.trim());
    els.section.classList.toggle("finding", on);
    els.page.hidden = on;
    els.found.hidden = !on;
    els.back.hidden = on || !last;
    els.back.title = `Results for “${last.trim()}”`;
    els.status.textContent = "";
    if (!on) return;
    const { count, units } = findUnits(entries(), query, isCode);
    els.status.textContent = `${count} found`;
    shown = [];
    let left = limit;
    let more = false;
    let system = null;
    let html = "";
    for (const { unit, rows } of units) {
      if (left <= 0) {
        more = true;
        break;
      }
      if (unit.system !== system) html += `<h2 class="gh">${esc(unit.system)}</h2>`;
      system = unit.system;
      html += `<h3 class="fu">${link({ unit, name: true }, `<span>${esc(unit.name)}</span>`, "ful")}</h3>`;
      html += rowsHtml(rows.slice(0, left), link);
      more = rows.length > left;
      left -= Math.max(1, rows.length);
    }
    els.found.innerHTML = count ? html + (more ? MORE_HTML : "") : nothingHtml(query);
  }

  function wire(view) {
    // the way back stands in the search box, which is empty then and always visible
    view
      .querySelector(".search .clr")
      .insertAdjacentHTML("beforebegin", `<button class="backf" type="button" hidden>← Results</button>`);
    els = {
      section: view.firstElementChild,
      page: view.querySelector(".page"),
      found: view.querySelector(".found"),
      back: view.querySelector(".backf"),
      status: view.querySelector(".meta"),
      ready: false,
    };
    const mine = els;
    els.search = wireSearch(view, (q) => {
      query = q;
      last = "";
      limit = PAGE_SIZE;
      if (!mine.ready) return;
      scrollUp(els.section);
      draw();
    });
    els.search.input.value = query;
    view.querySelector(".clr").hidden = !query;
    els.found.addEventListener("click", (e) => {
      if (e.target.closest(".moreb")) {
        limit += PAGE_SIZE;
        draw();
        els.found.querySelector(".moreb")?.focus({ preventScroll: true });
        return;
      }
      const a = e.target.closest("[data-hit]");
      if (!a || e.ctrlKey || e.metaKey || e.shiftKey) return;
      e.preventDefault();
      const entry = shown[Number(a.dataset.hit)];
      const q = query;
      els.search.set("");
      last = q;
      open(entry);
    });
    els.back.addEventListener("click", () => els.search.set(last));
    // a system or site picked in a list closes the search
    view.querySelector(".cols").addEventListener("click", (e) => {
      const a = e.target.closest(".slots a, .phone-sites a");
      if (!a) return;
      els.search.set("");
      if (a.getAttribute("href") === location.hash) show();
    });
  }

  // The data is there: draw the results if a query was kept.
  function ready() {
    els.ready = true;
    draw();
  }

  return { wire, ready };
}

// Page of a viewer: title band with the search box, list of systems at the left edge, content.
function viewerHtml(ref, cls, label, placeholder, sideLabel, page) {
  return (
    `<section class="${cls}">` +
    heroHtml(ref.tab, `q-${ref.id}`, label, placeholder) +
    `<div class="in cols">${panelHtml("Systems", sideLabel, "slots")}` +
    `<div class="col"><p class="meta vh" role="status"></p><div class="found" hidden></div>` +
    `<div class="page">${page}</div></div></div></section>`
  );
}

// The line a result points to: in the middle of the window, for the keyboard and the eye.
function showHit(el) {
  if (!el) return;
  el.tabIndex = -1;
  el.scrollIntoView({ block: el.matches(".tpart-h, .blk-h") ? "start" : "center" });
  el.focus({ preventScroll: true });
}
