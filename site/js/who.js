// Path Guide: WHO groups viewer (browse only). Systems (sidebar; swipe strip on phones) ->
// sections of the selected system (windows, closed until opened; a system with one section opens
// it at once) -> collapsible tree: headings toggle, entities show code + name, subtypes nested.
// Text, codes and italic parts of names exactly as in site/data/who.json. URL: #who/<system>.
"use strict";

(() => {
  let data = null;
  let loading = null;
  const openSections = new Set(); // "system/section index", kept while the page is open
  const closedNodes = new Set(); // heading keys "system/section/path" collapsed by the user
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
      })
      .catch((err) => {
        loading = null;
        throw err;
      });
    return loading;
  }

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

  function nodeHtml(node, key) {
    const kids = node.items || [];
    const sub = kids.length
      ? `<ul class="wkids"${closedNodes.has(key) && node.heading ? " hidden" : ""}>${kids
          .map((k, i) => nodeHtml(k, `${key}.${i}`))
          .join("")}</ul>`
      : "";
    if (node.heading) {
      if (!kids.length) {
        // A heading with nothing of its own, shown as in the source.
        return `<li><div class="wh empty">${CURSOR}<span>${esc(node.text)}</span></div></li>`;
      }
      const open = !closedNodes.has(key);
      return (
        `<li><button class="wh" type="button" data-node="${key}" aria-expanded="${open}">` +
        `${CURSOR}<span>${esc(node.text)}</span></button>${sub}</li>`
      );
    }
    return (
      `<li><div class="ent"><span class="code">${esc(node.code || "")}</span>` +
      `<span class="name">${nameHtml(node)}</span></div>${sub}</li>`
    );
  }

  function sectionHtml(si, sec, s) {
    const key = `${s}/${si}`;
    const open = openSections.has(key);
    return (
      `<section class="pg-window wsec" data-sec="${key}">` +
      `<h2 class="wst"><button class="wsb" type="button" aria-expanded="${open}">` +
      `${CURSOR}<span>${esc(sec.title)}</span></button></h2>` +
      (open
        ? `<div class="acts"><button class="pg-btn pg-btn--sm" type="button" data-all="1">` +
          `EXPAND ALL</button><button class="pg-btn pg-btn--sm" type="button" data-all="0">` +
          `COLLAPSE ALL</button></div>` +
          `<ul class="wtree">${sec.items.map((n, i) => nodeHtml(n, `${key}/${i}`)).join("")}</ul>`
        : "") +
      `</section>`
    );
  }

  function show() {
    const s = currentSystem();
    const system = data.systems[s];
    if (system.sections.length === 1) openSections.add(`${s}/0`);
    els.slots.innerHTML = data.systems
      .map(
        (x, i) =>
          `<a class="slot" href="#who/${slug(x.name)}"${i === s ? ' aria-current="page"' : ""}>` +
          `${CURSOR}<span>${esc(x.name)}</span></a>`,
      )
      .join("");
    els.secs.innerHTML =
      `<h2 class="vh">${esc(system.name)}</h2>` +
      system.sections.map((sec, si) => sectionHtml(si, sec, s)).join("");
    els.slots.querySelector("[aria-current]")?.scrollIntoView({ block: "nearest", inline: "nearest" });
  }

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
    view.innerHTML =
      `<section class="who" aria-labelledby="who-title">` +
      `<h2 class="vh" id="who-title">${esc(ref.title)}</h2>` +
      `<nav class="slots" aria-label="Systems"></nav><div class="wsecs"></div></section>`;
    els = { slots: view.querySelector(".slots"), secs: view.querySelector(".wsecs") };
    els.secs.addEventListener("click", onClick);
    load().then(show, (err) => {
      els.secs.innerHTML =
        `<div class="pg-window page"><div class="pg-window__body">` +
        `<p>Could not load the data (${esc(err.message)}).</p></div></div>`;
    });
  };
})();
