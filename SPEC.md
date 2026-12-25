# Path Guide: SPEC

A personal reference tool for a pathologist that holds several reference books.
Version 1 has four: the **ICD-O-4 morphology** and **ICD-O-4 topography** classifiers,
the **WHO groups** viewer and the **TNM 9** (UICC, 9th edition) pathological
categories viewer. A fifth tab, **TOOLS**, holds the pathologist's calculators (see
"Tools"). The code layout must make adding a new reference book easy.

## User
- One user: a practising pathologist (domain expert, not a programmer).
- Today: searches the IARC `ICD-O-4.xlsx` by hand. An earlier single-file prototype
  (the user's earlier single-file HTML prototype) showed only Preferred morphology terms.

## Main scenario
1. The user opens the site (GitHub Pages or locally).
2. Picks a reference book (Morphology, Topography, WHO groups, TNM 9) or Tools, from the
   home tiles or the header tabs.
3. Inside a classifier: types a code or a word in its search box, or browses the groups.
4. Sees cards: **code + Preferred term**. Each card expands (accordion) to show all
   other terms of that code.
5. Done: the user has the exact code and term as written in the IARC file.

## What a card shows
- Only code and term. Nothing else: no behaviour badges, no topography hints,
  no see also / excludes / notes, no [obs] marks, no term type labels.
- Collapsed: code + Preferred term.
- Expanded: all other terms of the code in file order (Synonym and Related, shown the
  same way). Topography "Related list" rows (e.g. C44.3 "Skin of:") are shown with
  their bullet items (cheek, chin, face...) nested under them.
- A code with no other terms has no expand control.
- A code with no Preferred row (85032/0 in the current file) is never dropped: its card,
  browse list and search results show its first term from the file; the rest go in the
  accordion (user decision).

## Search (both classifiers)
- One box; results update while typing; Ctrl+K focuses, Esc clears.
- By code, tolerant to format:
  - morphology: `8140`, `81400`, `8140/3`, `81403`, `8140A`, `8140a/3`;
  - topography: `C18`, `C18.0`, `C180`, `c18.0`.
  A code query matches codes that start with it.
  A 5-digit morphology query can be read two ways (`81403` = code 81403/0, or `8140/3` in
  4-digit form): results include both readings, so no code is missed.
- By term: case-insensitive, every typed word must occur in some term of the code
  (Preferred or any other); typographic apostrophes and dashes are treated as plain;
  letters with accents match plain letters (`sezary` finds Sézary, `waldenstrom` finds
  Waldenström; user decision). Terms are always shown exactly as in the file.
- If the match is in a non-Preferred term, the card opens automatically and the matched
  terms get a light background (every term of the card that holds all the words). The
  typed words themselves are not coloured, in terms or codes (user decision).
- Long result lists are shown in portions ("show more").
- The home page has no search (user decision, 2026-12-25; replaces the home page search of
  2026-12-24).

## Browse by groups
- Morphology: the file's headings (level 2, e.g. `814-838 Adenomas and
  adenocarcinomas`, and level 3 inside lymphomas and leukaemias) → codes.
- Topography: system groups (`C00-C14 LIP, ORAL CAVITY AND PHARYNX`) → three-character
  sites (`C00 LIP`) → codes.
- Group headings show code range + name only.
- The list of groups is folded to a narrow "Groups" button at the left edge and opens on a
  click; folded by default, in both classifiers and (user decision, the same day) for the systems
  of WHO groups and TNM 9 ("Systems" button); it stays as the user left it until the site
  is reloaded (user decision, 2026-12-25). On phones the groups are the swipe strip.
- Headings keep the file's levels; a heading with no codes of its own (e.g. level-3
  "Non-Hodgkin lymphomas", followed directly by "Mature B-cell lymphomas") is shown as
  in the file (user decision).

## Search in WHO groups and TNM 9 (user decision, 2026-12-25)
- The same search box as in the classifiers, in the title band; it stays visible while
  scrolling. Results while typing, Ctrl+K, Esc, "show more" in portions; the same tolerance to
  case, accents, apostrophes and dashes.
- It searches all systems at once; results stand in place of the page, under their system and
  section (WHO) or system and site (TNM). Text and codes are shown exactly as in the book.
- Every typed word must occur in the line itself or in what it stands under (headings, section,
  site, system), and at least one in the line itself: `oesophagus adenocarcinoma`, `breast pN3b`.
  Sections and sites whose name matches come first.
- WHO codes are matched as printed, from their first character, with or without the slash
  (`8140`, `8140/3`, `81403`). They are not converted: `8140/3` does not find `81400/3`.
- TNM: names of sites and their parts, category labels, definitions, notes and texts, codes of
  the subsites (`C16.0`, `C160`). A site whose text has no ICD-O code on the page is not found by code.
- A click on a result opens its place: the section or site is opened at the line, which gets the
  light background. The "← Results" button in the search box returns to the results.

## WHO groups viewer
- An interactive viewer of all approved WHO Blue Book entities (nosologies),
  one system at a time, with a search over all systems (see "Search in WHO groups and TNM 9").
- Home of the viewer: list of systems (Digestive, Eye and orbit, Skin, Haematolymphoid,
  Head and neck, Endocrine and neuroendocrine, Urinary and male genital, Paediatric,
  CNS, Thoracic, Female genital, Soft tissue and bone, Breast: as they come in the
  source). Open a system → its sections (e.g. "tumours of the oesophagus") → a
  collapsible tree: group → subgroup → entity → subtypes (up to 3 levels).
- Each entity line shows the **code exactly as in the book and the name**. The book
  uses ICD-O-4 codes (5 characters, e.g. `81400/3`, `8052F/0`) in Digestive and
  ICD-O-3 codes (4 digits, e.g. `8140/3`) elsewhere: both are shown as is. No
  conversion, no link to the ICD-O classifiers, no status. Markers † and * are kept
  as in the book. Lines without a code (group names, uncoded entities) are kept too.
- Expand / collapse per node, plus "expand all" / "collapse all" per section.
- No indentation at any level (user decision, 2026-12-01): headings, subgroups, entities
  and subtypes start at one left edge, codes in one column. Headings are told apart by a
  lilac bar and an arrow (they open and close); the tree structure stays in `who.json`.
- Sections of an opened system start closed (title only); opening one shows its tree fully
  expanded. A system with one section opens it at once (user decision, 2026-12-01).
- All text in the WHO tree is one colour (`ink`): no grey or lighter shades for
  subtypes, codes or headings.
- Source decisions (user, 2026-12-01):
  - Italic parts inside entity names (mostly gene symbols, e.g. `BCR::ABL1`) stay italic
    as in the book. Bold/italic of heading lines only tell the level and are not shown.
  - Service lines about the book's table layout are skipped (the build counts them):
    "Please note that the WHO classification of tumour types is more readily reflected
    in the table of contents…" and the legend "ICD-O-3.2 … ICD-O label (subtypes are
    indicated in grey text…)".
  - Paediatric: the first block (myeloid, lymphoid, Hodgkin, histiocytic…) has no
    section heading in the source; it is shown as section "Haematolymphoid tumours"
    (our label, marked as not from the source in `who.json`).
  - Where the source does not mark a heading's level (Eye and Skin: plain headings with
    no bold, italic or indentation), those headings are shown at one level, in file
    order, with the entities under the nearest heading. No guessing of nesting.
  - Indented, fully italic lines without a code (Eye "Benign lipomatous tumours",
    Haematolymphoid "Traditional subtypes:") are subgroups: the lines below them nest
    under them up to the next heading or blank line; one followed by subtypes belongs to
    the entity above it.

## TNM viewer
- Browse, like WHO, with a search over all sites (see "Search in WHO groups and TNM 9"): system (e.g. Head and Neck Tumours) → site (e.g. Oral Cavity
  and Mucosal Lip) → site page. The systems in the sidebar work as an accordion (user decision,
  2026-12-02): a click opens a system's site list and closes the one open before, a second
  click closes it; the page shown changes only when a site is picked. The open system
  has the TNM colour, the open site is dark. The sidebar scrolls on its own, without a scrollbar: the wheel over it moves the
  list, not the page; scrolling the page never pushes it up. Sites as in the book's contents, from "Head and Neck
  Tumours" to "Brain and Spinal Cord". Not included: Hodgkin and non-Hodgkin
  lymphomas (no TNM categories), Essential TNM, Paediatric tumours.
- A site page shows, in this order and as written in the book:
  1. **Anatomical Sites and Subsites** (with their ICD-O-4 codes as printed and the
     notes under this heading); omitted if the site has none. Closed by default: only the
     heading is shown, a click opens it (user decision, 2026-12-25).
  2. **pT – Primary Tumour**, **pN – Regional Lymph Nodes**, **pM – Distant
     Metastasis**: category label + definition, sub-categories nested (pN2 → pN2a…),
     multi-line definitions and "or" kept.
  3. The **notes** under each of these categories (footnotes, e.g. "Superficial
     erosion alone of bone…"), shown under the category list they belong to.
  4. The **lymph node requirement** text that the book puts under pN (e.g.
     "Histological examination of a selective neck dissection specimen should
     ordinarily include six or more lymph nodes…").
- Rules for p categories (user decision):
  - If the book has a separate pT / pN / pM list for the site, use it.
  - If the book says the p categories correspond to the c ones (e.g. "The pT
    categories correspond to the clinical cT categories"), take the c list and rename
    the category labels c → p (cT1 → pT1, cN2a → pN2a), also inside that block's
    notes. Only labels are renamed, never other words ("clinical extranodal extension"
    stays as written).
  - pM: if the site has its own pM list (e.g. Brain and Spinal Cord: pM1, pM1a–d),
    use it. Otherwise the general rule on page 8: **pM1** "Distant metastasis
    microscopically confirmed" with the note "pM0 and pMX are not valid categories".
    If the site's cM1 has sub-categories (cM1a, cM1b…), they are shown under pM1 as
    pM1a, pM1b… (page 8: "pM1 may be further specified in the same way as M1"), also
    where the book prints them without an indent (Ovary, Urinary Bladder, Adrenal Medulla).
    No pM0, no pMX.
    If the site's cM1 says what counts as distant metastasis ("Distant metastasis (including
    pelvic lymph node metastasis)": Vulva, Cervix Uteri, Endometrium, Uterine Sarcomas), that
    text is shown as printed on a second line of pM1, with its FIGO stage where the book prints
    one (user decision, 2026-12-25).
  - Notes the book prints after the clinical M list are kept too (user decision,
    2026-12-24): shown under pM as printed. Lung is the exception, because its notes
    explain marks in two lists: a–d are shown under pT, e–f under pM. Affected sites:
    Stomach, Lung, Carcinoma of Skin, Melanoma of Skin, Cervix Uteri, Prostate. A note
    printed under the pathological T heading itself (Breast) is shown under pT. The build
    never drops a note silently: a note that is not shown (e.g. one that belongs to a cN
    list replaced by a separate pN list) is named in the review list.
  - If the book says a category is not applicable (e.g. Brain: "Not applicable for
    brain and spinal cord tumours"), show that sentence as is.
  - Sites split into parts (e.g. Pharynx: Nasopharynx, Oropharynx HPV-associated,
    Oropharynx HPV-independent, Hypopharynx) show each part with its own categories;
    a block the book shares between parts ("Oropharynx – HPV Independent and
    Hypopharynx") is shown for each of those parts.
- **Errata** (user decision, 2026-12-24): the text is corrected by the official UICC errata
  for the 9th edition (latest used: 21 August 2026; copied to `sources/`). Only corrections
  that touch text shown on the site are applied. Category labels are renamed c → p as in the
  book, but a c label written inside a corrected sentence stays (GIST "could be considered cN0
  instead of NX or pNX"; Lung "cTis (AIS)" next to "pTis (AIS)"): renaming it would change the
  meaning. Words crossed out in the errata (Thyroid pT4a "capsule") are removed. No mark on the
  page says that a text was corrected.
- Extra columns the book prints in a category table (e.g. Brain: "Modified Chang
  stages") are kept as a column.
- User decision, 2026-12-25 (after the check of all records against the book):
  - Melanoma of Uvea: the sentence before the ciliary body and choroid list, and **Figure 1**
    (tumour size categories 1–4 by thickness and diameter) as a table. Numbers and shading are
    read from the figure in the PDF; a cell the book leaves without a number is only shaded.
  - Urinary Bladder: the text about the suffixes (m) and (is) stands at the top of pT.
  - Larynx: the brackets of the subsites list are shown over all the rows they join.
  - Retinoblastoma: **Heritable Trait Classification (H)** with its text and note, after pM.
  - A text of a clinical list that is not shown is named in the review list, like the notes.
- Testis: the **S – Serum Tumour Markers** block of its pTNM section is shown after pM,
  as printed (user decision, 2026-12-02).
- Breast: the **Post-treatment yp Classification** text of its pathological section is
  shown as printed at the end of the pN block (user decision, 2026-12-02).
- The approved look of a site page is the "TNM 9" screen of the design artifact (see "Design").
- Not shown: stage tables, prognostic factor grids, rules for classification,
  clinical (c) categories as such, figures (except Figure 1 of Melanoma of Uvea), the "changes" bars.
- The buttons to pT, pN, pM stand in the title band, which stays visible while scrolling; the
  name of the site is the heading above its text (user decision, 2026-12-25). On a site with parts, the buttons to the
  parts are one line above the text (without the code in brackets, which the part's heading
  has). They never wrap to a second line; a line that is too long scrolls sideways.
- One text colour, as in the WHO viewer.

## Tools (user decision, 2026-12-02)
- Header tab **TOOLS** (fifth tab, also a home tile): the calculators of the user's
  own project MORPHEOS ("Інструменти", `~/projects/MORPHEOS/apps/web/src/tools/`,
  commit 5c275bb), ported to this site. All 34 tools, in MORPHEOS order:
  - Базові утиліти: Профіль мікроскопа; Поля зору ↔ мм²; Лічильник клітин і Ki-67.
  - Оцінка ІГХ: PD-L1; ER / PR; HER2; H-score; MMR / MSI; p53 / p16; Молекулярна
    класифікація ендометрія; TILs молочної залози.
  - Градація пухлин: Ноттінгемська градація; NPI; Van Nuys (VNPI); Gleason / ISUP;
    FNCLCC; IASLC; WHO/ISUP нирки; Фолікулярна лімфома.
  - Прогноз і стадіювання: Ризик GIST; Меланома; Брунькування пухлини; Малігнізовані
    поліпи.
  - Відповідь на терапію: RCB; Miller-Payne; TRG; CRS (Böhm).
  - Ненеопластична патологія: Сіднейська система, OLGA / OLGIM; Marsh-Oberhuber;
    Еозинофільний езофагіт; Печінка; Виразковий коліт; Нефропатологія; Кістковий мозок.
- **Own tools, not in MORPHEOS** (user decision, 2026-12-04: "ті що мають високу цінність.
  реалізовуй"): Кора наднирника (Weiss, modified Weiss, Lin–Weiss–Bisceglia, Wieneke,
  reticulin, Helsinki), Філоїдна пухлина, Гладком'язова пухлина матки, Менінгіома in
  "Градація пухлин" after "Фолікулярна лімфома"; Лімфовузли при раку молочної залози in
  "Прогноз і стадіювання" after "Малігнізовані поліпи". Rules, wording and sources:
  `docs/plans/step-14-own-tools.md` (source of truth); the user checks the tools against
  their books in Chrome. No pN category (the TNM tab covers it).
- **Language: Ukrainian, as in MORPHEOS** (user decision): tool names, fields, results,
  wording to copy and manuals are taken over unchanged. The rest of the site stays
  English.
- Behaviour as in MORPHEOS: the tab's first screen lists the categories with tool cards
  (name + short description); a search box filters the cards by name, description and
  category. A tool screen shows the tool, a "?" button that opens its manual (purpose,
  scope, methodology, how to use, limitations, sources) and the line that it is a
  reference aid that does not replace professional judgement. Entered values are kept
  in this browser only (localStorage) and survive a reload; the result wording is copied
  with a "Скопіювати" button. The module is independent: it reads nothing from the
  other tabs and sends nothing anywhere. URL: `#tools`, `#tools/<tool id>`.
- **Обране (favourites)** (user decision, 2026-12-04): a star button on every tool card and
  on the tool screen adds the tool to "Обране" or removes it. Favourite tools are shown as
  tiles in an "Обране" section at the top of the tools home, above the categories, in the
  order they were added; they also stay in their own category. The search filters the
  favourites too. Kept in this browser (localStorage), like the tool values.
- Same formulas, thresholds, categories and wording as MORPHEOS (it is the source of
  truth; nothing is re-derived). Plain JS, no React: calculations as pure functions,
  tools described by data (fields, calculation, manual) rendered by one shared engine,
  like MORPHEOS's `ScoreTool`; the few custom tools (microscope, fields ↔ mm², counter,
  PD-L1, HER2, Gleason...) get their own small renderers.
- Look: see "Design" (cards, fields, buttons, the manual as a dialog window), works at
  390 / 820 / 1440px like the rest of the site.

## Data
- TNM source: `tnm 9th.pdf` (UICC 9th edition, Wiley 2025; copied to `sources/`).
  The text extracts cleanly but is laid out for print: page headers/footers, side
  tabs ("Head & Neck"), soft hyphens, footnote numbers on their own lines, figure
  labels. The build extracts each site by the page ranges of the contents, removes
  that print furniture, and splits it into the blocks above. Where a site's layout
  cannot be split by rules, a small hand-written per-site mapping in the repo
  (`pathguide/tnm_overrides.*`) says which text block is which; text itself is never
  typed by hand. The build fails if a category line of a used block is left
  unplaced, and writes a review list (per site: what was taken, what was renamed).
  Output: `site/data/tnm.json`.
- TNM errata: a small table in the repo lists each correction (site, place, "currently" text,
  "correction" text, errata page). The build fails if the "currently" text is not found in the
  book exactly once at that place, or if the "correction" text is not in the errata PDF: so
  no wording can come from anywhere but the two UICC documents. Every item of the errata PDF
  must be in the table, as applied or not shown (with the reason); the review list names them all.
  One exception: for Salivary Glands pT3 the errata quotes a "currently" text that the book PDF
  does not have; the build checks the book's own wording and the quoted one, each in its document.
- WHO source: `WHO group.docx` (copied to `sources/`). It has no Word styles: the
  hierarchy comes from the section headings, bold/italic and indentation (which differs
  per chapter). The build writes `site/data/who.json` and must place **every**
  non-empty paragraph; the build fails if any line is left unplaced. Text and codes
  are kept exactly (only surrounding whitespace trimmed).
- ICD-O source: `ICD-O-4.xlsx` (IARC, 16 July 2026), sheets Morphology and Topography.
  Copied to `sources/ICD-O-4.xlsx`. Annexes are not used.
- Build: a script reads the xlsx and writes `site/data/morphology.json` and
  `site/data/topography.json`: groups (in file order) and codes, each code with its
  terms in file order (`level`, `text`, and for list items their parent).
  Text is kept exactly as in the file (only surrounding whitespace trimmed).
- Expected counts (current file): morphology 2390 codes, 2389 Preferred, 2109 Synonym,
  222 Related, 59 headings; topography 337 codes, 337 Preferred, 153 Synonym,
  629 Related, 18 Related list, 145 Bullet, 79 headings.
- Translations: not in v1. The term record leaves room for an optional `uk` field;
  the UI shows only English now.
- Updates: the user asks Claude to update; Claude replaces the source file in `sources/`,
  runs the build, and shows the change report before committing.
- Change report: every build ends with the differences between the new data and the
  `site/data/*.json` that was there before, for all four files: lines added (`+`), removed
  (`-`), changed (`~`, old → new) and moved, under their code (ICD-O), section (WHO) or
  site and block (TNM). "no changes" is printed only when the data is identical.
- Sensitive data: none (no patient data anywhere).
- Copyright: IARC, WHO and UICC/Wiley content. `sources/` is never committed. The repo holds the generated
  JSON. User decision (2026-12-04, replaces "private repo, site never public"): public
  GitHub repo and a public GitHub Pages site; legal basis cited by the user: order of the
  Ministry of Health of Ukraine No. 473 of 07.04.2026. See `docs/plans/step-17-github-pages.md`.

## Design
- **Own design** (user decision, 2026-12-24; replaces the Pixel GBA design system, the Free
  Pixel font and the 16-bit start screen). Aim: a modern, high-quality product look, without
  the usual dull medical colours.
- **Approved look**: design artifact https://claude.ai/artifact/4bPngqRf1kcvmy9aMFCCQG
  (screens: home, Morphology, Topography, WHO groups, TNM 9, one calculator; home, Morphology
  and the calculator on a phone; sample data). Build the real pages to match it. Where the
  artifact and this file differ on content or behaviour, this file wins.
- **One colour per reference book**: a full-width band at the top of its pages (header,
  title, search box), its home tile, and the light tint for selected and matched items.

  | Book | Colour | Tint |
  |---|---|---|
  | Morphology | `#FF9DB8` | `#FFE3EB` |
  | Topography | `#FFB440` | `#FFE9C7` |
  | WHO groups | `#B9A6FF` | `#E9E3FF` |
  | TNM 9 | `#D2EC57` | `#EFF8C8` |
  | Tools | `#8CCEFF` | `#DDF0FF` |

  Common: page `#FFFFFF`, text and dark controls `#1A1220` (`ink`), service text `#655B6B`,
  lines `#E6E0E8`. Reference text is always `ink`, on white or on a tint.
- **Fonts**: Onest (400, 500, 600) for all text, JetBrains Mono (500, 700) for codes and
  category labels (digits of equal width, zero told apart from O). Both are kept in
  `site/fonts/`, not loaded from another site; their licences are checked and stored next to them.
- **Shapes**: flat colour, large radii, pill buttons and tabs, thin lines between rows. No
  gradients, no shadows. An accordion has an arrow that turns when it is open.
- **One header**: the header and the title band have the same height and place on every page
  from 720px up, Tools included, so nothing jumps between pages (user decision, 2026-12-25).
- **Home page**: header with tabs and five tiles, one per book, that together fill the window:
  all five are visible without scrolling (user decision, 2026-12-25). A tile has only the name and the drawing: no counts of codes, systems, sites or
  calculators (user decision, 2026-12-24). Drawings are original flat SVG: glands
  (Morphology), stomach with C16 codes (Topography), a tree (WHO), depth of invasion pT1–pT4
  (TNM), a microscope field with a scale (Tools). They are decoration, not reference data.
- **Calculator screen**: one window without page scroll on a desktop (user decision,
  2026-12-25): every tool fits 1478 × 647-703 (the user's window) with its fields filled in; in a
  lower or narrower window only the area under the title scrolls. Controls there are 28-44px
  high with a mouse, 44px on a touch screen. Fields on the left, the result on the right in a dark panel (below
  the fields on a phone): the main result large, then the wording and "Скопіювати".
- Plain CSS in the repo, no React, no CSS framework. Day (light) theme only.
- The user's earlier HTML prototype is the reference for behaviour (search feel, Ctrl+K,
  highlight, "show more"), not for the look.
- UI language: English (Tools: Ukrainian, see "Tools").
- **Desktop, tablet and phone** (one responsive layout, no separate app):
  - desktop ≥1024px: content up to 1440px wide including side margins; header = title left, tabs right;
    WHO and TNM system lists as a sticky sidebar, folded by default;
  - tablet 600–1023px: same structure, narrower sidebar (≈220px), tabs may wrap
    under the title;
  - phone <600px: compact header, the tabs wrap under the title, all five visible;
    code above the term in cards; WHO systems as a horizontal swipe strip above the
    section; "expand / collapse all" buttons full width.
  - All sizes: search bar stays visible while scrolling (sticky); touch targets
    ≥44px (calculators with a mouse: see "Calculator screen"); no sideways page scroll at 360px; hover effects only on devices with a
    mouse; input text ≥16px (no auto-zoom on iPhone);
    text contrast at least 4.5:1; no motion when the system asks for reduced motion.

## Out of scope (v1)
- Annexes / comparison with ICD-O-3.2; change statuses.
- Ukrainian translations (room left in the data only).
- Copy buttons (except the Tools result wording), dark theme switch, notes/excludes/see
  also, behaviour badges, obs marks.
- TNM: stage tables and calculator, prognostic grids, TNM 8, lymphoma staging,
  Essential TNM, paediatric staging.
- MCP server. Links between WHO and ICD-O;
  comparison between WHO book editions.

## Stack and architecture
- **Data build: Python 3.13** with `uv`, `openpyxl` (reads xlsx), the standard
  library for the docx (it is a zip of XML; no extra package), `pdfplumber` (reads the
  TNM PDF text with positions, needed for indentation of sub-categories), `pytest`.
- **Site: static HTML + CSS + plain JavaScript**, no framework and no front-end build
  step. Served locally with `python -m http.server`. No offline app / service worker
  (built in step 15, removed by user decision 2026-12-04).
- **UI tests: `pytest-playwright`** (headless Chromium) so all tests run with one command.
- Layout: `pathguide/` (build script) → `site/data/*.json` → `site/` (one shared
  classifier page script used by both references; each reference is a small config:
  data file, code normaliser, title). A new reference book = new data file + config +
  tab in the header.
- Why: ~6k rows fit easily in the browser, so search runs on the device, which also
  needs no server. Hosting: GitHub Pages from the public repo `Ukima28/path-guide`
  (user decision 2026-12-04), deployed by `.github/workflows/pages.yml`.
  Python is used only where it is best (reading Excel reliably).
- Rejected: a server (FastAPI) and database: nothing to compute on a server.
  React/Vite: a build step and many dependencies for two list pages. MCP: not asked
  for in v1. Embedding data inside one HTML file (as in `index.html`): harder to update
  and test; separate JSON files are reviewable in git.

## How we know it works
- **Accuracy first:** automated tests prove that every term row of both sheets appears
  in the JSON exactly once, with identical text, under the right code, in file order;
  counts match the expected numbers above; nothing invented.
- Browser tests: the search examples above return the right codes; the accordion shows
  exactly the file's terms for sample codes (80000/3, 80230/3, C44.3, C00.5).
- The user compares a printed list of 30 random codes with the xlsx and finds no
  difference.
- WHO: the build places every docx line (zero unplaced); tests check sample sections
  (e.g. Digestive → stomach, Female genital → ovary) against the docx line by line;
  the user checks 3-5 sections of their choice against the book.
- TNM: tests compare 5 sites line by line with the book (Oral Cavity and Mucosal Lip,
  Pharynx, Stomach, Breast, Brain and Spinal Cord); every site in the contents is
  present; no site has a pM0 or pMX; every renamed block is listed in the review
  list. The user checks every site page against the book before the TNM step is done.
- Tools: MORPHEOS's calculation tests are ported and pass; each of the 34 MORPHEOS tools has a
  browser test with one worked example whose result matches MORPHEOS for the same input;
  the user checks a few tools of their choice side by side with MORPHEOS.
- Every page works at 390px (phone), 820px (tablet) and 1440px (desktop): Playwright
  tests check there is no sideways scroll and the main controls are visible.
