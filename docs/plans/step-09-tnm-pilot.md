# Step 9 plan: TNM pilot (Head and Neck Tumours, 9 sites)

Goal (PLAN.md step 9): `sources/tnm 9th.pdf` → `site/data/tnm.json` for the 9 Head and
Neck sites + a TNM viewer tab. Look = preview artifact, TNM 9 tab (SPEC "Design").

## Facts found in the PDF
- 274 pages; PDF page = book page + 22. Head and Neck = book pages 17–58
  (contents: Oral Cavity 18, Pharynx 23, Larynx 34, Nasal Cavity 39, Unknown Primary 43,
  Melanoma UADT 48, Salivary 50, Thyroid 53, Parathyroid 57).
- Print furniture to drop: running heads ("18 Head and Neck Tumours", "Oral Cavity and
  Mucosal Lip 19"), side tab "Head & Neck", Wiley copyright footer, figures and their
  captions, stage tables, prognostic grids.
- Text quirks: soft hyphens after real hyphens ("ICD-­O-­4" → "ICD-O-4"); words broken
  at line end ("dimen-/sion" → "dimension"; the approved preview already joins them);
  footnote marks printed as small digits ("invasion 1,2" → `<sup>1,2</sup>`).
- Sub-categories (pN2a under pN2) are recognised by indentation (x position), so the
  build reads the PDF with `pdfplumber` (already chosen in SPEC "Stack").
- Layouts seen in the 9 sites:
  1. Separate pN list + "pT correspond to cT" (Oral Cavity, Larynx, Salivary).
  2. "pT and pN correspond to cT and cN" (Melanoma UADT, Thyroid, Parathyroid).
  3. Parts inside one site (Pharynx: Nasopharynx, Oropharynx HPV-associated,
     Oropharynx HPV-independent, Hypopharynx; Larynx: Supraglottis/Glottis/Subglottis
     for T only; Nasal Cavity: Maxillary Sinus / Nasal Cavity and Ethmoid Sinus).
  4. Shared block "Oropharynx – HPV Independent and Hypopharynx" (shown under both).
  5. cM1 with sub-categories (Nasopharynx M1a/M1b) → pM1a/pM1b under pM1 (SPEC rule).
  6. Cross-references to another site: Unknown Primary says "See HPV-Associated
     Oropharynx pN (page 28)" and "The pN categories correspond to the nasopharynx cN
     categories, except that …" (see question 1).
  7. Extra sentences after "correspond" ("Extranodal extension however is defined
     pathologically …") and pN0 lymph node requirement sentences.

## Approach
1. `pdfplumber` added as a project dependency (needs your OK: `uv add pdfplumber`).
2. `pathguide/tnm.py`:
   - read pages of each site by the contents' page ranges, keep text lines with x
     position and font size; drop print furniture by rules (running heads, side tab,
     footer, small-size digits → `<sup>`), remove soft hyphens, join line-end breaks;
   - split into blocks by the book's headings: Anatomical Sites and Subsites, Clinical
     TNM (cT/cN/cM), Pathological TNM (pT/pN/pM, "correspond" sentences, requirement
     text), Notes; stop at Stage / Prognostic Factors;
   - build p blocks by the SPEC rules: separate p list wins; "correspond" → copy the c
     list and rename labels only (cT1 → pT1, also in that block's notes); pM = pM1
     from page 8 + note "pM0 and pMX are not valid categories" (+ pM1a… if cM1 has
     sub-categories); never pM0/pMX;
   - category row = label + definition, level (0/1) by indentation, "or" kept as its
     own line, multi-line definitions joined into one paragraph;
   - fail the build on any unplaced category line; write a review list
     (`build/tnm_review.txt`, not committed): per site what was taken and what renamed.
3. `pathguide/tnm_overrides.py`: small per-site map only where rules cannot split the
   layout (e.g. Pharynx parts, shared Oropharynx/Hypopharynx block, Unknown Primary
   references). Maps say which block is which; no text typed by hand.
4. `uv run pathguide build` also writes `site/data/tnm.json`
   (systems → sites → parts → blocks, the preview artifact's shape).
5. Site: "TNM 9" tab enabled; viewer like the WHO one: systems sidebar (swipe strip
   on phone) → sites list → site page with blocks as in the preview (grid label +
   definition, nested level, dashed Notes box, intro text for requirement sentences).
   Shared page script style as WHO viewer, no framework.
6. Tests (written first):
   - `tests/test_tnm.py`: Oral Cavity and Mucosal Lip and Pharynx (all 4 parts) line by
     line against the book text taken from the PDF; pT labels renamed from cT, pN taken
     as is, pM = pM1 only; no "pM0"/"pMX" labels anywhere; 9 sites present in contents
     order; 0 unplaced lines.
   - `tests/test_tnm_page.py` (Playwright, 390/820/1440): Head and Neck → Oral Cavity
     shows pT4a with its two "or" parts, pN2 → pN2a nested, pM1 only; no sideways scroll.
7. Check in Chrome; then you compare the 9 pages with the book. Mark step 9 `[x]`,
   commit.

## Open questions (your decision)
1. Unknown Primary refers to other sites ("See HPV-Associated Oropharynx pN (page 28)";
   "pN correspond to the nasopharynx cN categories, except that …"). Show
   (a) the sentence as written + the referenced list (renamed to p), or
   (b) only the sentence as written?  Recommended: (a).
2. Sentences in the Pathological section that are not categories ("Extranodal extension
   however is defined pathologically …", "As treatment for the primary is invariably
   non-surgical pT category is rarely appropriate", "If the lymph nodes are negative …
   classify as pN0"): show them as text at the top of the block they talk about?
   Recommended: yes, as written.
3. Larynx has three T lists (Supraglottis / Glottis / Subglottis) but one N list:
   show pT as three sub-headed lists inside one pT block, pN once?  Recommended: yes.

## Size
Large step: one new module (~500 lines), overrides, one page script, two test files.
If the rules need more than a few overrides per site, I stop and tell you.
