// Path Guide: page shell. Header tabs and a hash router (#morphology, #who...; empty = home).
// A reference book = one entry in REFERENCES (its header tab and home tile) + a view registered
// in VIEWS. Its colour comes from css/app.css by the data-book attribute.
"use strict";

const REFERENCES = [
  { id: "morphology", tab: "Morphology", title: "ICD-O-4 Morphology" },
  { id: "topography", tab: "Topography", title: "ICD-O-4 Topography" },
  { id: "who", tab: "WHO groups", title: "WHO groups" },
  { id: "tnm", tab: "TNM 9", title: "TNM 9 pathological categories" },
  { id: "tools", tab: "Tools", title: "Інструменти" },
];

// Views: reference id (or "home") -> function(container, reference).
const VIEWS = {};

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
      `${esc(r.tab)}</a></li>`,
  ).join("");
}

// Side lists (groups, systems) scroll on their own: at the top of a page, where the list starts
// lower, it is shorter, so that its last lines are never below the window.
function fitSide() {
  const side = document.querySelector(".side");
  if (side) side.style.setProperty("--free", `${window.innerHeight - side.getBoundingClientRect().top}px`);
}
window.addEventListener("scroll", fitSide, { passive: true });
window.addEventListener("resize", fitSide);

// Scrolls a side list (or a phone strip) just enough to show one of its lines, never the page.
function keepVisible(list, el) {
  if (!el) return;
  const a = list.getBoundingClientRect();
  const b = el.getBoundingClientRect();
  if (b.top < a.top) list.scrollTop -= a.top - b.top;
  else if (b.bottom > a.bottom) list.scrollTop += b.bottom - a.bottom;
  if (b.left < a.left) list.scrollLeft -= a.left - b.left + 16;
  else if (b.right > a.right) list.scrollLeft += b.right - a.right + 16;
}

function route() {
  const id = currentId();
  const ref = REFERENCES.find((r) => r.id === id);
  const view = document.getElementById("view");
  renderTabs(id);
  document.body.dataset.book = id || "home";
  VIEWS[id || "home"](view, ref);
  window.scrollTo(0, 0);
  fitSide();
  document.title = ref ? `${ref.title} · Path Guide` : "Path Guide";
}

window.addEventListener("hashchange", route);
// Run after every deferred script (e.g. classifier.js) has registered its view.
document.addEventListener("DOMContentLoaded", route);

// "Path Guide" on the home page itself does not change the address: draw the home page anew.
document.addEventListener("click", (e) => {
  if (e.target.closest(".brand") && !currentId()) {
    e.preventDefault();
    route();
  }
});

// No offline app any more (user decision 2026-12-04): remove a service worker and its
// caches left by an earlier version, so pages always come from the server.
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.getRegistrations().then((regs) => regs.forEach((r) => r.unregister()));
}
if ("caches" in window) {
  caches.keys().then((keys) => keys.filter((k) => k.startsWith("pathguide-")).forEach((k) => caches.delete(k)));
}
