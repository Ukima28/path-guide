# Path Guide
Personal reference site for a pathologist: ICD-O-4 morphology and topography classifiers, WHO groups viewer, TNM 9 pathological categories viewer, Tools (pathologist's calculators from MORPHEOS, in Ukrainian). Details: @SPEC.md, plan: @PLAN.md

## Commands
- Build data: `uv run pathguide build` (reads `sources/ICD-O-4.xlsx`, `sources/WHO group.docx`, `sources/tnm 9th.pdf`; writes `site/data/*.json`)
- Offline file list: `uv run pathguide precache` (writes `site/precache.js`; `build` runs it too). Run it after changing any file in `site/`, or a test fails
- Site: `uv run python -m http.server 8000 -d site` → http://localhost:8000
- Publish: commit on `main`, then `git push` (the Pages workflow deploys `site/` to https://ukima28.github.io/path-guide/). Run the tests and `pathguide precache` first
- Tests: `uv run pytest` (first time: `uv run playwright install chromium`)
- Lint / format: `uv run ruff check . && uv run ruff format --check .`

## Project rules
- WHO codes are shown exactly as in the book (ICD-O-4 in Digestive, ICD-O-3 elsewhere): never convert, normalise or link them; keep † and *.
- TNM: show p categories only, by the rules in SPEC "TNM viewer" (separate p list wins; "corresponds" → rename c→p labels only; pM = pM1 from page 8, never pM0/pMX). Never type TNM text by hand; overrides only map blocks.
- Accuracy first: terms are copied exactly from the sources. Never edit, reword, translate or "fix" source text. Never hand-edit `site/data/`; change the build script.
- Show only code and term (see SPEC.md "What a card shows"). No extra fields without the user's approval.
- `sources/` and the other ignored source folders (see `.gitignore`) are copyrighted (IARC, WHO, UICC/Wiley) and never committed. User decision 2026-12-04: the repo is public on GitHub and the site is on GitHub Pages (plan: `docs/plans/step-17-github-pages.md`). Only `main` (fresh history) is pushed; local `master` never is.
- Design: Pixel GBA design system (https://claude.ai/artifact/FgEjUPhZKhaeBed14XaP4M), read with the Artifact tool. Use its tokens and `pg-*` classes; no React. Day theme only. Font is Free Pixel (`site/fonts/`, not Pixelify Sans), no bold, no text-shadow. Must work on phone, tablet, desktop (see SPEC "Design").
- Site is static (HTML/CSS/plain JS), no framework, no front-end build step. Both classifiers share one page script; a reference book is a config + data file.
- GitHub repo (user decision): its README and description cite only the law, order of the
  Ministry of Health of Ukraine No. 473 of 07.04.2026; no mention of other sources there.
  No tracked file except `.gitignore` may name the private source folder (checked by `tests/test_repo.py`).
- Data updates: replace `sources/ICD-O-4.xlsx`, run the build, show the user the change report, commit only after they agree.
- No real patient data anywhere.

## Mentor mode
The user is not a programmer; they direct agents. So:
- Work on one PLAN.md step at a time. Do not jump ahead.
- A step is done when its PLAN.md check passes. Show proof (test output, command and
  result), mark `[x]` in PLAN.md, commit.
- End every reply where work stops with a block:
  `➡ Далі:` one concrete tip + ready text of the next prompt.
- What to suggest:
  - step done -> `/clear`, then the prompt for the next step
  - next step touches many files or approach is unclear -> plan mode (Shift+Tab)
  - need to research or read many files -> subagent
  - big step finished -> subagent review against SPEC.md, only substantive notes
  - same fix tried twice and still broken -> `/clear` and a new, more precise prompt
  - requirements changed -> update SPEC.md and PLAN.md first, then code
- Explain decisions plainly: what was done, why, how to see it.
