// Path Guide: TNM 9 viewer. Systems (list at the left edge; swipe strips on phones) -> sites of
// the selected system -> site page: Anatomical Sites and Subsites, then for each part of the
// site pT, pN, pM with their notes and the lymph node requirement (SPEC "TNM viewer").
// Text exactly as in site/data/tnm.json; only <sup> footnote marks are rendered as markup.
// Search over all sites: viewer.js. URL: #tnm/<system>/<site>.
"use strict";

(() => {
  let data = null;
  let loading = null;
  let els = null;
  let openSys = -1; // system whose site list is open in the side list
  const entries = []; // every site, part and line, for the search
  let jumpTo = null; // found entry to show next
  let hit = null; // the found entry marked on the page: {it, n} = data item, number of its note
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
        for (const system of data.systems) system.sites.forEach((site) => indexSite(system, site));
      })
      .catch((err) => {
        loading = null;
        throw err;
      });
    return loading;
  }

  function indexSite(system, site) {
    const plain = (s) => norm(s.replace(/ ?<sup>.*?<\/sup>/g, ""));
    const where = plain(`${system.name} ${site.name}`);
    const unit = { system: system.name, name: site.name, href: href(system, site), under: where };
    entries.push({ unit, name: true, own: plain(site.name), ctx: plain(system.name) });
    const add = (ctx, part, block) => (it, text, more) =>
      entries.push({ unit, part, block, it, text, own: plain(text), ctx, ...more });
    for (const part of [{ name: "", blocks: site.blocks }, ...site.parts]) {
      const ctx = `${where} ${plain(part.name)}`;
      if (part.name) add(where, part)(part, part.name, { whole: true });
      (part.intro || []).forEach((t, n) => add(ctx, part)(part, t, { n }));
      for (const block of part.blocks) {
        const head = `${ctx} ${plain(block.h)}`;
        const line = add(head, part, block);
        // a block of its own kind (serum markers, H classification) is found by its heading
        if (!/^p?[TNM] – /.test(block.h)) add(ctx, part)(block, block.h, { whole: true });
        for (const it of block.items) {
          if ("c" in it) {
            line(it, `${it.c} ${it.d} ${(!it.n && it.x) || ""}`, { cat: true });
            if (it.n) line(it, it.x);
          } else if ("notes" in it) it.notes.forEach((t, n) => line(it, t, { n }));
          else if ("table" in it) {
            const row = add(`${head} ${plain(it.table.cols.join(" "))}`, part, block);
            it.table.rows.forEach((r) => row(it, r.join(" ")));
          }
          else if ("grid" in it) line(it, it.grid.caption);
          else line(it, it.sub ?? it.p);
        }
      }
    }
  }

  const finder = createFinder({
    entries: () => entries,
    // the lines of a site under the name of their part and category
    rowsHtml(rows, link) {
      let head = "";
      const lab = Math.max(0, ...rows.map((e) => (e.cat ? labelLength(e.it) : 0)));
      const out = rows.map((e) => {
        const names = [e.part.name, e.whole ? "" : e.block?.h].filter(Boolean).map(rich).join(" · ");
        const top = names === head || e.whole ? "" : `<p class="fh">${names}</p>`;
        head = names;
        return top + link(e, e.cat ? catHtml({ ...e.it, l: 0 }, e.block.cols) : `<span class="ft">${rich(e.text)}</span>`);
      });
      return `<div class="fl" style="--lab:${lab}">${out.join("")}</div>`;
    },
    open(entry) {
      jumpTo = entry;
      goTo(entry.unit.href, show);
    },
    show: () => show(),
  });
  const labelLength = (it) => it.c.replace(/<\/?sup>/g, "").length;
  const mark = (it, n) => (hit && hit.it === it && hit.n === n ? " hit" : "");

  function current() {
    const [, sys = "", site = ""] = decodeURIComponent(location.hash.slice(1)).split("/");
    const s = Math.max(0, data.systems.findIndex((x) => slug(x.name) === sys));
    const t = Math.max(0, data.systems[s].sites.findIndex((x) => slug(x.name) === site));
    return [s, t];
  }

  const href = (system, site) => `#tnm/${slug(system.name)}/${slug(site.name)}`;

  // A category row: label | definition, or label | extra column | definition when the book
  // prints one (FIGO stage, Modified Chang stage). Levels are indented; labels may carry a
  // footnote mark.
  function catHtml(it, cols) {
    const lvl = it.l ? ` l1" style="--lvl:${it.l}` : "";
    const lab = `<span class="lab">${rich(it.c)}</span>`;
    const def = `<span class="def">${rich(it.d)}</span>`;
    const on = mark(it);
    if (cols) {
      const x = `<span class="xcol" data-h="${esc(cols[1])}">${rich(it.x || "")}</span>`;
      return `<div class="cat x3${on}${lvl}">${lab}${x}${def}</div>`;
    }
    return `<div class="cat${on}${lvl}">${lab}${def}</div>`;
  }

  // Larynx: a bracket joins `n` subsites, its text stands at the right of all of them.
  function joinedHtml(rows, text) {
    return (
      `<div class="joined"><div>${rows.map((it) => catHtml(it)).join("")}</div>` +
      `<p class="joined-t">${rich(text)}</p></div>`
    );
  }

  // Uvea, Figure 1: thickness (rows) by diameter (columns, below as in the book). A cell that
  // the book leaves without a number has only its shade.
  function gridHtml(g, on) {
    const row = (r, i) =>
      `<tr><th scope="row">${esc(r[0])}</th>` +
      r.slice(1).map((c, k) => `<td class="s${g.shade[i][k]}">${esc(c)}</td>`).join("") +
      `</tr>`;
    return (
      `<figure class="fig${on}"><p class="fig-ax">${esc(g.y)}</p><table class="grid"><tbody>` +
      g.rows.map(row).join("") +
      `<tr><td></td>${g.cols.map((c) => `<th scope="col">${esc(c)}</th>`).join("")}</tr>` +
      `</tbody></table><p class="fig-ax">${esc(g.x)}</p><figcaption>${esc(g.caption)}</figcaption></figure>`
    );
  }

  function itemsHtml(items, cols) {
    return items
      .map((it, i) => {
        if (it.n) return joinedHtml(items.slice(i, i + it.n), it.x);
        if (items.slice(0, i).some((b, k) => b.n && k + b.n > i)) return ""; // drawn with its bracket
        if ("c" in it) return catHtml(it, cols);
        if ("grid" in it) return gridHtml(it.grid, mark(it));
        if ("notes" in it) {
          return (
            `<div class="notes"><p class="notes-h">${it.notes.length > 1 ? "Notes" : "Note"}</p>` +
            it.notes.map((n, k) => `<p class="note${mark(it, k)}">${rich(n)}</p>`).join("") +
            `</div>`
          );
        }
        if ("table" in it) {
          const t = it.table;
          return (
            `<div class="ttab-wrap${mark(it)}"><table class="ttab"><thead><tr>` +
            t.cols.map((c) => `<th>${rich(c)}</th>`).join("") +
            `</tr></thead><tbody>` +
            t.rows.map((r) => `<tr>${r.map((c) => `<td>${rich(c)}</td>`).join("")}</tr>`).join("") +
            `</tbody></table></div>`
          );
        }
        if ("sub" in it) return `<p class="tsub${mark(it)}">${rich(it.sub)}</p>`;
        return `<p class="intro${mark(it)}">${rich(it.p)}</p>`;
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

  // Buttons to pT, pN, pM in the page title; on a site with parts, a line of buttons to its parts
  // above the text. The code in brackets ("Stomach (C16)") is left out of the button only: the
  // heading of the part has it, and the line stays one line.
  const jumpBtn = (x, i, full = x) =>
    `<button type="button" data-jump="${i}" title="${esc(full)}">${esc(x)}</button>`;
  const short = (h) => HEAD.exec(h)?.[1] ?? /\(([A-Z])\)$/.exec(h)?.[1] ?? h; // "... Classification (H)"
  function showJumps(site) {
    const named = site.parts.filter((p) => p.name).map((p) => p.name);
    const heads = site.parts.flatMap((p) => p.blocks.map((b) => b.h));
    els.jump.innerHTML = named.length ? "" : heads.map((h, i) => jumpBtn(short(h), i, h)).join("");
    els.parts.innerHTML = named.map((x, i) => jumpBtn(x.replace(/ \([^()]*\)$/, ""), i, x)).join("");
  }

  function onJump(e) {
    const b = e.target.closest("[data-jump]");
    if (!b) return;
    const parts = els.site.querySelectorAll(".tpart");
    const target = (parts.length ? parts : els.site.querySelectorAll(".blk:not(.ss)"))[Number(b.dataset.jump)];
    target.scrollIntoView({ block: "start" });
    target.querySelector(".blk-h, .tpart-h").focus({ preventScroll: true });
  }

  function blockHtml(b, tag, anat) {
    // label column as wide as the longest label ("pTis (Paget)"), in characters of the
    // monospaced font (in tables with an extra column the level indent is inside the label
    // column: 2 characters a level)
    const rows = b.items.filter((it) => "c" in it);
    const width = (it) => labelLength(it) + (b.cols ? 2 * it.l : 0);
    const lab = Math.max(0, ...rows.map(width));
    const head = b.cols
      ? `<div class="cat x3 hd">${b.cols.map((c) => `<span>${rich(c)}</span>`).join("")}</div>`
      : "";
    if (anat) {
      // closed until the user opens it (user decision 2026-12-25) or a found line is in it
      const open = Boolean(hit) && (hit.it === b || b.items.includes(hit.it));
      return (
        `<section class="blk ss" style="--lab:${lab}"><${tag} class="blk-h${mark(b)}">` +
        `<button class="ss-b" type="button" aria-expanded="${open}">${headHtml(b.h)}${CHEVRON}</button></${tag}>` +
        `<div class="blk-b"${open ? "" : " hidden"}>${itemsHtml(b.items, b.cols)}</div></section>`
      );
    }
    return (
      `<section class="blk" style="--lab:${lab}">` +
      `<${tag} class="blk-h${mark(b)}" tabindex="-1">${headHtml(b.h)}</${tag}>` +
      `<div class="blk-b">${head}${itemsHtml(b.items, b.cols)}</div></section>`
    );
  }

  function siteHtml(site) {
    const parts = site.parts
      .map((p) => {
        const inner =
          (p.intro || []).map((t, n) => `<p class="intro${mark(p, n)}">${rich(t)}</p>`).join("") +
          p.blocks.map((b) => blockHtml(b, p.name ? "h4" : "h3", false)).join("");
        return p.name
          ? `<section class="tpart"><h3 class="tpart-h${mark(p)}" tabindex="-1">${esc(p.name)}</h3>${inner}</section>`
          : inner;
      })
      .join("");
    return site.blocks.map((b) => blockHtml(b, "h3", true)).join("") + parts;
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
    const to = jumpTo;
    jumpTo = null;
    hit = to?.it ? to : null;
    els.title.textContent = site.name;
    showJumps(site);
    els.site.innerHTML = siteHtml(site);
    fitSide();
    els.slots.scrollTop = navTop;
    finder.ready();
    showCurrent();
    keepVisible(els.phoneSites, els.phoneSites.querySelector("[aria-current]"));
    if (to) {
      window.scrollTo(0, 0);
      showHit(els.site.querySelector(".hit"));
    }
  }

  function showCurrent() {
    keepVisible(els.slots, els.slots.querySelector(".slot[aria-current]"));
    keepVisible(els.slots, els.slots.querySelector(".tsite[aria-current]"));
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

  function onSubsitesClick(e) {
    const b = e.target.closest(".ss-b");
    if (!b) return;
    const open = b.getAttribute("aria-expanded") !== "true";
    b.setAttribute("aria-expanded", String(open));
    b.closest(".blk").querySelector(".blk-b").hidden = !open;
  }

  VIEWS.tnm = (view, ref) => {
    navTop = els?.slots.isConnected ? els.slots.scrollTop : 0;
    view.innerHTML = viewerHtml(
      ref, "tnm", "Search TNM 9 by site, category or text", "stomach, C16.0 or pN3b", "Systems and sites",
      `<nav class="phone-sites" aria-label="Sites"></nav><h2 class="ptitle"></h2>` +
        `<nav class="jump parts-nav" aria-label="Parts of this site"></nav><article class="tnm-site"></article>`,
    );
    view
      .querySelector(".hero .in")
      .insertAdjacentHTML("beforeend", `<nav class="jump" aria-label="On this page"></nav>`);
    els = {
      title: view.querySelector(".ptitle"),
      jump: view.querySelector(".hero .jump"),
      parts: view.querySelector(".parts-nav"),
      slots: view.querySelector(".slots"),
      phoneSites: view.querySelector(".phone-sites"),
      site: view.querySelector(".tnm-site"),
    };
    els.slots.addEventListener("click", onNavClick);
    els.jump.addEventListener("click", onJump);
    els.parts.addEventListener("click", onJump);
    els.site.addEventListener("click", onSubsitesClick);
    finder.wire(view);
    wirePanel(view, showCurrent);
    load().then(show, (err) => {
      els.site.innerHTML = errorHtml(err);
    });
  };
})();
