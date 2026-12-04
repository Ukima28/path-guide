# Path Guide

A reference site for pathologists: oncology morphology and topography codes, tumour
groups, pathological staging categories, and calculators (Tools, in Ukrainian).

Basis: order of the Ministry of Health of Ukraine No. 473 of 07.04.2026.

**Site:** https://ukima28.github.io/path-guide/

It works on phone, tablet and desktop, and can be installed as an app that works offline
(in Chrome: the "Install" icon in the address bar).

## Run locally

Requires [uv](https://docs.astral.sh/uv/).

```sh
uv run python -m http.server 8000 -d site   # then open http://localhost:8000
```

## Tests

```sh
uv run playwright install chromium   # first time only
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

## Publishing

Every push to `main` publishes the `site/` folder to GitHub Pages
(`.github/workflows/pages.yml`). After changing any file in `site/`, run
`uv run pathguide precache` so the installed app picks up the change.
