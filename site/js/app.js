// Path Guide: page shell. Header tabs, home start screen and a hash router (#morphology, #who...).
// A reference book = one entry in REFERENCES (its header tab) + a view registered in VIEWS (added in later steps).
"use strict";

const REFERENCES = [
  { id: "morphology", tab: "MORPHOLOGY", title: "ICD-O-4 Morphology" },
  { id: "topography", tab: "TOPOGRAPHY", title: "ICD-O-4 Topography" },
  { id: "who", tab: "WHO GROUPS", title: "WHO groups" },
  { id: "tnm", tab: "TNM 9", title: "TNM 9 pathological categories" },
  { id: "tools", tab: "TOOLS", title: "Інструменти" },
];

// Views for each reference book: id -> function(container, reference). Filled in later steps.
const VIEWS = {};

const CURSOR =
  '<svg class="pg-cursor" viewBox="0 0 4 7" aria-hidden="true">' +
  '<path d="M0 0h1v7H0zM1 1h1v5H1zM2 2h1v3H2zM3 3h1v1H3z"/></svg>';

const esc = (s) =>
  String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

function currentId() {
  // "#who/skin" -> "who": a view may use the rest of the hash for its own state.
  const id = decodeURIComponent(location.hash.slice(1)).split("/")[0];
  return REFERENCES.some((r) => r.id === id) ? id : "";
}

function renderTabs(active) {
  document.getElementById("tabs").innerHTML = REFERENCES.map(
    (r) =>
      `<li><a class="tab" href="#${r.id}"${r.id === active ? ' aria-current="page"' : ""}>` +
      `${CURSOR}<span>${esc(r.tab)}</span></a></li>`,
  ).join("");
}

// Home: 16-bit start screen. The menu lists the reference books; ▶ marks the selected one.
function renderHome(view) {
  view.replaceChildren(document.getElementById("title-tpl").content.cloneNode(true));
  const menu = document.getElementById("title-menu");
  menu.innerHTML = REFERENCES.map(
    (r, i) =>
      `<li><a class="title-item${i === 0 ? " sel" : ""}" href="#${r.id}">` +
      `${CURSOR}<span>${esc(r.tab)}</span></a></li>`,
  ).join("");
  const items = [...menu.querySelectorAll("a")];
  const select = (a) => items.forEach((x) => x.classList.toggle("sel", x === a));
  menu.addEventListener("mouseover", (e) => {
    const a = e.target.closest("a");
    if (a) select(a);
  });
  menu.addEventListener("focusin", (e) => select(e.target.closest("a")));
}

// Arrow keys move the start-screen cursor; Enter opens the selected book.
document.addEventListener("keydown", (e) => {
  const items = [...document.querySelectorAll("#title-menu a")];
  if (!items.length || e.altKey || e.ctrlKey || e.metaKey) return;
  const i = items.findIndex((a) => a.classList.contains("sel"));
  if (e.key === "ArrowDown" || e.key === "ArrowUp") {
    e.preventDefault();
    const next = items[(i + (e.key === "ArrowDown" ? 1 : items.length - 1)) % items.length];
    next.focus();
  } else if (e.key === "Enter" && !e.target.closest("a, button, input")) {
    e.preventDefault();
    location.hash = items[Math.max(i, 0)].getAttribute("href");
  }
});

function renderReference(view, ref) {
  if (VIEWS[ref.id]) {
    VIEWS[ref.id](view, ref);
    return;
  }
  view.innerHTML =
    `<section class="pg-window page"><div class="pg-window__body">` +
    `<h2>${esc(ref.title)}</h2><p>Not built yet.</p></div></section>`;
}

function route() {
  const id = currentId();
  const ref = REFERENCES.find((r) => r.id === id);
  renderTabs(id);
  const view = document.getElementById("view");
  document.body.classList.toggle("is-home", !ref);
  if (ref) renderReference(view, ref);
  else renderHome(view);
  document.title = ref ? `${ref.title} · Path Guide` : "Path Guide";
}

window.addEventListener("hashchange", route);
// Run after every deferred script (e.g. classifier.js) has registered its view.
document.addEventListener("DOMContentLoaded", route);

// No offline app any more (user decision 2026-12-04): remove a service worker and its
// caches left by an earlier version, so pages always come from the server.
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.getRegistrations().then((regs) => regs.forEach((r) => r.unregister()));
}
if ("caches" in window) {
  caches.keys().then((keys) => keys.filter((k) => k.startsWith("pathguide-")).forEach((k) => caches.delete(k)));
}
