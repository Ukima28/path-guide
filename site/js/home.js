// Path Guide: home page. One search box over both ICD-O-4 classifiers and five tiles, one per
// reference book (name and drawing only). While there is text in the box, the results replace
// the tiles, under the headings Morphology and Topography; a heading without results is not
// shown. Same search rules and cards as on the classifier pages (ENGINES in classifier.js).
"use strict";

const HOME_PAGE = 10; // cards per classifier before "Show more", so that both headings are near

VIEWS.home = (view) => {
  let query = "";
  let limits = {};
  view.innerHTML =
    `<section class="home">` +
    heroHtml("Code or term", "q-home", "Search ICD-O-4 by code or term", "8140/3, C18.0 or mucinous") +
    `<div class="in"><p class="meta vh" role="status"></p>` +
    `<div class="tiles">${REFERENCES.map(
      (r) =>
        `<a class="tile" data-book="${r.id}" href="#${r.id}"><h2>${esc(r.tab)}</h2>` +
        `<div class="art">${ART[r.id]}</div></a>`,
    ).join("")}</div>` +
    `<div class="browse" hidden></div></div></section>`;
  const root = view.firstElementChild;
  const tiles = view.querySelector(".tiles");
  const browse = view.querySelector(".browse");
  const status = view.querySelector(".meta");
  const books = Object.entries(ENGINES);
  const loadAll = () => Promise.all(books.map(([, engine]) => engine.load()));

  function show() {
    const on = Boolean(query.trim());
    tiles.hidden = on;
    browse.hidden = !on;
    if (!on) {
      status.textContent = "";
      browse.innerHTML = "";
      return;
    }
    const found = books
      .map(([id, engine]) => ({ id, engine, results: engine.search(query) }))
      .filter((b) => b.results.length);
    status.textContent = `${found.reduce((n, b) => n + b.results.length, 0)} found`;
    browse.innerHTML = found.length
      ? found
          .map(({ id, engine, results }) => {
            const limit = limits[id] ?? HOME_PAGE;
            return (
              `<section class="results" data-book="${id}">` +
              `<h2 class="book-h">${esc(REFERENCES.find((r) => r.id === id).tab)}</h2>` +
              results.slice(0, limit).map(engine.resultHtml).join("") +
              (results.length > limit ? MORE_HTML : "") +
              `</section>`
            );
          })
          .join("")
      : nothingHtml(query);
  }

  function refresh() {
    if (!query.trim()) {
      show();
      return;
    }
    loadAll().then(show, (err) => {
      tiles.hidden = true;
      browse.hidden = false;
      browse.innerHTML = errorHtml(err);
    });
  }

  loadAll().catch(() => {}); // ready before the first letter; an error is shown on search
  wireSearch(view, (q) => {
    query = q;
    limits = {};
    scrollUp(root);
    refresh();
  });
  browse.addEventListener("click", (e) => {
    const id = e.target.closest("[data-book]")?.dataset.book;
    if (!ENGINES[id] || ENGINES[id].onCardClick(e)) return;
    if (e.target.closest(".moreb")) {
      limits[id] = (limits[id] ?? HOME_PAGE) + PAGE_SIZE;
      show();
      browse.querySelector(`[data-book="${id}"] .moreb`)?.focus({ preventScroll: true });
    }
  });
};
