// Path Guide: home page. Five tiles, one per reference book (name and drawing only), that together
// fill the window under the header, so the page does not scroll. Search is on the pages of the
// books (user decision 2026-12-25).
"use strict";

VIEWS.home = (view) => {
  view.innerHTML =
    `<section class="home"><h1 class="vh">Path Guide</h1><div class="in tiles">${REFERENCES.map(
      (r) =>
        `<a class="tile" data-book="${r.id}" href="#${r.id}"><h2>${esc(r.tab)}</h2>` +
        `<div class="art">${ART[r.id]}</div></a>`,
    ).join("")}</div></section>`;
};
