"""Per-site maps for TNM layouts the rules cannot split on their own (SPEC "Data").

They only say which printed block is which. No TNM text is typed here: every key below is a
heading or part name exactly as printed, used to find blocks in the PDF.
"""

# Systems of the book used so far (contents order). Step 10 adds the rest.
SYSTEMS = [
    "Head and Neck Tumours",
    "Digestive System Tumours",
    "Lung, Pleural and Thymic Tumours",
    "Tumours of Bone and Soft Tissues",
    "Skin Tumours",
    "Breast Tumours",
    "Gynaecological Tumours",
    "Urological Tumours",
    "Adrenal Cortex",
    "Adrenal Medulla and Extra-Adrenal Paraganglia Tumours",
    "Ophthalmic Tumours",
    "Brain and Spinal Cord",
]

# Sites split into parts: a sub-heading printed in the Clinical / Pathological sections ->
# the part(s) its blocks belong to. A heading naming two parts ("Oropharynx – HPV Independent
# and Hypopharynx") is a block the book shares between them.
PARTS: dict[str, dict[str, list[str]]] = {
    "Pharynx": {
        "Nasopharynx (C11)": ["Nasopharynx (C11)"],
        "Oropharynx – HPV Associated": ["Oropharynx – HPV Associated"],
        "Oropharynx – HPV Independent": ["Oropharynx – HPV Independent"],
        "Hypopharynx": ["Hypopharynx"],
        "Oropharynx – HPV Independent and Hypopharynx": [
            "Oropharynx – HPV Independent",
            "Hypopharynx",
        ],
    },
    "Well-Differentiated Neuroendocrine Tumours of the Gastrointestinal Tract": {
        h: [h]
        for h in (
            "Stomach (C16)",
            "Duodenal/Ampullary Tumours (C17.0, C24.1)",
            "Jejunum/Ileum (C17.1-2, C17.8-9)",
            "Appendix (C18.1)",
            "Colon and Rectum (C18-C20 excluding C18.1)",
            "Pancreas (C25)",
        )
    },
    "Uterine Sarcomas": {
        "Leiomyosarcoma, Endometrial stromal sarcoma": [
            "Leiomyosarcoma, Endometrial stromal sarcoma"
        ],
        "Adenosarcoma": ["Adenosarcoma"],
    },
    "Unknown Primary – Cervical Nodes": {
        "EBV Negative and HPV Independent or Unknown": [
            "EBV Negative and HPV Independent or Unknown"
        ],
        "HPV Associated": ["HPV Associated"],
        "EBV Positive": ["EBV Positive"],
    },
}

# Categories the book gives by pointing to another site (user decision: show the sentence as
# printed + the list it points to). (site, part, category) -> (site, part) whose p list is used.
REFERENCES: dict[tuple[str, str, str], tuple[str, str]] = {
    # "See HPV-Associated Oropharynx pN (page 28)"
    ("Unknown Primary – Cervical Nodes", "HPV Associated", "N"): (
        "Pharynx",
        "Oropharynx – HPV Associated",
    ),
    # "The pN categories correspond to the nasopharynx cN categories, except that ..."
    ("Unknown Primary – Cervical Nodes", "EBV Positive", "N"): ("Pharynx", "Nasopharynx (C11)"),
}

# Anatomical sites printed in two columns (Larynx: a bracket label right of the subsites):
# words further right than this, after a wide gap, are the second column.
SECOND_COLUMN_X = 240

# Text blocks under their own heading inside a Pathological section, shown at the end of the
# pN block as printed (user decision, step 10): site -> heading.
YP_HEADINGS = {"Breast Tumours": "Post-treatment yp Classification:"}

# Note paragraphs printed in body size after a page break: site -> starts of those
# paragraphs (they stay notes of the block above).
NOTE_CONTINUES = {"Breast Tumours": ("Not clinically detected is defined",)}

# Notes the book prints after the clinical M list are shown under pM (user decision, step 18).
# Site -> marks of those notes that explain marks in the T list instead: shown under pT.
M_NOTES_OF_T = {"Lung": ("a", "b", "c", "d")}

# Lists printed after the parts' own lists that belong to every part: site -> the first
# category (N: from "N – Regional Lymph Nodes" on, all parts share the lists).
SHARED_FROM = {"Uterine Sarcomas": "N"}

# User decision, step 22: texts of a clinical list shown at their place in the p list
# (site -> starts of the texts); any other text of a clinical list is named in the review list.
CLINICAL_TEXTS = {
    "Urinary Bladder": ("The suffix (m) should be added",),
    "Melanoma of Uvea": ("Primary ciliary body and choroidal melanomas are classified",),
}

# Step 22: sites whose cM1 says what counts as distant metastasis: shown under pM1.
M1_TEXTS = ("Vulva", "Cervix Uteri", "Uterus – Endometrium", "Uterine Sarcomas")

# Step 22: a figure shown as a table after the text that names it: site -> (book page, name).
FIGURES = {"Melanoma of Uvea": (214, "Figure 1")}

# Step 22: book pages where brackets join rows of the anatomical sites list (Larynx).
BRACKET_PAGES = {"Larynx": 34}

# Step 22: a block under a heading in the body font, before the T list; shown after pM.
H_HEADINGS = {"Retinoblastoma": "Heritable Trait Classification (H)"}

# Extra blocks shown after pM, as printed (user decision, step 10): site -> heading.
EXTRA_BLOCKS = {"Testis": "S – Serum Tumour Markers"}
