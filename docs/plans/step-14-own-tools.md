# Step 14: own tools (not in MORPHEOS)

User decision (2026-12-04): after the overview of missing tools, "давай ті що мають високу
цінність. реалізовуй". The liver tools draft (`step-14-liver-tools.md`) was cancelled before.

Code: `site/js/tools/defs-own.js` (Def format of the step-12 engine). The rules below are what
the code implements; the Ukrainian wording (fields, results, manuals) is in that file and is
checked by the user in Chrome against their books.

## How each source was checked

| Tool | Source | Checked |
|---|---|---|
| Кора наднирника | Mete O, Erickson LA, Juhlin CC, et al. Overview of the 2022 WHO Classification of Adrenal Cortical Tumors. Endocr Pathol. 2022;33(1):155–196. doi:10.1007/s12022-022-09710-8 | Read: full text, Tables 1–6 and the mitotic-grade section |
| Гладком'язова пухлина матки | ICCR, Uterine malignant and potentially malignant mesenchymal tumours, "Histological tumour type" (follows WHO Female Genital Tumours, 5th ed., 2020) | Read: full text of the ICCR note |
| Менінгіома | Yarabarla V et al. Front Oncol. 2023;13:1137849, Table 1 (CNS WHO 2021 criteria); cIMPACT-NOW update 8 (Neuro Oncol 2025) | Secondary: review table; rhabdoid/papillary from the cIMPACT-NOW summary. Check against the WHO CNS book |
| Філоїдна пухлина | WHO Breast Tumours, 5th ed., 2019 and its corrigendum | Secondary: mitoses (< 2.5 and ≥ 5 per mm²) from the IARC corrigendum; "all five features" rule from a 2025 Histopathology review; the other cells of the table from memory. **Check against the WHO breast book** |
| Лімфовузли (молочна залоза) | AJCC 8th ed. Breast; UICC TNM; ICCR lymph node notes | Secondary: Pathology Outlines and an AJCC slide deck agree on 0.2 mm / 200 cells / 2 mm |

## Rules

### Кора наднирника (`adrenal`)
System switch: Weiss, modified Weiss, Lin–Weiss–Bisceglia, Wieneke, reticulin, Helsinki.
Mitoses are entered per 10 mm² (Wieneke: per 4 mm²); the criterion is "> 5" (Wieneke "> 15").
- Weiss: 9 features × 1 (high nuclear grade Fuhrman III–IV; mitoses > 5/10 mm²; atypical
  mitoses; necrosis; diffuse architecture > 30 %; clear cells ≤ 25 %; capsular, venous,
  sinusoidal invasion). ≥ 3 → carcinoma.
- Modified Weiss: mitoses 2, clear cells ≤ 25 % 2, atypical mitoses 1, necrosis 1, capsular
  invasion 1. ≥ 3 → carcinoma.
- Lin–Weiss–Bisceglia (> 90 % oncocytic): major = mitoses > 5, atypical mitoses, venous
  invasion; minor = > 10 cm and/or > 200 g, necrosis, capsular, sinusoidal invasion. Any
  major → oncocytic carcinoma; only minor → uncertain malignant potential; none → adenoma.
- Wieneke (children): 9 features × 1 (> 400 g; > 10.5 cm; periadrenal / adjacent organ
  extension; vena cava invasion; vascular invasion; capsular invasion; necrosis; mitoses
  > 15/4 mm²; atypical mitoses). ≤ 2 benign, 3 uncertain, ≥ 4 malignant.
- Reticulin: altered framework + one of mitoses > 5, necrosis, vascular invasion → carcinoma.
- Helsinki: 3 × (mitoses > 5) + 5 × necrosis + Ki-67 %. > 8.5 carcinoma; > 17 adverse prognosis.
- Mitotic grade of an adult carcinoma (WHO 2022): low ≤ 20, high > 20 per 10 mm²
  (not for Wieneke).

### Філоїдна пухлина (`phyllodes`)
Five features, each at the benign (0) / borderline (1) / malignant (2) level: border
(чітка / чітка, місцями інфільтративна / інфільтративна), stromal cellularity
(незначна / помірна / виражена й дифузна), stromal atypia (відсутня чи незначна / помірна /
виражена), mitoses per mm² (< 2.5 / 2.5–< 5 / ≥ 5), stromal overgrowth
(немає / дуже вогнищеве / є). Malignant = all five at level 2, or malignant heterologous
elements. Benign = all at level 0. Otherwise borderline.

### Гладком'язова пухлина матки (`uterine-smt`), spindle cell only
Inputs: nuclear atypia (немає / вогнищева чи мультифокальна / дифузна легка / дифузна помірна
чи виражена), mitoses per 2 mm² (≈ 10 HPF of 0.55 mm), necrosis (немає / некроз пухлинних
клітин / некроз неясного типу).
- Leiomyosarcoma: ≥ 2 of {diffuse moderate–severe atypia, mitoses ≥ 10, tumour cell necrosis}.
- STUMP: any atypia + 5–9 mitoses + no necrosis; or no atypia + tumour cell necrosis or
  necrosis of uncertain type; or no atypia, no necrosis, ≥ 15 mitoses.
- No criteria of STUMP / leiomyosarcoma: no necrosis and (no atypia with < 15 mitoses, or
  atypia with < 5 mitoses).
- Anything else: "поєднання не описане критеріями ICCR — оцініть за ВООЗ".
Epithelioid and myxoid criteria are in the manual only.

### Менінгіома (`meningioma`)
Mitoses per 1.6 mm² (10 HPF of 0.16 mm²).
- Grade 3: ≥ 20 mitoses; frank anaplasia; TERT promoter mutation; CDKN2A/B homozygous deletion.
- Grade 2: 4–19 mitoses; unequivocal brain invasion; chordoid or clear cell subtype; ≥ 3 of 5
  (increased cellularity, small cells with high N:C, prominent nucleoli, sheeting,
  spontaneous necrosis).
- Otherwise grade 1. Rhabdoid / papillary morphology alone does not set grade 3 (manual note).

### Лімфовузли при раку молочної залози (`breast-ln`)
Largest contiguous deposit (mm) and "> 200 cells in one section": > 2 mm macrometastasis;
> 0.2 mm or > 200 cells micrometastasis; otherwise (> 0) isolated tumour cells. Optional
node counts go into the wording. No pN.

## Tests
- `tests/js/own.test.mjs`: every threshold below / at / above (13 tests).
- `tests/test_tools_page.py`: one worked example per tool, card order (39 cards), manuals,
  no sideways scroll.

## Progress
- Built and tested (2026-12-04). Checked by the user against the books (2026-12-04): no differences.
