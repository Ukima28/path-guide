# Step 17: public GitHub repo + GitHub Pages

User decision (2026-12-04), asked while step 15 waits for the user's offline check:
"Розгортання на github + github Pages"; answers: hosting = GitHub Pages, public;
repo = public. This replaces the earlier rules "never push to a public remote" and
"the site must never be public" and the SPEC plan "private repo → Cloudflare Pages + Access".
The user's legal basis: order of the Ministry of Health of Ukraine No. 473 of 07.04.2026.
Risk stated to the user before the decision: the site and the repo show IARC / WHO /
UICC (Wiley) content to everyone.

Status: approved by the user (2026-12-04): repo name `path-guide`, keep the Free Pixel font.

## What stays private
- `sources/`, the other private source folders and `build/` stay in `.gitignore` (the original files and the
  TNM review list are never committed).
- The current local history (`master`, 70+ commits) is never pushed: it names files in the private
  source folder. GitHub gets a fresh history.

## Plan
1. **No references to the private source folder** in tracked files: reword SPEC, PLAN, CLAUDE.md,
   `docs/notes.md` (e.g. "the user's earlier HTML prototype" instead of the file path;
   the font line keeps the font name, author and licence, not the path).
   New test `tests/test_repo.py`: no tracked file except `.gitignore` names that folder.
2. **README.md** (English): what the site is (four references + Tools), the Pages link,
   how to run it locally and the tests. The only source it cites: order of the Ministry of
   Health of Ukraine No. 473 of 07.04.2026. Repo description: the same, one line.
3. **Pages deploy**: `.github/workflows/pages.yml`, on push to `main`: upload the `site/`
   folder as is and deploy it (official actions: checkout, configure-pages,
   upload-pages-artifact, deploy-pages; versions checked in their docs before writing).
   No build step in CI: data is built locally (sources are not in the repo) and the tests run
   locally before each commit, as now.
4. **Fresh history**: an orphan branch `main` with one commit of the current tree; the commit
   author email is the GitHub no-reply address (the personal email stays out of the
   public repo). Local `master` is kept as an archive and never pushed. From now on work
   continues on `main`.
5. **Publish** (only after the user's "yes" in chat): `gh repo create` public repo,
   push `main`, enable Pages with "GitHub Actions" as the source, wait for the deploy.
6. **Docs**: CLAUDE.md commands (push = deploy), SPEC "Online hosting", this file.

## Check
- `uv run pytest` green incl. the source-folder test.
- `git log` on `main` has one commit; no commit on GitHub names the source folder.
- The Pages URL opens in Chrome: home, all four references, Tools, ICD-O search; the service
  worker was removed later (see Progress).

## User answers (2026-12-04)
1. Repo name: `path-guide` → `https://ukima28.github.io/path-guide/`.
2. Font: keep Free Pixel (licence "DEMO - not for commercial use"; the site is non-commercial).
3. Step 16 is done after 17; step 15 is checked on the Pages site.

## Progress
- 2026-12-04: published. Repo https://github.com/Ukima28/path-guide (public, `main`, one
  commit by the no-reply address; local `user.email` set to it). Pages deploy green;
  in Chrome the site opens at https://ukima28.github.io/path-guide/, ICD-O search
  `8140/3` → 13 found, service worker scope `/path-guide/`, 43 files cached, font loaded.
- 2026-12-04: user: "прибери PWA" — offline app removed (step 15 cancelled); `site/sw.js`
  stays as a clean-up worker that unregisters itself and clears the old cache.
