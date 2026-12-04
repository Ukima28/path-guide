// Path Guide: classifier page shared by ICD-O-4 Morphology and Topography.
// Browse: group headings (level 2, level 3 inside) -> code cards. A card shows the code and its
// first term (the Preferred one; 85032/0 has none, so its first term); the other terms open in
// an accordion, in file order. Text is shown exactly as in site/data/*.json.
// Search: one box, results while typing; by code (format-tolerant prefix) or by words.
"use strict";

const PAGE_SIZE = 30;

const CLASSIFIERS = {
  morphology: {
    data: "data/morphology.json",
    label: "SEARCH MORPHOLOGY",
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
    label: "SEARCH TOPOGRAPHY",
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

function createClassifier(config) {
  let data = null; // loaded JSON
  let codes = []; // every code entry in file order, with search keys
  let loading = null; // pending fetch
  let query = ""; // kept while switching tabs
  let limit = PAGE_SIZE;
  const openGroups = new Set(); // group keys, kept while the page is open
  const openCodes = new Set();
  const groupsByKey = new Map();
  let els = null; // elements of the rendered page

  function load() {
    loading ??= fetch(config.data)
      .then((r) => {
        if (!r.ok) throw new Error(`${config.data}: HTTP ${r.status}`);
        return r.json();
      })
      .then((json) => {
        data = json;
        indexGroups(data.groups, "g");
      })
      .catch((err) => {
        loading = null; // allow a retry on the next visit
        throw err;
      });
    return loading;
  }

  // Walks headings and codes in file order: keys for groups, search keys for codes.
  function indexGroups(groups, prefix) {
    groups.forEach((g, i) => {
      g.key = `${prefix}${i}`;
      groupsByKey.set(g.key, g);
      let sub = 0;
      for (const it of g.items) {
        if ("code" in it) {
          it.forms = config.codeForms(it.code);
          // A topography bullet is matched together with its list heading ("Skin of:" + "cheek"),
          // so "skin cheek" finds it. Matching only: the bullet is shown as in the file.
          it.norms = it.terms.map((t) =>
            norm(t.parent === undefined ? t.text : `${it.terms[t.parent].text} ${t.text}`),
          );
          codes.push(it);
        } else {
          indexGroups([it], `${g.key}.${sub++}`);
        }
      }
      g.count = countCodes(g.items);
    });
  }

  function countCodes(items) {
    return items.reduce((n, it) => n + ("code" in it ? 1 : countCodes(it.items)), 0);
  }

  // ---- search ----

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

  // ---- HTML builders (all text escaped) ----

  function cardHtml(entry, hit = -1, words = []) {
    const [first, ...others] = entry.terms;
    const open = hit > 0 || openCodes.has(entry.code);
    const head =
      `${CURSOR}<span class="code">${esc(entry.code)}</span>` +
      `<span class="term">${esc(first.text)}</span>`;
    if (!others.length) {
      return `<div class="card"><div class="row">${head}</div></div>`;
    }
    const more = `<span class="more">+${others.length}</span>`;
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
      `aria-expanded="${open}">${head}${more}</button>` +
      `<ul class="terms"${open ? "" : " hidden"}>${terms}</ul></div>`
    );
  }

  function groupHtml(g) {
    const label =
      (g.range ? `<span class="rng">${esc(g.range)}</span>` : "") +
      `<span class="gname">${esc(g.name)}</span>`;
    const cls = `gh l${g.level}`;
    if (!g.count) {
      // A heading without codes of its own (as in the file): shown, nothing to open.
      return `<section class="group"><div class="${cls} empty">${CURSOR}${label}</div></section>`;
    }
    const open = openGroups.has(g.key);
    return (
      `<section class="group"><button class="${cls}" type="button" data-group="${g.key}" ` +
      `aria-expanded="${open}">${CURSOR}${label}<span class="count">${g.count}</span></button>` +
      `<div class="list"${open ? "" : " hidden"}>${open ? itemsHtml(g.items) : ""}</div></section>`
    );
  }

  function itemsHtml(items) {
    return items.map((it) => ("code" in it ? cardHtml(it) : groupHtml(it))).join("");
  }

  // ---- view ----

  function render(view, ref) {
    const id = `q-${ref.id}`;
    view.innerHTML =
      `<section class="classifier" aria-labelledby="cl-title">` +
      `<h2 class="vh" id="cl-title">${esc(ref.title)}</h2>` +
      `<div class="bar"><div class="pg-field field">` +
      `<label class="pg-field__label" for="${id}">${esc(config.label)}</label>` +
      `<input class="pg-field__input" id="${id}" type="search" autocomplete="off" ` +
      `autocapitalize="off" spellcheck="false" enterkeyhint="search" ` +
      `placeholder="${esc(config.placeholder)}"></div>` +
      `<button class="pg-btn clr" type="button">CLEAR</button></div>` +
      `<p class="meta" role="status">Loading…</p><div class="browse"></div></section>`;
    els = {
      input: view.querySelector("input"),
      clear: view.querySelector(".clr"),
      browse: view.querySelector(".browse"),
      status: view.querySelector(".meta"),
    };
    els.input.value = query;
    load().then(
      () => show(),
      (err) => {
        els.status.textContent = "";
        els.browse.innerHTML =
          `<div class="pg-window page"><div class="pg-window__body">` +
          `<p>Could not load the data (${esc(err.message)}).</p></div></div>`;
      },
    );
    els.browse.addEventListener("click", onClick);
    let timer;
    els.input.addEventListener("input", () => {
      clearTimeout(timer);
      timer = setTimeout(() => setQuery(els.input.value), 80);
    });
    els.input.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        e.preventDefault();
        setQuery("");
      }
    });
    els.clear.addEventListener("click", () => {
      setQuery("");
      els.input.focus();
    });
  }

  function setQuery(q) {
    query = q;
    limit = PAGE_SIZE;
    if (els.input.value !== q) els.input.value = q;
    if (data) show();
  }

  function show() {
    // Only the short status line is announced by screen readers, not the whole list.
    if (!query.trim()) {
      els.status.textContent = "";
      els.browse.innerHTML = data.groups.map(groupHtml).join("");
      return;
    }
    const results = search(query);
    const shown = results.slice(0, limit);
    els.status.textContent = `${results.length} found`;
    if (!results.length) {
      els.browse.innerHTML =
        `<div class="pg-window page empty-result"><div class="pg-window__body">` +
        `<p>Nothing found for “${esc(query.trim())}”.</p></div></div>`;
      return;
    }
    els.browse.innerHTML =
      `<div class="list results">${shown
        .map((r) => cardHtml(r.entry, r.hit, r.words))
        .join("")}</div>` +
      (results.length > limit
        ? `<button class="pg-btn moreb" type="button">SHOW MORE ` +
          `(${results.length - limit} left)</button>`
        : "");
  }

  function onClick(e) {
    const gBtn = e.target.closest("button[data-group]");
    if (gBtn) {
      const g = groupsByKey.get(gBtn.dataset.group);
      const list = gBtn.nextElementSibling;
      const open = !openGroups.has(g.key);
      if (open) {
        openGroups.add(g.key);
        list.innerHTML = itemsHtml(g.items);
      } else {
        openGroups.delete(g.key);
        list.innerHTML = "";
      }
      list.hidden = !open;
      gBtn.setAttribute("aria-expanded", String(open));
      return;
    }
    const cBtn = e.target.closest("button[data-code]");
    if (cBtn) {
      const code = cBtn.dataset.code;
      const open = cBtn.getAttribute("aria-expanded") !== "true";
      if (open) openCodes.add(code);
      else openCodes.delete(code);
      cBtn.setAttribute("aria-expanded", String(open));
      cBtn.nextElementSibling.hidden = !open;
      return;
    }
    if (e.target.closest(".moreb")) {
      limit += PAGE_SIZE;
      const y = window.scrollY;
      show();
      window.scrollTo(0, y);
    }
  }

  return render;
}

for (const [id, config] of Object.entries(CLASSIFIERS)) {
  VIEWS[id] = createClassifier(config);
}

// Ctrl+K (Cmd+K on Mac) focuses the search box of the open classifier.
document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
    const input = document.querySelector(".classifier input[type=search]");
    if (input) {
      e.preventDefault();
      input.focus();
      input.select();
    }
  }
});
