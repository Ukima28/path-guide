// Path Guide: WHO groups viewer. Systems (list at the left edge; swipe strip on phones) ->
// sections of the selected system (closed until opened; a system with one section opens it at
// once) -> collapsible tree: headings toggle, entities show code + name, subtypes nested.
// Search over all systems: viewer.js. Text, codes and italic parts of names exactly as in site/data/who.json. URL: #who/<system>.
"use strict";

(() => {
  let data = null;
  let loading = null;
  const openSections = new Set(); // "system/section index", kept while the page is open
  const closedNodes = new Set(); // heading keys "system/section/path" collapsed by the user
  const entries = []; // every section and line, for the search
  let jumpTo = null; // found entry to show next
  let hit = null; // line marked on the page (its node)
  let els = null;

  const slug = (name) => name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");

  function load() {
    loading ??= fetch("data/who.json")
      .then((r) => {
        if (!r.ok) throw new Error(`data/who.json: HTTP ${r.status}`);
        return r.json();
      })
      .then((json) => {
        data = json;
        data.systems.forEach((x, s) => x.sections.forEach((sec, si) => indexSection(x, s, sec, si)));
      })
      .catch((err) => {
        loading = null;
        throw err;
      });
    return loading;
  }

  const href = (system) => `#who/${slug(system.name)}`;

  function indexSection(system, s, sec, si) {
    const under = norm(`${system.name} ${sec.title}`);
    const unit = { system: system.name, name: sec.title, href: href(system), key: `${s}/${si}`, under };
    entries.push({ unit, name: true, own: norm(sec.title), ctx: norm(system.name) });
    const walk = (nodes, ctx, keys) =>
      nodes.forEach((node, i) => {
        const key = keys.length ? `${keys.at(-1)}.${i}` : `${unit.key}/${i}`;
        const code = (node.code || "").toLowerCase();
        const own = norm(`${code} ${node.text}`);
        entries.push({ unit, node, keys, own, ctx, forms: code ? [code, code.replace("/", "")] : [] });
        walk(node.items || [], `${ctx} ${norm(node.text)}`, [...keys, key]);
      });
    walk(sec.items, under, []);
  }

  const finder = createFinder({
    entries: () => entries,
    isCode: CLASSIFIERS.morphology.isCode,
    rowsHtml: (rows, link) =>
      rows
        .map((e) => link(e, e.node.heading ? `<span class="wh">${esc(e.node.text)}</span>` : entHtml(e.node)))
        .join(""),
    open(entry) {
      jumpTo = entry;
      openSections.add(entry.unit.key);
      for (const k of entry.keys || []) closedNodes.delete(k);
      goTo(entry.unit.href, show);
    },
    show: () => show(),
  });

  function currentSystem() {
    const part = decodeURIComponent(location.hash.slice(1)).split("/")[1] || "";
    return Math.max(0, data.systems.findIndex((s) => slug(s.name) === part));
  }

  // Name with its italic ranges (gene symbols) as <i>; everything escaped.
  function nameHtml(node) {
    const t = node.text;
    let out = "";
    let pos = 0;
    for (const [a, b] of node.italic || []) {
      out += esc(t.slice(pos, a)) + `<i>${esc(t.slice(a, b))}</i>`;
      pos = b;
    }
    return out + esc(t.slice(pos));
  }

  const entHtml = (node, mark = "") =>
    `<div class="ent${mark}"><span class="code">${esc(node.code || "")}</span>` +
    `<span class="name">${nameHtml(node)}</span></div>`;

  function nodeHtml(node, key) {
    const mark = node === hit ? " hit" : "";
    const kids = node.items || [];
    const sub = kids.length
      ? `<ul class="wkids"${closedNodes.has(key) && node.heading ? " hidden" : ""}>${kids
          .map((k, i) => nodeHtml(k, `${key}.${i}`))
          .join("")}</ul>`
      : "";
    if (node.heading) {
      if (!kids.length) {
        // A heading with nothing of its own, shown as in the source.
        return `<li><div class="wh empty${mark}"><span>${esc(node.text)}</span></div></li>`;
      }
      const open = !closedNodes.has(key);
      return (
        `<li><button class="wh${mark}" type="button" data-node="${key}" aria-expanded="${open}">` +
        `<span>${esc(node.text)}</span>${CHEVRON}</button>${sub}</li>`
      );
    }
    return `<li>${entHtml(node, mark)}${sub}</li>`;
  }

  function sectionHtml(si, sec, s) {
    const key = `${s}/${si}`;
    const open = openSections.has(key);
    return (
      `<section class="wsec" data-sec="${key}">` +
      `<h3 class="wst"><button class="wsb" type="button" aria-expanded="${open}">` +
      `<span>${esc(sec.title)}</span>${CHEVRON}</button></h3>` +
      (open
        ? `<div class="acts"><button type="button" data-all="1">Expand all</button>` +
          `<button type="button" data-all="0">Collapse all</button></div>` +
          `<ul class="wtree">${sec.items.map((n, i) => nodeHtml(n, `${key}/${i}`)).join("")}</ul>`
        : "") +
      `</section>`
    );
  }

  function show() {
    const s = currentSystem();
    const system = data.systems[s];
    const to = jumpTo;
    jumpTo = null;
    hit = to?.node ?? null;
    if (system.sections.length === 1) openSections.add(`${s}/0`);
    els.slots.innerHTML = data.systems
      .map(
        (x, i) =>
          `<a class="slot" href="${href(x)}"${i === s ? ' aria-current="page"' : ""}>` +
          `${esc(x.name)}</a>`,
      )
      .join("");
    els.title.textContent = system.name;
    els.secs.innerHTML = system.sections.map((sec, si) => sectionHtml(si, sec, s)).join("");
    fitSide();
    finder.ready();
    showCurrent();
    if (to) {
      window.scrollTo(0, 0);
      showHit(
        hit ? els.secs.querySelector(".hit") : els.secs.querySelector(`[data-sec="${to.unit.key}"] .wsb`),
      );
    }
  }

  const showCurrent = () => keepVisible(els.slots, els.slots.querySelector("[aria-current]"));

  // Keys of every heading with children in a section (as used in nodeHtml).
  function headingKeys(items, secKey) {
    const out = [];
    const walk = (list, key) =>
      list.forEach((n, i) => {
        const k = key === null ? `${secKey}/${i}` : `${key}.${i}`;
        if (n.heading && n.items) out.push(k);
        if (n.items) walk(n.items, k);
      });
    walk(items, null);
    return out;
  }

  function onClick(e) {
    const secEl = e.target.closest("[data-sec]");
    if (!secEl) return;
    const key = secEl.dataset.sec;
    const [s, si] = key.split("/").map(Number);
    const sec = data.systems[s].sections[si];
    if (e.target.closest(".wsb")) {
      if (openSections.has(key)) {
        openSections.delete(key);
      } else {
        openSections.add(key);
        for (const k of headingKeys(sec.items, key)) closedNodes.delete(k); // opens expanded
      }
      secEl.outerHTML = sectionHtml(si, sec, s);
      return;
    }
    const all = e.target.closest("[data-all]");
    if (all) {
      for (const k of headingKeys(sec.items, key)) {
        if (all.dataset.all === "1") closedNodes.delete(k);
        else closedNodes.add(k);
      }
      secEl.querySelectorAll("button.wh").forEach((b) => {
        b.setAttribute("aria-expanded", all.dataset.all === "1" ? "true" : "false");
        b.nextElementSibling.hidden = all.dataset.all !== "1";
      });
      return;
    }
    const btn = e.target.closest("button.wh");
    if (btn) {
      const open = btn.getAttribute("aria-expanded") !== "true";
      if (open) closedNodes.delete(btn.dataset.node);
      else closedNodes.add(btn.dataset.node);
      btn.setAttribute("aria-expanded", String(open));
      btn.nextElementSibling.hidden = !open;
    }
  }

  VIEWS.who = (view, ref) => {
    view.innerHTML = viewerHtml(
      ref, "who", "Search WHO groups by code or name", "8140/3 or adenocarcinoma", "Systems",
      `<h2 class="ptitle"></h2><div class="wsecs"></div>`,
    );
    els = {
      title: view.querySelector(".ptitle"),
      slots: view.querySelector(".slots"),
      secs: view.querySelector(".wsecs"),
    };
    els.secs.addEventListener("click", onClick);
    finder.wire(view);
    wirePanel(view, showCurrent);
    load().then(show, (err) => {
      els.secs.innerHTML = errorHtml(err);
    });
  };
})();
