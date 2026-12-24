// Path Guide: TNM 9 viewer (browse only). Systems (side list; swipe strips on phones) -> sites of
// the selected system -> site page: Anatomical Sites and Subsites, then for each part of the
// site pT, pN, pM with their notes and the lymph node requirement (SPEC "TNM viewer").
// Text exactly as in site/data/tnm.json; only <sup> footnote marks are rendered as markup.
// URL: #tnm/<system>/<site>.
"use strict";

(() => {
  let data = null;
  let loading = null;
  let els = null;
  let openSys = -1; // system whose site list is open in the side list
  let navTop = 0; // scroll position of the side list, kept when another site is picked

  const slug = (name) => name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  // Escaped text; footnote marks stored as <sup>…</sup> become real superscripts.
  const rich = (s) => esc(s).replace(/&lt;sup&gt;(.*?)&lt;\/sup&gt;/g, "<sup>$1</sup>");

  function load() {
    loading ??= fetch("data/tnm.json")
      .then((r) => {
        if (!r.ok) throw new Error(`data/tnm.json: HTTP ${r.status}`);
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

  function current() {
    const [, sys = "", site = ""] = decodeURIComponent(location.hash.slice(1)).split("/");
    const s = Math.max(0, data.systems.findIndex((x) => slug(x.name) === sys));
    const t = Math.max(0, data.systems[s].sites.findIndex((x) => slug(x.name) === site));
    return [s, t];
  }

  const href = (system, site) => `#tnm/${slug(system.name)}/${slug(site.name)}`;

  // A category row: label | definition, or label | extra column | definition when the book
  // prints one (FIGO stage, Modified Chang stage); anatomical sites keep their second column
  // (Larynx) after the text. Levels are indented; labels may carry a footnote mark.
  function catHtml(it, cols) {
    const lvl = it.l ? ` l1" style="--lvl:${it.l}` : "";
    const lab = `<span class="lab">${rich(it.c)}</span>`;
    const def = `<span class="def">${rich(it.d)}</span>`;
    if (cols) {
      const x = `<span class="xcol" data-h="${esc(cols[1])}">${rich(it.x || "")}</span>`;
      return `<div class="cat x3${lvl}">${lab}${x}${def}</div>`;
    }
    const x = "x" in it ? `<span class="xcol">${rich(it.x)}</span>` : "";
    return `<div class="cat${"x" in it ? " x" : ""}${lvl}">${lab}${def}${x}</div>`;
  }

  function itemsHtml(items, cols) {
    return items
      .map((it) => {
        if ("c" in it) return catHtml(it, cols);
        if ("notes" in it) {
          return (
            `<div class="notes"><p class="notes-h">${it.notes.length > 1 ? "Notes" : "Note"}</p>` +
            it.notes.map((n) => `<p>${rich(n)}</p>`).join("") +
            `</div>`
          );
        }
        if ("table" in it) {
          const t = it.table;
          return (
            `<div class="ttab-wrap"><table class="ttab"><thead><tr>` +
            t.cols.map((c) => `<th>${rich(c)}</th>`).join("") +
            `</tr></thead><tbody>` +
            t.rows.map((r) => `<tr>${r.map((c) => `<td>${rich(c)}</td>`).join("")}</tr>`).join("") +
            `</tbody></table></div>`
          );
        }
        if ("sub" in it) return `<p class="tsub">${rich(it.sub)}</p>`;
        return `<p class="intro">${rich(it.p)}</p>`;
      })
      .join("");
  }

  // "pT – Primary Tumour": the category letters large, the name below (the dash stays in the text).
  const HEAD = /^(p?[TNMS]) – (.+)$/;
  function headHtml(h) {
    const m = HEAD.exec(h);
    if (!m) return `<span class="bn">${rich(h)}</span>`;
    return `<span class="bl">${m[1]}</span><span class="vh"> – </span><span class="bd">${rich(m[2])}</span>`;
  }

  // Buttons in the page title: to pT, pN, pM; on a site with parts, to its parts.
  function jumpHtml(site) {
    const named = site.parts.filter((p) => p.name);
    const labels = named.length
      ? named.map((p) => p.name)
      : site.parts.flatMap((p) => p.blocks.map((b) => HEAD.exec(b.h)?.[1] ?? b.h));
    return labels
      .map((x, i) => `<button type="button" class="${named.length ? "part" : "cat-j"}" data-jump="${i}">${esc(x)}</button>`)
      .join("");
  }

  function onJump(e) {
    const b = e.target.closest("[data-jump]");
    if (!b) return;
    const parts = els.site.querySelectorAll(".tpart");
    const target = (parts.length ? parts : els.site.querySelectorAll(".blk:not(.ss)"))[Number(b.dataset.jump)];
    target.scrollIntoView({ block: "start" });
    target.querySelector("h2, h3").focus({ preventScroll: true });
  }

  function blockHtml(b, tag, anat) {
    // label column as wide as the longest label ("pTis (Paget)"), in characters of the
    // monospaced font (in tables with an extra column the level indent is inside the label
    // column: 2 characters a level)
    const rows = b.items.filter((it) => "c" in it);
    const width = (it) => it.c.replace(/<\/?sup>/g, "").length + (b.cols ? 2 * it.l : 0);
    const lab = Math.max(0, ...rows.map(width));
    const head = b.cols
      ? `<div class="cat x3 hd">${b.cols.map((c) => `<span>${rich(c)}</span>`).join("")}</div>`
      : "";
    return (
      `<section class="blk${anat ? " ss" : ""}" style="--lab:${lab}">` +
      `<${tag} class="blk-h" tabindex="-1">${headHtml(b.h)}</${tag}>` +
      `<div class="blk-b">${head}${itemsHtml(b.items, b.cols)}</div></section>`
    );
  }

  function siteHtml(site) {
    const parts = site.parts
      .map((p) => {
        const inner =
          (p.intro || []).map((t) => `<p class="intro">${rich(t)}</p>`).join("") +
          p.blocks.map((b) => blockHtml(b, p.name ? "h3" : "h2", false)).join("");
        return p.name
          ? `<section class="tpart"><h2 class="tpart-h" tabindex="-1">${esc(p.name)}</h2>${inner}</section>`
          : inner;
      })
      .join("");
    return site.blocks.map((b) => blockHtml(b, "h2", true)).join("") + parts;
  }

  function sitesHtml(system, t) {
    return (
      `<ul class="tsites">` +
      system.sites
        .map(
          (x, j) =>
            `<li><a class="tsite" href="${href(system, x)}"${j === t ? ' aria-current="page"' : ""}>` +
            `${esc(x.name)}</a></li>`,
        )
        .join("") +
      `</ul>`
    );
  }

  // Systems are an accordion: a click opens a system's site list and closes the one open
  // before; a second click closes it. The page shown does not change until a site is picked.
  function navHtml(s, t) {
    return data.systems
      .map(
        (x, i) =>
          `<button class="slot" type="button" data-sys="${i}" aria-expanded="${i === openSys}"` +
          `${i === s ? ' aria-current="true"' : ""}><span>${esc(x.name)}</span>${CHEVRON}</button>` +
          (i === openSys ? `<div class="side-sites">${sitesHtml(x, i === s ? t : -1)}</div>` : ""),
      )
      .join("");
  }

  function showNav() {
    const [s, t] = current();
    els.slots.innerHTML = navHtml(s, t);
    els.phoneSites.innerHTML =
      openSys >= 0 ? sitesHtml(data.systems[openSys], openSys === s ? t : -1) : "";
  }

  function show() {
    const [s, t] = current();
    openSys = s;
    showNav();
    const site = data.systems[s].sites[t];
    els.title.textContent = site.name;
    els.jump.innerHTML = jumpHtml(site);
    els.site.innerHTML = siteHtml(site);
    fitSide();
    els.slots.scrollTop = navTop;
    keepVisible(els.slots, els.slots.querySelector(".slot[aria-current]"));
    keepVisible(els.slots, els.slots.querySelector(".tsite[aria-current]"));
    keepVisible(els.phoneSites, els.phoneSites.querySelector("[aria-current]"));
  }

  function onNavClick(e) {
    const b = e.target.closest("button.slot");
    if (!b) return;
    const i = Number(b.dataset.sys);
    openSys = openSys === i ? -1 : i;
    // the clicked system stays where it was on screen (a list closing above it would move it)
    const before = b.getBoundingClientRect().top;
    showNav();
    const btn = els.slots.querySelector(`[data-sys="${i}"]`);
    els.slots.scrollTop += btn.getBoundingClientRect().top - before;
    btn.focus({ preventScroll: true });
  }

  VIEWS.tnm = (view) => {
    navTop = els?.slots.isConnected ? els.slots.scrollTop : 0;
    view.innerHTML =
      `<section class="tnm" aria-labelledby="tnm-title">` +
      `<div class="hero plain"><div class="in"><h1 id="tnm-title">&nbsp;</h1>` +
      `<nav class="jump" aria-label="On this page"></nav></div></div>` +
      `<div class="in cols"><nav class="side slots" aria-label="Systems and sites"></nav>` +
      `<div class="col"><nav class="phone-sites" aria-label="Sites"></nav>` +
      `<article class="tnm-site"></article></div></div></section>`;
    els = {
      title: view.querySelector("h1"),
      jump: view.querySelector(".jump"),
      slots: view.querySelector(".slots"),
      phoneSites: view.querySelector(".phone-sites"),
      site: view.querySelector(".tnm-site"),
    };
    els.slots.addEventListener("click", onNavClick);
    els.jump.addEventListener("click", onJump);
    load().then(show, (err) => {
      els.title.textContent = "TNM 9";
      els.site.innerHTML = errorHtml(err);
    });
  };
})();
