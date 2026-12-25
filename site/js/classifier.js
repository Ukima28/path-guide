// Path Guide: classifier page shared by ICD-O-4 Morphology and Topography, and its search engine.
// Browse: headings in a side list, folded to a narrow button at the left edge until it is opened
// (a swipe strip on phones); a click on a heading shows the codes of that
// group, a second click shows all groups again. Lower headings (level 3) stand above their codes.
// A card shows the code and its first term (the Preferred one; 85032/0 has none, so its first
// term); the other terms open in an accordion, in file order. Text exactly as in site/data/*.json.
// Search: one box, results while typing; by code (format-tolerant prefix) or by words.
"use strict";

const PAGE_SIZE = 30;

const CLASSIFIERS = {
  morphology: {
    data: "data/morphology.json",
    placeholder: "8140, 81403, 8140/3 or mucinous",
    // Looks like a code (spaces removed): 8140, 81403, 8140/3, 8140a, 8140a/3, 81400/3.
    // A digit-led word such as "5q", "11q23" or "1p/19q" falls back to the word search.
    isCode: (q) => /^\d{1,5}[a-z]?\d?(\/\d?)?$/.test(q),
    // 81400/3 -> "81400/3", "814003", "8140/3", "81403"; 8140A/3 -> "8140a/3", "8140a3", ...
    codeForms(code) {
      const c = code.toLowerCase();
      const [main, beh = ""] = c.split("/");
      const four = main.slice(0, 4);
      return [c, main + beh, `${four}/${beh}`, four + beh];
    },
  },
  topography: {
    data: "data/topography.json",
    placeholder: "C18, C18.0, C180 or caecum",
    // Looks like a code (spaces removed): c18, c18., c18.0, c180.
    isCode: (q) => /^c\d{1,2}(\.?\d?)?$/.test(q),
    // C18.0 -> "c18.0", "c180".
    codeForms(code) {
      const c = code.toLowerCase();
      return [c, c.replace(".", "")];
    },
  },
};

// Search text normalisation (query and terms alike): lower case; letters with accents as plain
// letters (Sézary = sezary, Waldenström = waldenstrom; user decision); typographic apostrophes
// and dashes as plain; no-break spaces as spaces. Only used for matching: terms are shown as is.
const APOSTROPHES = /[\u2018\u2019\u201A\u201B\u02BC\u0060\u00B4\u2032]/g;
const DASHES = /[\u2010-\u2015\u2212]/g;
function norm(s) {
  return s
    .normalize("NFD")
    .replace(/\p{M}/gu, "")
    .toLowerCase()
    .replace(APOSTROPHES, "'")
    .replace(DASHES, "-")
    .replace(/\u00A0/g, " ");
}

// ---- shared by the pages with a search box ----

const CHEVRON =
  '<svg class="chev" width="20" height="20" viewBox="0 0 20 20" aria-hidden="true">' +
  '<path d="M5 7.5 L10 12.5 L15 7.5" fill="none" stroke="currentColor" stroke-width="2.2" ' +
  'stroke-linecap="round" stroke-linejoin="round"/></svg>';
const MORE_HTML = `<button class="moreb" type="button">Show more</button>`;
const nothingHtml = (q) => `<p class="none">Nothing found for “${esc(q.trim())}”.</p>`;
const errorHtml = (err) => `<p class="none">Could not load the data (${esc(err.message)}).</p>`;

// Page title and search box: one coloured row that stays visible while scrolling.
function heroHtml(title, id, label, placeholder, clear = "Clear") {
  return (
    `<div class="hero"><div class="in"><h1>${esc(title)}</h1><div class="search">` +
    `<label for="${id}"><svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true">` +
    `<circle cx="10.5" cy="10.5" r="6.8" fill="none" stroke="currentColor" stroke-width="2.4"/>` +
    `<path d="M15.8 15.8 L21 21" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>` +
    `<span class="vh">${esc(label)}</span></label>` +
    `<input id="${id}" type="search" autocomplete="off" autocapitalize="off" spellcheck="false" ` +
    `enterkeyhint="search" placeholder="${esc(placeholder)}">` +
    `<button class="clr" type="button" aria-label="${esc(clear)}" hidden><svg width="20" height="20" ` +
    `viewBox="0 0 20 20" aria-hidden="true"><path d="M5 5 L15 15 M15 5 L5 15" stroke="currentColor" ` +
    `stroke-width="2.2" stroke-linecap="round"/></svg></button></div></div></div>`
  );
}

// Search box behaviour: results while typing, Esc and the cross clear.
function wireSearch(view, onQuery) {
  const input = view.querySelector(".search input");
  const clear = view.querySelector(".search .clr");
  let timer;
  const set = (q) => {
    clearTimeout(timer);
    if (input.value !== q) input.value = q;
    clear.hidden = !q;
    onQuery(q);
  };
  input.addEventListener("input", () => {
    clear.hidden = !input.value;
    clearTimeout(timer);
    timer = setTimeout(() => set(input.value), 80);
  });
  input.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      e.preventDefault();
      set("");
    }
  });
  clear.addEventListener("click", () => {
    set("");
    input.focus();
  });
  return { input, set };
}

// List of groups or systems at the left edge: a narrow button until it is opened (CSS shows the
// list by the button's state; on phones there is no button).
let groupsOpen = false; // on every page alike: folded at first, then as the user left it
function panelHtml(button, label, cls = "") {
  return (
    `<div class="gpanel"><button class="gtoggle" type="button" aria-controls="groups">` +
    `<span>${button}</span>${CHEVRON}</button>` +
    `<nav class="side ${cls}" id="groups" aria-label="${label}"></nav></div>`
  );
}
function wirePanel(view, onOpen = () => {}) {
  const toggle = view.querySelector(".gtoggle");
  toggle.setAttribute("aria-expanded", String(groupsOpen));
  toggle.addEventListener("click", () => {
    groupsOpen = !groupsOpen;
    toggle.setAttribute("aria-expanded", String(groupsOpen));
    fitSide();
    if (groupsOpen) onOpen();
  });
}

// A new list starts at its top, under the search box.
function scrollUp(section) {
  const top = section.getBoundingClientRect().top + window.scrollY;
  if (window.scrollY > top) window.scrollTo(0, top);
}

// Data, search and cards of one classifier.
function createEngine(config) {
  const codes = []; // every code entry in file order, with search keys
  const openCodes = new Set(); // cards opened by the user, kept while the page is open
  const engine = { groups: [], load, search, cardHtml, resultHtml, onCardClick };
  let loading = null; // pending fetch

  function load() {
    loading ??= fetch(config.data)
      .then((r) => {
        if (!r.ok) throw new Error(`${config.data}: HTTP ${r.status}`);
        return r.json();
      })
      .then((json) => {
        engine.groups = json.groups;
        json.groups.forEach((g, i) => indexCodes(g.items, i));
      })
      .catch((err) => {
        loading = null; // allow a retry on the next visit
        throw err;
      });
    return loading;
  }

  // Walks headings and codes in file order; top = index of the level 2 heading.
  function indexCodes(items, top) {
    for (const it of items) {
      if (!("code" in it)) {
        indexCodes(it.items, top);
        continue;
      }
      it.top = top;
      it.forms = config.codeForms(it.code);
      // A topography bullet is matched together with its list heading ("Skin of:" + "cheek"),
      // so "skin cheek" finds it. Matching only: the bullet is shown as in the file.
      it.norms = it.terms.map((t) =>
        norm(t.parent === undefined ? t.text : `${it.terms[t.parent].text} ${t.text}`),
      );
      codes.push(it);
    }
  }

  // Returns [{entry, hit, words}]: hit = index of the matched term (-1 for a code match).
  // A code-like query searches codes; if no code matches, its text is searched as words.
  function search(q) {
    const nq = norm(q).trim();
    if (!nq) return [];
    const key = nq.replace(/\s+/g, "");
    if (config.isCode(key)) {
      const found = codes
        .filter((c) => c.forms.some((f) => f.startsWith(key)))
        .map((entry) => ({ entry, hit: -1, words: [] }));
      if (found.length) return found;
    }
    const words = nq.split(/\s+/);
    const out = [];
    for (const entry of codes) {
      const hit = entry.norms.findIndex((t) => words.every((w) => t.includes(w)));
      if (hit >= 0) out.push({ entry, hit, words });
    }
    return out;
  }

  // Card of a code (all text escaped).
  function cardHtml(entry, hit = -1, words = []) {
    const [first, ...others] = entry.terms;
    const open = hit > 0 || openCodes.has(entry.code);
    const head =
      `<span class="ct"><span class="code">${esc(entry.code)}</span>` +
      `<span class="term">${esc(first.text)}</span></span>`;
    if (!others.length) {
      return `<div class="card"><div class="row">${head}</div></div>`;
    }
    // Every other term that holds all the words gets a light background (words not coloured).
    const matches = (i) => words.length > 0 && words.every((w) => entry.norms[i].includes(w));
    // A topography "Related list" row (e.g. "Skin of:") holds its bullet items in a nested list.
    const li = (i) => {
      const subs = entry.terms
        .map((t, j) => (t.parent === i ? li(j) : ""))
        .join("");
      return (
        `<li${matches(i) ? ' class="hit"' : ""}><span class="t">${esc(entry.terms[i].text)}</span>` +
        (subs ? `<ul class="bullets">${subs}</ul>` : "") +
        `</li>`
      );
    };
    const terms = others
      .map((t, i) => (t.parent === undefined ? li(i + 1) : ""))
      .join("");
    return (
      `<div class="card"><button class="row" type="button" data-code="${esc(entry.code)}" ` +
      `aria-expanded="${open}">${head}${CHEVRON}</button>` +
      `<ul class="terms"${open ? "" : " hidden"}>${terms}</ul></div>`
    );
  }

  function resultHtml(r) {
    return cardHtml(r.entry, r.hit, r.words);
  }

  // Opens or closes the clicked card; false if the click was not on a card.
  function onCardClick(e) {
    const btn = e.target.closest("button[data-code]");
    if (!btn) return false;
    const open = btn.getAttribute("aria-expanded") !== "true";
    if (open) openCodes.add(btn.dataset.code);
    else openCodes.delete(btn.dataset.code);
    btn.setAttribute("aria-expanded", String(open));
    btn.nextElementSibling.hidden = !open;
    return true;
  }

  return engine;
}

// ---- classifier page ----

function createClassifier(config, engine) {
  let query = ""; // query and picked group are kept while switching tabs
  let picked = -1; // index of the picked level 2 group; -1 = all groups
  let limit = PAGE_SIZE;
  let els = null; // elements of the rendered page

  const labelHtml = (g) =>
    (g.range ? `<span class="rng">${esc(g.range)}</span>` : "") +
    `<span class="gname">${esc(g.name)}</span>`;
  // A space between range and name, so that they are read and copied as two words.
  const headingHtml = (g) =>
    `<h${g.level} class="gh">${labelHtml(g).replace("</span><span", "</span> <span")}</h${g.level}>`;

  // Headings and codes of the given groups in file order, up to max codes.
  function listHtml(groups, max) {
    let left = max;
    const walk = (g) => {
      if (left <= 0) return "";
      let out = headingHtml(g);
      for (const it of g.items) {
        if (left <= 0) break;
        if ("code" in it) {
          out += engine.cardHtml(it);
          left -= 1;
        } else {
          out += walk(it);
        }
      }
      return out;
    };
    const html = groups.map(walk).join("");
    return html + (left <= 0 ? MORE_HTML : "");
  }

  // Search results under their level 2 headings.
  function resultsHtml(results) {
    let top = -1;
    return results
      .slice(0, limit)
      .map((r) => {
        const head = r.entry.top === top ? "" : headingHtml(engine.groups[r.entry.top]);
        top = r.entry.top;
        return head + engine.resultHtml(r);
      })
      .join("");
  }

  // Side list and phone strip: tinted = the picked group, or the groups with results.
  function showGroups(on) {
    els.side.querySelectorAll("button").forEach((b, i) => b.setAttribute("aria-pressed", String(on.has(i))));
    const first = els.side.querySelector('[aria-pressed="true"]');
    if (first) {
      const top = first.offsetTop - els.side.offsetTop;
      const { scrollTop, clientHeight } = els.side;
      if (top < scrollTop || top + first.offsetHeight > scrollTop + clientHeight) els.side.scrollTop = top;
    }
    const order = engine.groups.map((_, i) => i).sort((a, b) => on.has(b) - on.has(a) || a - b);
    els.chips.innerHTML = order
      .map((i) => `<button type="button" data-group="${i}" aria-pressed="${on.has(i)}">${esc(engine.groups[i].name)}</button>`)
      .join("");
    els.chips.scrollLeft = 0;
  }

  function show() {
    // Only the short status line is announced by screen readers, not the whole list.
    els.browse.classList.toggle("results", Boolean(query.trim()));
    if (!query.trim()) {
      els.status.textContent = "";
      // A picked group is shown whole, the list of all groups in portions.
      els.browse.innerHTML =
        picked >= 0 ? listHtml([engine.groups[picked]], Infinity) : listHtml(engine.groups, limit);
      showGroups(new Set(picked >= 0 ? [picked] : []));
      return;
    }
    const results = engine.search(query);
    els.status.textContent = `${results.length} found`;
    els.browse.innerHTML = results.length
      ? resultsHtml(results) + (results.length > limit ? MORE_HTML : "")
      : nothingHtml(query);
    showGroups(new Set(results.map((r) => r.entry.top)));
  }

  function onGroupClick(e) {
    const btn = e.target.closest("button[data-group]");
    if (!btn) return;
    const i = Number(btn.dataset.group);
    const chip = Boolean(btn.closest(".chips"));
    picked = !query.trim() && picked === i ? -1 : i;
    els.search.set(""); // redraws the list
    if (chip) els.chips.querySelector(`[data-group="${i}"]`).focus({ preventScroll: true });
  }

  return (view, ref) => {
    view.innerHTML =
      `<section class="classifier">` +
      heroHtml(ref.tab, `q-${ref.id}`, `Search ${ref.tab} by code or term`, config.placeholder) +
      `<div class="in cols">${panelHtml("Groups", "Groups")}` +
      `<div class="col"><div class="chips" role="group" aria-label="Groups"></div>` +
      `<p class="meta vh" role="status">Loading…</p><div class="browse"></div></div></div></section>`;
    const section = view.firstElementChild;
    let ready = false;
    els = {
      side: view.querySelector(".side"),
      chips: view.querySelector(".chips"),
      browse: view.querySelector(".browse"),
      status: view.querySelector(".meta"),
    };
    els.search = wireSearch(view, (q) => {
      query = q;
      limit = PAGE_SIZE;
      if (!ready) return;
      scrollUp(section);
      show();
    });
    els.search.input.value = query;
    view.querySelector(".clr").hidden = !query;
    engine.load().then(
      () => {
        ready = true;
        els.side.innerHTML = engine.groups
          .map((g, i) => `<button type="button" data-group="${i}" aria-pressed="false">${labelHtml(g)}</button>`)
          .join("");
        show();
        fitSide();
      },
      (err) => {
        els.status.textContent = "";
        els.browse.innerHTML = errorHtml(err);
      },
    );
    wirePanel(view);
    els.side.addEventListener("click", onGroupClick);
    els.chips.addEventListener("click", onGroupClick);
    els.browse.addEventListener("click", (e) => {
      if (engine.onCardClick(e) || !e.target.closest(".moreb")) return;
      limit += PAGE_SIZE;
      show();
      els.browse.querySelector(".moreb")?.focus({ preventScroll: true });
    });
  };
}

for (const [id, config] of Object.entries(CLASSIFIERS)) {
  VIEWS[id] = createClassifier(config, createEngine(config));
}

// Ctrl+K (Cmd+K on Mac) focuses the search box of the open page.
document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
    const input = document.querySelector(".hero input[type=search]");
    if (input) {
      e.preventDefault();
      input.focus();
      input.select();
    }
  }
});
