// Tools: small UI kit shared by the tool screens (plain JS, Pixel GBA classes).
// Ported in behaviour from MORPHEOS apps/web/src/tools/{kit.tsx, store.ts} and its shared
// components (toast, dialog, confirm button). Ukrainian wording as in MORPHEOS.
//
// A tool screen is a view function (state -> HTML string). `mount` keeps the state in
// localStorage (key "tools.<name>", as MORPHEOS), rebuilds the view on every change and keeps
// the focus and caret in the field being typed in. Bindings in the HTML:
//   data-k="store.path"  input / select / checkbox / radio bound to that state value
//   data-a="action"      button that runs act[action](state, data-i) -> new state (or nothing)

export const esc = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

/* ---------- saved state ---------- */

export function load(key, init) {
  try {
    const s = localStorage.getItem(`tools.${key}`);
    if (s) return { ...init(), ...JSON.parse(s) };
  } catch {
    /* no storage or a broken record */
  }
  return init();
}
export function save(key, v) {
  try {
    localStorage.setItem(`tools.${key}`, JSON.stringify(v));
  } catch {
    /* no storage */
  }
}

const getPath = (o, path) => path.reduce((x, k) => (x == null ? x : x[k]), o);
function setPath(o, [k, ...rest], v) {
  const copy = Array.isArray(o) ? [...o] : { ...o };
  copy[k] = rest.length ? setPath(o[k], rest, v) : v;
  return copy;
}

/** Mount a tool: stores = { name: [localStorageKey, init] }; view(S) -> HTML; act = actions. */
export function mount(root, { stores, view, act = {}, after, set: custom }) {
  const S = {};
  for (const [name, [key, init]] of Object.entries(stores)) S[name] = load(key, init);
  const put = (next) => {
    for (const [name, [key]] of Object.entries(stores)) {
      if (next[name] !== S[name]) save(key, next[name]);
      S[name] = next[name];
    }
    paint();
  };
  const set = (path, v) => {
    const [name, ...rest] = path.split(".");
    // A path outside the stores goes to the tool's own setter (e.g. list items).
    if (!(name in stores)) return put(custom(S, path, v));
    put({ ...S, [name]: setPath(S[name], rest, v) });
  };

  function paint() {
    const a = document.activeElement;
    const keep = a && root.contains(a) && (a.dataset.k || a.dataset.a)
      ? { k: a.dataset.k, a: a.dataset.a, i: a.dataset.i, v: a.type === "radio" ? a.value : null,
          s: a.selectionStart ?? null, e: a.selectionEnd ?? null }
      : null;
    root.innerHTML = view(S);
    if (keep) {
      const sel = keep.k
        ? `[data-k="${keep.k}"]${keep.v != null ? `[value="${keep.v}"]` : ""}`
        : `[data-a="${keep.a}"]${keep.i != null ? `[data-i="${keep.i}"]` : ""}`;
      const el = root.querySelector(sel);
      if (el && !el.disabled) {
        el.focus({ preventScroll: true });
        if (keep.s != null && el.setSelectionRange && el.type === "text") el.setSelectionRange(keep.s, keep.e);
      }
    }
    after?.(root, S);
  }

  root.addEventListener("input", (e) => {
    const el = e.target.closest("[data-k]");
    if (!el || el.type === "checkbox" || el.type === "radio" || el.tagName === "SELECT") return;
    // Number fields accept digits, comma, dot and minus only (MORPHEOS NumIn).
    if (el.dataset.num != null) {
      const clean = el.value.replace(/[^\d.,-]/g, "");
      if (clean !== el.value) el.value = clean;
    }
    // data-tonum: stored as a number, 0 when empty (MORPHEOS: Number(v.replace(',', '.')) || 0).
    set(el.dataset.k, el.dataset.tonum != null ? Number(el.value.replace(",", ".")) || 0 : el.value);
  });
  root.addEventListener("change", (e) => {
    const el = e.target.closest("[data-k]");
    if (!el) return;
    // data-str: a checkbox stored as "1" / "" (MORPHEOS data-described tools).
    if (el.type === "checkbox") set(el.dataset.k, el.dataset.str != null ? (el.checked ? "1" : "") : el.checked);
    else if (el.type === "radio") { if (el.checked) set(el.dataset.k, el.dataset.n != null ? Number(el.value) : el.value); }
    else if (el.tagName === "SELECT") set(el.dataset.k, el.dataset.n != null ? Number(el.value) : el.value);
  });
  root.addEventListener("click", (e) => {
    const b = e.target.closest("[data-a]");
    if (!b || b.disabled || !root.contains(b)) return;
    const fn = act[b.dataset.a];
    if (!fn) return;
    const next = fn(S, b.dataset.i != null ? Number(b.dataset.i) : undefined, b, handle);
    if (next) put(next);
  });
  const handle = { get: () => S, put, paint };
  paint();
  return handle;
}

/* ---------- pieces of a tool screen ---------- */

const PLUS = "+";
const CROSS = "×";
export const ICON = { plus: PLUS, close: CROSS };

/** Number field: text with a decimal keypad, accepts comma and dot (MORPHEOS NumIn). */
export const numIn = (k, v, { ph = "", label = "", cls = "", tonum = false } = {}) =>
  `<input class="pg-field__input${cls ? ` ${cls}` : ""}" type="text" inputmode="decimal" autocomplete="off" data-num${tonum ? " data-tonum" : ""} data-k="${k}"` +
  ` value="${esc(v)}"${ph ? ` placeholder="${esc(ph)}"` : ""}${label ? ` aria-label="${esc(label)}"` : ""}>`;

/** Text field. */
export const textIn = (k, v, label = "") =>
  `<input class="pg-field__input" type="text" autocomplete="off" data-k="${k}" value="${esc(v)}"${label ? ` aria-label="${esc(label)}"` : ""}>`;

/** Select: options = [[value, label], ...]; numeric values keep their type (data-n). */
export const select = (k, v, options, { label = "", numeric = false, cls = "", groups = null } = {}) => {
  const opt = ([a, b]) => `<option value="${esc(a)}"${String(a) === String(v) ? " selected" : ""}>${esc(b)}</option>`;
  const body = groups ? groups.map((g) => (g.label ? `<optgroup label="${esc(g.label)}">${g.options.map(opt).join("")}</optgroup>` : g.options.map(opt).join(""))).join("") : options.map(opt).join("");
  return `<select class="pg-field__input${cls ? ` ${cls}` : ""}" data-k="${k}"${numeric ? " data-n" : ""}${label ? ` aria-label="${esc(label)}"` : ""}>${body}</select>`;
};

/** One of a few options as segments (MORPHEOS Seg). */
let segN = 0;
export const seg = (k, v, options, label) => {
  const name = `seg${++segN}`;
  return `<div class="seg" role="radiogroup" aria-label="${esc(label)}">` +
    options.map(([a, b]) => `<label><input type="radio" name="${name}" data-k="${k}" value="${esc(a)}"${String(a) === String(v) ? " checked" : ""}><span>${esc(b)}</span></label>`).join("") +
    "</div>";
};

export const check = (k, v, label, cls = "hrow", str = false) =>
  `<label class="${cls} chk"><input type="checkbox" data-k="${k}"${str ? " data-str" : ""}${v ? " checked" : ""}>${label}</label>`;

/** Labelled field (MORPHEOS `.f`): label text, control, optional hint. */
export const field = (label, control, hint = "", cls = "") =>
  `<label class="f${cls ? ` ${cls}` : ""}"><span>${label}</span>${control}${hint ? `<small class="hint">${hint}</small>` : ""}</label>`;
/** Same, for controls that are not a single input (segments, groups). */
export const fieldDiv = (label, control, hint = "", cls = "") =>
  `<div class="f${cls ? ` ${cls}` : ""}"><span>${label}</span>${control}${hint ? `<small class="hint">${hint}</small>` : ""}</div>`;

export const btn = (a, label, { i = null, cls = "", title = "", disabled = false, pressed = null } = {}) =>
  `<button class="pg-btn pg-btn--sm${cls ? ` ${cls}` : ""}" type="button" data-a="${a}"${i != null ? ` data-i="${i}"` : ""}` +
  `${title ? ` title="${esc(title)}"${/\bicon\b/.test(cls) ? ` aria-label="${esc(title)}"` : ""}` : ""}${disabled ? " disabled" : ""}${pressed != null ? ` aria-pressed="${pressed}"` : ""}>${label}</button>`;

/** A block of the tool screen: title row (with extra controls) and body. */
export const block = (title, body, extra = "") =>
  `<section class="pg-window block"><div class="bh"><h3>${title}</h3>${extra}</div>${body}</section>`;

/** Verdict: the main result with a tone (pos / neg / warn / info / bad); title is HTML, sub is text. */
export const verdict = (tone, title, sub = "") =>
  `<div class="verdict ${tone || "info"}"><span class="vt">${title}</span>${sub ? `<span class="vs">${esc(sub)}</span>` : ""}</div>`;

/** Key-value list of results. */
export const kv = (pairs) =>
  pairs.length ? `<dl class="kv">${pairs.map(([a, b]) => `<div><dt>${esc(a)}</dt><dd>${esc(b)}</dd></div>`).join("")}</dl>` : "";

/** Ready wording for the report with "Скопіювати" (MORPHEOS ResultText + CopyButton). */
export const resultText = (text, empty) =>
  `<div class="out"><p class="${text ? "txt" : "muted"}">${esc(text || empty)}</p>` +
  `<button class="pg-btn pg-btn--sm copy" type="button" data-copy="${esc(text)}"${text ? "" : " disabled"}>Скопіювати</button></div>`;

/* ---------- toast, dialog, confirm ---------- */

let toastEl = null;
let toastTimer = 0;
/** Short message at the bottom; optional action button (e.g. "Повернути"). */
export function toast(msg, { err = false, ms = 3000, action = null } = {}) {
  toastEl?.remove();
  clearTimeout(toastTimer);
  const t = document.createElement("div");
  t.className = `toast pg-window${err ? " err" : ""}`;
  t.setAttribute("role", "status");
  t.innerHTML = `<span>${esc(msg)}</span>`;
  if (action) {
    const b = document.createElement("button");
    b.className = "pg-btn pg-btn--sm";
    b.type = "button";
    b.textContent = action.label;
    b.addEventListener("click", () => { action.run(); t.remove(); });
    t.append(b);
  }
  document.body.append(t);
  toastEl = t;
  toastTimer = setTimeout(() => t.remove(), ms);
}

// "Скопіювати": one handler for every copy button on the page.
document.addEventListener("click", async (e) => {
  const b = e.target.closest("button.copy[data-copy]");
  if (!b || b.disabled) return;
  try {
    await navigator.clipboard.writeText(b.dataset.copy);
    toast("Скопійовано");
  } catch {
    toast("Не вдалося скопіювати: браузер не дав доступу до буфера обміну.", { err: true });
  }
});

/** Modal dialog window: title, HTML body, "Закрити". */
export function dialog(title, html) {
  const d = document.createElement("dialog");
  d.className = "pg-window tdialog";
  d.setAttribute("aria-label", title);
  d.innerHTML =
    `<div class="dh"><h3>${esc(title)}</h3></div><div class="db">${html}</div>` +
    `<div class="df"><button class="pg-btn pg-btn--sm" type="button" data-close>Закрити</button></div>`;
  d.addEventListener("click", (e) => {
    if (e.target === d || e.target.closest("[data-close]")) d.close();
  });
  d.addEventListener("close", () => d.remove());
  document.body.append(d);
  d.showModal();
  return d;
}

/** Two-step button: the first click asks (label changes), the second one runs. */
export function confirmClick(b, question, run) {
  if (b.dataset.armed) {
    run();
    return;
  }
  const label = b.innerHTML;
  b.dataset.armed = "1";
  b.innerHTML = esc(question);
  b.classList.add("armed");
  setTimeout(() => {
    if (!b.isConnected) return;
    delete b.dataset.armed;
    b.innerHTML = label;
    b.classList.remove("armed");
  }, 4000);
}
