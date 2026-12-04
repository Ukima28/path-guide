# Notes: source materials (stage 1, restart 2026-12-01)

The project was restarted from scratch. The earlier spec (ICD-O + WHO + TNM + MCP)
is only in git history (commit 86adf24) and is not binding.

## User's idea (as stated)
- A tool that will hold **several reference books**. First two:
  1. **ICD-O-4 morphology classifier**: look and feel like the user's earlier HTML prototype.
  2. **ICD-O-4 topography classifier**: same approach as morphology.
- Source: the IARC ICD-O-4 release of 16 July 2026 (private source folder).
- Search by morphology code (and, by analogy, topography code).
- When a code has several terms: show the Preferred term, and synonyms in an
  accordion (expand/collapse).
- No Ukrainian translation for now, but the design must leave room for it later.
- Annexes (ICD-O-3.2 → ICD-O-4 change logs) are NOT needed.
- Show only code and term. Nothing else (no topography hints, see also, excludes, notes).
- Design system: the user's "Pixel GBA" artifact
  (https://claude.ai/artifact/FgEjUPhZKhaeBed14XaP4M). Read it with the Artifact tool
  (`project/README.md`, `project/tokens.json`, `components/<Name>/README.md`).
  Pixel font (Pixelify Sans, Cyrillic), double window frames, hard shadows, 3px grid,
  light ("Day") and dark ("Night") themes via `data-theme`, accent orange, info blue.
  Components: Button, Window, DialogBox, Menu, Meter, TextField, Badge, Slot
  (React 18 bundle, or plain `pg-*` CSS classes). No accordion component: build one
  in the same style. Its README warns it is not meant for dense data lists.
  The prototype is the reference for features, not for the look.

## What we have

### The HTML prototype (user's first project, used as a reference)
- Single HTML file, data embedded as JS: 2390 ICD-O-4 morphology codes,
  one row per code: `[code, term_en, term_uk, verified, flags]`.
- Only Preferred terms; no synonyms. Ukrainian terms are machine translations:
  0 verified, 41 flagged "for review".
- Features: search box (Ctrl+K, Esc clears) over code, 4-digit form (8140A/3 → 8140/3),
  code without slash, EN and UK terms; apostrophe/hyphen-insensitive; highlights matches;
  colour stripe + badge by behaviour (/0 benign, /1 uncertain, /2 in situ, /3 malignant,
  /6 metastatic, /9 uncertain primary/metastatic); copy buttons
  "`term (ICD-O-4: code)`"; "for review" filter; shows 150 results, then "show more".
- Look: light theme, Inter + IBM Plex Mono, cards, blue accent, max width 860px.

### `ICD-O-4.xlsx` (IARC, dated 16 July 2026)
**Morphology** sheet, 4780 rows:
- Columns: ICDO4, Level, Term, Code reference (topography hint like `(C22.0)`), obs,
  See also, See note, Includes, Excludes, Other text.
- Levels: `Preferred` 2389, `Synonym` 2109, `Related` 222, plus headings:
  level 2 (49, e.g. `814-838 Adenomas and adenocarcinomas`) and level 3 (10, sub-groups
  inside lymphomas and leukaemias).
- 2390 codes; every code but one has exactly one Preferred term, always its first row.
  85032/0 has only a Synonym ("Ductal papilloma, NOS") and a Related row, no Preferred.
  79 codes have a letter in the
  5th position (e.g. `8140A/3`).
- `[obs]` (obsolete) marks 455 terms: 95 Preferred, 329 Synonym, 31 Related.
- See also: 29 rows; Excludes/except: 76 rows; topography hint: 1943 rows.

**Topography** sheet, 1362 rows:
- Columns: ICDO4, Level, Term, Note, code_reference, obs, See also, See note,
  Includes, Excludes, Other text.
- Levels: heading 2 (10 system groups, e.g. `C00-C14 LIP, ORAL CAVITY AND PHARYNX`),
  heading 3 (69 three-character sites, e.g. `C00 LIP`), `Preferred` 337,
  `Synonym` 153, `Related` 629, `Related list` 18 + `Bullet` 145
  (e.g. C44.3 "Skin of:" → cheek, chin, face...).
- Notes and Includes/Excludes on some sites ("see section 4.2.6", "see list under C47").

### Annexes (not used: user decision)

### `Morphology_annexes.xlsx` (ICD-O-3.2 → ICD-O-4 change log)
New codes (4-digit) 172, new codes (5-digit) ~1767, code changes 33, deleted codes 29
(with reason), behaviour changes 48, new terms ~1848, term changes ~935 (with type,
e.g. "US to WHO spelling"), deleted terms 23 (with reason).

### `Topography_annexes.xlsx`
New codes 22, code changes 17, new terms 14, term changes 13, the full list of
optional 5-character topography codes (e.g. `C18.01 Caecum`), 125 new optional codes.

### Other files in the source folder (not mentioned by the user this time)
`ICD-O-3.2.xls`, `WHO group.docx`, `tnm 9th.pdf`, TNM 8th edition PDF.

## What follows
- Both classifiers can be built entirely from structured xlsx data: no manual extraction.
- Card: code + Preferred term; accordion with the other terms of the same code
  (Synonym, and possibly Related / list items: to be confirmed).
- Group headings (morphology 2-3 levels, topography 2-3 levels) can be used for browsing.
- Data shape should have a slot for translations (e.g. per-term `uk`), left empty now.

## Gaps / open questions
- Is "search by code" only, or also by term (as in `index.html`)?
- Copy buttons: keep the "`term (ICD-O-4: code)`" format?
- Which reference books come next (WHO, TNM, ICD-O-3.2...) and does that affect v1?
- Where it runs: local file, local server, online? One user or colleagues?
- Copyright: IARC content is copyrighted; a public website is not allowed.
- The ICD-O-4 file is dated 16 July 2026: is it final? Expect updates.

## Interview decisions (2026-12-01)
- Search: by code and by term. Accordion: all other terms, no type labels, no obs marks.
- Runs locally first; one user. Later hosting: private GitHub repo → Cloudflare Pages +
  Cloudflare Access (GitHub Pages from a private repo is public on free plans).
- v1 extras: offline (PWA), browse by groups. Not wanted: copy buttons, dark theme switch.
- Updates are done through Claude. Success criterion: accuracy first.
- Next reference books: WHO groups, TNM 9.
- WHO groups: included in v1 as a browse-only viewer of all approved entities per system.
  Codes stay exactly as in the WHO Blue Book (ICD-O-4 in Digestive, ICD-O-3 elsewhere):
  no conversion, no linking. † and * kept. `WHO group.docx`: 6816 paragraphs,
  3587 lines with 4-digit codes, 556 with 5-character codes, never both on one line;
  13 systems (Eye, Skin, Female genital, Soft tissue/bone, Breast lack the usual
  chapter heading); indentation via NBSP runs, differs per chapter.

## TNM decisions (2026-12-01)
- TNM 9 added to v1 as a browse-only viewer (system → site → page), like WHO.
- Per site: Anatomical Sites and Subsites, pT, pN, pM, notes under categories,
  lymph node requirement text under pN. No stage tables, prognostic grids, rules.
- p rules: separate p list wins; "pT corresponds to cT" → take c list, rename labels
  c→p (also in its notes); pM = pM1 from page 8 (pM0/pMX are invalid), with cM1
  sub-categories renamed to pM1a… when the site has them.
- Excluded: Hodgkin/NHL (no TNM), Essential TNM, Paediatric. Brain: "not applicable"
  sentences shown as is.
- PDF: pdftotext/pdfplumber extract cleanly; soft hyphens (U+00AD), page furniture,
  side tabs and figure labels must be removed. Some sites share blocks between parts
  (Pharynx: "Oropharynx – HPV Independent and Hypopharynx" N block).
