# Step 10 plan: TNM all sites (Digestive … Brain and Spinal Cord)

Goal (PLAN.md step 10): the rest of the book into `site/data/tnm.json`, same rules as step 9.
Survey: the step-9 import run over pages 59–226 (13 systems, 55 sites). 47 sites already go
through by the existing rules; the rest need the changes below.

## What the survey found

### Already handled by general rules (small code changes)
- Heading variants: "TNM Clinical Classification", "pTM Pathological Classification",
  "cT – Primary Tumour", "cN – Regional Lymph Nodes", "M – Metastasis", "Anatomical
  Subsites / Sites / Site" (done in the survey, Head and Neck output unchanged).
- Systems with no sites in the contents (Breast Tumours, Adrenal Cortex, Adrenal Medulla
  and Extra-Adrenal Paraganglia Tumours, Brain and Spinal Cord) are one site each.
- Labels: `cTa`, `M1c1`/`M1c2` (Lung), `cT1a1`, `cT2a2` (Cervix) — up to 3 levels of
  nesting (step 9 had 2).
- The copyright footer on the first page of a system (7pt "TNM Classification of
  Malignant Tumours, Ninth Edition…") is dropped like the running heads.
- Figure captions ("Figure 1 The five vertebral segments…", Bone, Pleura, Uvea) are not
  sub-headings: skipped like other figure text.
- "The pT category corresponds to the T category." (singular, Merkel) and "For pM
  categories, see page 8." (Melanoma of Conjunctiva) are the same rules as before.

### T sub-lists (like Larynx in step 9)
Bone (Appendicular Skeleton…, Spine, Pelvis), Soft Tissues (4 locations), Urethra
(male and female; prostatic urethra), Melanoma of Uvea (Iris; Ciliary Body and Choroid).

### Sites split into parts (override map, like Pharynx)
- Well-Differentiated Neuroendocrine Tumours of the GI Tract: 6 parts, each with its own
  clinical and pathological sections (Stomach; Duodenal/Ampullary; Jejunum/Ileum;
  Appendix; Colon and Rectum; Pancreas).
- Uterine Sarcomas: Leiomyosarcoma, Endometrial stromal sarcoma / Adenosarcoma.

### Tables with an extra column (SPEC: "kept as a column")
FIGO stage next to the TNM category: Vulva, Vagina, Cervix Uteri, Uterus – Endometrium,
Uterine Sarcomas, Ovary/Fallopian Tube/Peritoneum, Gestational Trophoblastic Neoplasms.
Modified Chang stages: Brain and Spinal Cord (pM). The column header is shown as printed
(e.g. "TNM categories | FIGO stage | Definition"); renamed blocks rename only the TNM
column (FIGO stages stay as printed).

### The site's own pM list (SPEC: used instead of page 8)
Melanoma of Skin, Testis, Melanoma of Conjunctiva (+ "For pM categories, see page 8."),
Retinoblastoma ("pM – Metastasis"), Breast, Brain and Spinal Cord (with Chang column).

### Text in the Pathological section that is not a category (shown as written, at the top
### of the block it talks about — your step-9 decision 2)
- Breast: two "The pathological classification requires…" paragraphs → pT and pN.
- Prostate: "However, there is no pT1 category…" → pT.
- Penis: "The pN categories are based on…" → pN.
- Brain and Spinal Cord: "Not applicable for brain and spinal cord tumours." for pT and pN
  (SPEC rule).
- Retinoblastoma: the pathological section uses headings "T – Primary Tumour",
  "N – Regional Lymph Nodes" without "p"; its lists are taken as printed.

### Not shown (SPEC: p categories only)
Stage tables, prognostic grids, histopathological grading (G, Prostate Grade Group table),
regional node tables, "y" classification — unless you decide otherwise (questions 1–2).

## Approach
1. Parser changes above; overrides (`tnm_overrides.py`): PARTS for NET GI and Uterine
   Sarcomas; nothing else expected. No text typed by hand.
2. Data: rows get `l` 0–3 and optional `x` (extra column); a block gets `cols` (the
   printed column header) when it has one.
3. Viewer: 3 nesting levels; blocks with `cols` show a header row and the extra column
   (on phones the extra column sits under the label, as in the preview).
4. Build fails on any unplaced Pathological-section line (as now).
5. Tests (first): every site of the contents present (up to Brain and Spinal Cord);
   Stomach, Breast, Brain and Spinal Cord row by row against the book (pdfium);
   Cervix FIGO column; NET GI 6 parts; no pM0/pMX; every text found in the book; page
   test for Brain (Chang column) and Cervix (3 levels) at 390/820/1440.
6. Then you check the sites against the book, system by system (several sittings).

## Decisions (user, 2026-12-02)
1. Testis S – Serum Tumour Markers: shown as a block after pM, as printed.
2. Breast Post-treatment yp Classification: shown as printed at the end of the pN block.
3. Two parts: (a) Digestive, Lung/Pleura/Thymus, Bone/Soft tissue/GIST, Skin, Breast;
   (b) Gynaecological, Urological, Adrenal, Ophthalmic, Brain. The user checks (a)
   while (b) is built.

## Progress
- (a) built and committed: 6 systems, 35 sites, 45 parts, 0 unplaced lines. Checked by the user against the book (2026-12-04): no differences.
- (b) built: 12 systems, 58 sites, 69 parts, 0 unplaced lines. Checked by the user against the book (2026-12-04): no differences. Tables with FIGO / Chang
  columns, Testis S block, Uterine Sarcomas parts, Brain "Not applicable". As printed and
  worth a look: Retinoblastoma's pM list starts with cM0; Lacrimal cT2c printed at level 0;
  Gestational Trophoblastic pT table holds the M1a/M1b rows (FIGO III/IV).
