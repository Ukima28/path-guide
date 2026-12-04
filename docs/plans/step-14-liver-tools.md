# Step 14 draft: own liver tools (for the user's approval before any code)

Status: **CANCELLED by the user (2026-12-04): the liver tools are not added.** Kept for reference only.

Old status: DRAFT, waiting for approval. No code is written until the user approves it. Once
approved, this file is the source of truth (SPEC "Tools"): code and tests follow it, and the
Ukrainian strings below are used exactly as written.

Three tools in "Ненеопластична патологія", right after "Печінка". All three are data-described
(the step-12 engine: fields, `calc`, manual), like MORPHEOS tools.

| id | Card name | Card description |
|---|---|---|
| `liver-donor` | Біопсія донорської печінки | Великокраплинний стеатоз за Banff 2022 та інші зміни |
| `liver-banff` | Відторгнення трансплантата печінки (Banff) | TCMR: ступінь і індекс RAI |
| `liver-cirrhosis` | Шкали цирозу | Laennec, Beijing (P-I-R), Child-Pugh, MELD |

## Sources and how each was checked

"Read" = the facts below were taken from the full text, not from memory. "Secondary" = only a
review, editorial or a later paper's table was read; the user should check against the original.

| # | Source | Used for | Checked |
|---|---|---|---|
| S1 | Demetris AJ, Bellamy C, Hübscher SG, et al. 2016 Comprehensive Update of the Banff Working Group on Liver Allograft Pathology: Introduction of Antibody-Mediated Rejection. Am J Transplant. 2016;16(10):2816–2835. doi:10.1111/ajt.13909 | Banff: global grade, RAI (Table 1), early/late TCMR | Read (accepted manuscript, Table 1) |
| S2 | Banff schema for grading liver allograft rejection: an international consensus document. Hepatology. 1997;25(3):658–663 | Original RAI (S1 restates it) | Not read; cited by S1 |
| S3 | Neil DAH, Minervini M, Smith ML, Hubscher SG, Brunt EM, Demetris AJ. Banff consensus recommendations for steatosis assessment in donor livers. Hepatology. 2022;75(4):1014–1025. doi:10.1002/hep.32208 | Donor biopsy: LDF definition, three-step %LDF, what to report | Read (PMC full text) |
| S4 | Kim MY, Cho MY, Baik SK, et al. Histological subclassification of cirrhosis using the Laennec fibrosis scoring system correlates with clinical stage and grade of portal hypertension. J Hepatol. 2011;55(5):1004–1009 | Laennec 0–4C | Secondary: table read in Jang YO et al., BMC Gastroenterol. 2014;14:198 (Table 1), which cites the Laennec system |
| S5 | Sun Y, Zhou J, Wang L, et al. New classification of liver biopsy assessment for fibrosis in chronic hepatitis B patients before and after treatment. Hepatology. 2017;65(5):1438–1450 | Beijing P-I-R | Secondary: Kleiner DE, editorial on S5 in Hepatology 2017 (PMC5397352) |
| S6 | Pugh RNH, Murray-Lyon IM, Dawson JL, Pietroni MC, Williams R. Transection of the oesophagus for bleeding oesophageal varices. Br J Surg. 1973;60(8):646–649 | Child-Pugh | Secondary: thresholds from current tables (the original used prothrombin time, not INR) |
| S7 | Kim WR, Mannalithara A, Heimbach JK, et al. MELD 3.0: The Model for End-Stage Liver Disease Updated for the Modern Era. Gastroenterology. 2021;161(6):1887–1895.e4. doi:10.1053/j.gastro.2021.08.050 | MELD, MELD-Na, MELD 3.0 equations and bounds | Read (PMC full text, Methods) |

## Questions for the user (answer before approval)

User answers (2026-12-04): 1 — agreed (no verdict, %LDF + Banff note above 60 %);
2 — agreed (descriptive choices, no scores); 3 — no mg/dL switch, µmol/L and g/L only;
4 — agreed (TCMR + RAI now; AMR / chronic rejection maybe later as a separate step).
Still open: MELD 3.0 dialysis rule (see MELD below); explicit approval of the whole draft,
including the Ukrainian option texts.

1. **Donor biopsy, suitability.** SPEC says "a summary on the organ's suitability (as the
   guidelines word it)". The Banff consensus (S3) explicitly does **not** recommend a %LDF
   cutoff for using the organ ("both donor and recipient factors influence outcome"). It only
   says that most recipients get a reperfusion syndrome when LDF is more than moderate
   (> 2/3, 60–66 %). Proposal: no "придатний / непридатний" verdict; show %LDF and that
   Banff statement as a note when %LDF > 60. Agree, or do you want centre thresholds (whose)?
2. **Donor biopsy, other changes** (fibrosis, necrosis, inflammation, cholestasis). S3 covers
   steatosis only, and I did not find a consensus scale for the rest. Proposal below: simple
   descriptive choices, copied into the wording, with no scores and no verdict. Agree, or give
   your centre's scale?
3. **Units for Child-Pugh and MELD.** Proposal: Ukrainian lab units (bilirubin and creatinine
   µmol/L, albumin g/L), converted for MELD with bilirubin ÷ 17.1, creatinine ÷ 88.4,
   albumin ÷ 10. Or add a mg/dL switch?
4. **Banff scope.** SPEC: TCMR grade + RAI. S1 also has acute AMR (C4d score + h-score),
   chronic AMR, plasma-cell-rich rejection and early / late chronic rejection. Keep to TCMR + RAI
   now (proposal), or add AMR / chronic rejection later as a separate step?

## Tool 1. Біопсія донорської печінки (`liver-donor`)

Block **«Великокраплинний стеатоз (Banff 2022)»**
- `lp` num: «Частка біоптату зі стеатозом (мале збільшення), %»
  hint: «Крок 1: яка частка тканини уражена стеатозом («біліє») на малому збільшенні.»
- `hp` num: «Частка клітин з великими краплями в цих ділянках (велике збільшення), %»
  hint: «Крок 2: велика крапля — зазвичай одна крапля, що розтягує гепатоцит і більша за сусідні гепатоцити без жиру чи з дрібними краплями.»
- `sdf` pick (segments): «Дрібнокраплинний стеатоз» — `0` «немає», `1` «є»

Block **«Інші зміни»** (question 2; descriptive only)
- `fib` pick: «Фіброз» — `0` «немає», `1` «портальний / перипортальний», `2` «мостоподібний», `3` «цироз»
- `nec` pick: «Некроз гепатоцитів» — `0` «немає», `1` «поодинокі гепатоцити», `2` «вогнищевий», `3` «зливний»
- `inf` pick: «Портальне запалення» — `0` «немає», `1` «легке», `2` «помірне», `3` «виражене»
- `chol` check: «Холестаз»

Calculation (S3, step 3: "HP% of LP% = total %LDF"): `%LDF = lp × hp / 100`, shown with no
decimals. If `lp` = 0, %LDF = 0 and `hp` is not needed (S3). Input above 100 → warning
«Відсоток має бути від 0 до 100.» and no result.

Result
- title: `Великі краплі (LDF) ${ldf} %`; tone `info` (no verdict, question 1)
- sub: `${lp} % біоптату зі стеатозом × ${hp} % клітин з великими краплями.`
- note when %LDF > 60: «За Banff 2022 у більшості реципієнтів розвивається реперфузійний синдром, якщо використано печінку з LDF понад помірний (> 2/3, 60–66 %). Поріг для використання органа консенсус не встановлює.»
- note when `sdf` = 1: «Дрібнокраплинний стеатоз не додають до відсотка LDF і не використовують для рішення про придатність (Banff 2022).»
- text: `Біопсія донорської печінки: великокраплинний стеатоз (LDF) — ${ldf} % (оцінка за Banff 2022: ${lp} % біоптату зі стеатозом, з них ${hp} % клітин з великими краплями)` + `; дрібнокраплинний стеатоз є` if `sdf` = 1 + for each chosen "other" field `; фіброз — портальний / перипортальний` etc. (option text, lower case) + `; холестаз` if ticked + `.`
- Worked example: lp 40, hp 50 → %LDF 20; text «Біопсія донорської печінки: великокраплинний стеатоз (LDF) — 20 % (оцінка за Banff 2022: 40 % біоптату зі стеатозом, з них 50 % клітин з великими краплями).»

Manual
- Призначення: Оцінка стеатозу в біопсії (зазвичай заморожений зріз) печінки донора за консенсусом Banff 2022; хірургу повідомляють відсоток великокраплинного стеатозу (LDF).
- Методологія: тільки великі краплі (LDF) визначають придатність; три кроки — частка уражених ділянок на малому збільшенні, частка клітин з великими краплями в них на великому, добуток; морфометрія не потрібна, оцінка «на око»; дрібні краплі можна вказати окремо, але не додавати.
- Обмеження: консенсус не встановлює порогу LDF для використання органа (рішення залежить від донора й реципієнта); заморожені зрізи рекомендовано товщиною 5–6 мкм (тонші завищують, товщі > 8–10 мкм занижують LDF); «Інші зміни» — описові, без шкали.
- Джерела: S3.

## Tool 2. Відторгнення трансплантата печінки (Banff) (`liver-banff`)

All option texts are my Ukrainian rendering of S1 Table 1; please check them against the book.

Block **«Індекс активності відторгнення (RAI)»** (all selects, scores 0–3; "0 — немає" is
implied by S1, which lists 1–3)
- `p` «Портальне запалення (P)»:
  - `0` «0 — немає»
  - `1` «1 — переважно лімфоцитарне запалення меншості тріад без помітного їх розширення»
  - `2` «2 — розширення більшості чи всіх тріад змішаним інфільтратом: лімфоцити, поодинокі бласти, нейтрофіли, еозинофіли»
  - `3` «3 — значне розширення більшості чи всіх тріад змішаним інфільтратом з бластами й еозинофілами, з поширенням запалення на перипортальну паренхіму»
- `b` «Запалення й ушкодження жовчних проток (B)»:
  - `0` «0 — немає»
  - `1` «1 — меншість проток оточені й інфільтровані запальними клітинами, лише легкі реактивні зміни (більше ядерно-цитоплазматичне співвідношення епітелію)»
  - `2` «2 — більшість чи всі протоки інфільтровані; більше ніж поодинокі протоки з дегенеративними змінами (плеоморфізм ядер, порушена полярність, вакуолізація цитоплазми епітелію)»
  - `3` «3 — як 2, і більшість чи всі протоки з дегенеративними змінами чи вогнищевим руйнуванням просвіту»
- `v` «Запалення ендотелію вен (V)»:
  - `0` «0 — немає»
  - `1` «1 — субендотеліальна лімфоцитарна інфільтрація деяких, але не більшості портальних і/або печінкових венул»
  - `2` «2 — субендотеліальна інфільтрація більшості чи всіх портальних і/або печінкових венул, з/без зливного некрозу чи випадіння гепатоцитів у меншості перивенулярних ділянок»
  - `3` «3 — як 2, з помірним чи вираженим перивенулярним запаленням, що поширюється на паренхіму, з перивенулярним некрозом гепатоцитів у більшості перивенулярних ділянок»

Block **«Загальна оцінка (ступінь)»**
- `g` select «Ступінь Т-клітинного відторгнення»:
  - `ind` «Невизначене — запальний інфільтрат, пов'язаний з алореакцією, але ушкодження недостатнє для легкого відторгнення»
  - `mild` «Легке — інфільтрат у меншості тріад чи перивенулярних ділянок, переважно в межах портальних полів; без зливного некрозу при ізольованих перивенулярних інфільтратах»
  - `mod` «Помірне — інфільтрат розширює більшість чи всі тріади і/або перивенулярні ділянки; зливний некроз лише в меншості перивенулярних ділянок»
  - `sev` «Тяжке — як помірне, з поширенням на перипортальні ділянки і/або помірним чи вираженим перивенулярним запаленням з некрозом гепатоцитів у більшості перивенулярних ділянок»

Calculation: RAI = P + B + V (0–9), once all three are chosen. The grade is the
pathologist's global assessment (S1): it is **not** derived from RAI and the tool does not
check one against the other.

Result
- title: `RAI ${rai}/9` + ` · ${grade}` if chosen (grade = «невизначене», «легке», «помірне», «тяжке»)
- sub: `P ${p} + B ${b} + V ${v}`
- tone: `info` without grade or `ind`; `warn` mild; `bad` moderate / severe
- note when P = 2 (S1, Table 1 under portal score 2): «Якщо еозинофіли помітні й супроводжуються набряком, а гіпертрофія ендотелію мікросудин виражена, слід розглянути гостре антитіло-опосередковане відторгнення (AMR).»
- text with grade: `Гостре Т-клітинне відторгнення (TCMR) за Banff, ступінь — ${grade}; індекс активності відторгнення (RAI) ${rai}/9 (портальне запалення — ${p}, ушкодження жовчних проток — ${b}, запалення ендотелію вен — ${v}).`
  With `ind`: `Невизначено щодо Т-клітинного відторгнення за Banff; індекс …`. Without grade: only `Індекс активності відторгнення (RAI) за Banff …`.
- Worked example: P 2, B 2, V 1, grade «Помірне» → «Гостре Т-клітинне відторгнення (TCMR) за Banff, ступінь — помірне; індекс активності відторгнення (RAI) 5/9 (портальне запалення — 2, ушкодження жовчних проток — 2, запалення ендотелію вен — 1).»

Manual
- Призначення: ступінь гострого Т-клітинного відторгнення трансплантата печінки і напівкількісний індекс RAI за схемою Banff.
- Методологія: RAI — сума трьох компонентів по 0–3 (портальне запалення, ушкодження проток, ендотеліїт вен); ступінь — загальна оцінка патологоанатома (невизначене, легке, помірне, тяжке), не обчислюється з RAI.
- Обмеження: ранній (< 6 міс.) і пізній (> 6 міс.) TCMR виглядають по-різному (пізній — менше ушкодження проток, більше інтерфейсної й перивенулярної активності), межа нечітка; AMR, хронічне відторгнення і багате на плазмоцити відторгнення інструмент не оцінює (питання 4).
- Джерела: S1, S2.

## Tool 3. Шкали цирозу (`liver-cirrhosis`)

One tool with a switch, like MORPHEOS «Печінка»: `sys` segments «Laennec» / «Beijing (P-I-R)» / «Child-Pugh» / «MELD».

### Laennec (S4)
`ln` select «Стадія за Laennec» (criteria from the table in S4's secondary source):
- `0` «0 — без певного фіброзу»
- `1` «1 — мінімальний: немає септ чи рідкісна тонка септа; можливе розширення портальних трактів чи легкий синусоїдальний фіброз»
- `2` «2 — легкий: поодинокі тонкі септи; можливе розширення портальних трактів чи легкий синусоїдальний фіброз»
- `3` «3 — помірний: помірна кількість тонких септ; до неповного цирозу»
- `4A` «4A — легкий, певний чи ймовірний цироз: виражена септація з заокругленими контурами чи видимими вузлами; більшість септ тонкі (допустима одна широка)»
- `4B` «4B — помірний цироз: щонайменше дві широкі септи, але без дуже широких; дрібні вузли менше половини довжини біоптату»
- `4C` «4C — тяжкий цироз: щонайменше одна дуже широка септа чи дрібні вузли понад половину довжини біоптату (мікронодулярний цироз)»

Result: title `Laennec ${stage}`, sub = score (0, 1, 2, 3, 4, 5, 6 for 0…4C, as in the table),
tone `pos` 0–2, `warn` 3–4A, `bad` 4B–4C; text `Стадія фіброзу за Laennec — ${stage} (${option text without the number}).`

### Beijing, P-I-R (S5)
`pir` select «Якість фіброзу (Beijing)»:
- `P` «P — переважно прогресуючий: більша частина біоптату — широкі фіброзні тяжі з ознаками фіброгенезу та помірною чи вираженою запальною інфільтрацією»
- `I` «I — невизначений: не можна чітко віднести ні до прогресуючого, ні до регресуючого»
- `R` «R — переважно регресуючий: фіброзні тяжі переважно тонкі й однорідно щільні, із незначним запаленням чи без нього»

Result: title `Beijing: ${P|I|R}`, tone `bad` P / `info` I / `pos` R; text
`Якість фіброзу за пекінською класифікацією (P-I-R): ${option text}.`
Note always: «Класифікацію розроблено для мостоподібного фіброзу й цирозу при хронічному гепатиті B (до й після лікування); оцінюють разом зі стадією (Ishak, Laennec).»

### Child-Pugh (S6)
- `bil` num «Білірубін, мкмоль/л»: < 34 → 1; 34–51 → 2; > 51 → 3
- `alb` num «Альбумін, г/л»: > 35 → 1; 28–35 → 2; < 28 → 3
- `inr` num «МНВ»: < 1,7 → 1; 1,7–2,3 → 2; > 2,3 → 3
- `asc` segments «Асцит»: `1` «немає», `2` «легкий (контрольований)», `3` «помірний чи виражений»
- `enc` segments «Печінкова енцефалопатія»: `1` «немає», `2` «1–2 ступеня», `3` «3–4 ступеня»

Boundaries: the middle band includes both ends (bilirubin 34 and 51 → 2; albumin 28 and 35 → 2;
INR 1,7 and 2,3 → 2). Sum 5–15: class A 5–6, B 7–9, C 10–15.
Result: title `Child-Pugh ${A|B|C} (${sum})`, tone `pos` A / `warn` B / `bad` C; text
`Клас Child-Pugh ${cls} (${sum} балів: білірубін — ${b}, альбумін — ${a}, МНВ — ${i}, асцит — ${as}, енцефалопатія — ${e}).`
Worked example: bilirubin 40, albumin 30, INR 1,5, асцит легкий, енцефалопатії немає →
2 + 2 + 1 + 2 + 1 = 8, клас B.

### MELD (S7)
Inputs: `bil` «Білірубін, мкмоль/л», `cr` «Креатинін, мкмоль/л», `inr` «МНВ», `na` «Натрій, ммоль/л»,
`alb` «Альбумін, г/л», `fem` check «Жіноча стать», `dia` check «Діаліз ≥ 2 разів за останній тиждень».
Conversion (question 3): bilirubin mg/dL = µmol/L ÷ 17,1; creatinine mg/dL = µmol/L ÷ 88,4; albumin g/dL = g/L ÷ 10.
Equations, as written in S7 Methods:
- MELD = 9,57 × ln(креатинін) + 3,78 × ln(білірубін) + 11,20 × ln(МНВ) + 6,43; values < 1,0 → 1,0;
  creatinine ≥ 4 mg/dL or dialysis → 4,0; rounded to a whole number. Needs bil, cr, inr.
- MELD-Na = MELD + 1,32 × (137 − Na) − 0,033 × MELD × (137 − Na); Na bounded 125–137;
  applied only when MELD > 11 (otherwise MELD-Na = MELD); rounded. Needs MELD + na.
- MELD 3.0 = 1,33 (жінки) + 4,56 × ln(білірубін) + 0,82 × (137 − Na) − 0,24 × (137 − Na) × ln(білірубін) + 9,09 × ln(МНВ) + 11,14 × ln(креатинін) + 1,85 × (3,5 − альбумін) − 1,83 × (3,5 − альбумін) × ln(креатинін) + 6; values < 1,0 → 1,0; creatinine upper bound 3,0 mg/dL; Na 125–137; albumin 1,5–3,5 g/dL; rounded. Needs all inputs.
  Dialysis for MELD 3.0: S7 lowers the creatinine ceiling to 3,0 but I did not find the dialysis
  rule restated for MELD 3.0; proposal: dialysis → creatinine 3,0 (same logic as the ceiling). Confirm.

Result: title = MELD 3.0 if computable, else MELD-Na, else MELD (`MELD 3.0: 27`); key values
«MELD», «MELD-Na», «MELD 3.0» (or «—»); tone `info`; text
`MELD ${m}; MELD-Na ${mna}; MELD 3.0 ${m3} (білірубін ${bil} мкмоль/л, креатинін ${cr} мкмоль/л, МНВ ${inr}, натрій ${na} ммоль/л, альбумін ${alb} г/л${, жінка}${, діаліз}).` (parts without data left out).
Worked example (checked by a script): bilirubin 51,3 µmol/L (3,0 mg/dL), creatinine 132,6 µmol/L (1,5 mg/dL), INR 1,8, Na 130, albumin 30 g/L, female, no dialysis → MELD 21, MELD-Na 25, MELD 3.0 27.

Manual (whole tool)
- Призначення: гістологічні (Laennec, Beijing) і клінічні (Child-Pugh, MELD) шкали тяжкості цирозу в одному місці.
- Методологія: per system, as above.
- Обмеження: Child-Pugh і MELD — клінічні шкали, розраховуються з лабораторних даних, не з біопсії; Child-Pugh у першоджерелі використовував протромбіновий час, МНВ — пізніша адаптація; Beijing розроблено на хронічному гепатиті B.
- Джерела: S4, S5, S6, S7.

## Tests (after approval)
- For every threshold above: values below / at / above (Child-Pugh bands, %LDF 60 note, RAI
  sum, Laennec tones, MELD bounds 1,0, 3,0 / 4,0, Na 125 / 137, albumin 1,5 / 3,5, MELD > 11).
- One worked example per tool in Playwright (the ones above).
- The three cards come right after «Печінка»; their manuals open; no sideways scroll.
