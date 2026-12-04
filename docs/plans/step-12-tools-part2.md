# Step 12 plan: Tools tab, part 2 (23 tools + shared engine)

Goal (PLAN.md step 12): the remaining 23 MORPHEOS tools — "Градація пухлин" (8),
"Прогноз і стадіювання" (4), "Відповідь на терапію" (4), "Ненеопластична патологія" (7) —
and the shared engine that renders tools described by data. Source of truth: MORPHEOS
`apps/web/src/tools/` at commit 5c275bb (unchanged in its working tree).

## What MORPHEOS has (survey)
- 22 of the 23 tools are **described by data** (`Def`: blocks of fields, `calc`, manual) in
  `defs-grade.ts`, `defs-prog.ts`, `defs-resp.ts`, `defs-nonneo.ts`. These files are plain
  TypeScript without React (they import only `calc.ts` and `engine.ts`), so they port the
  way `calc.ts` / `ihc.ts` did in step 11: types stripped by esbuild, code and wording
  byte-for-byte. Field kinds used: pick (48), num (35), check (11), diam (4, "з профілю
  мікроскопа"), list (1, a variable list of numbers); 28 fields appear only on a condition.
- 1 custom screen: **Gleason / ISUP** (`Gleason.tsx`, 92 lines; pure functions in
  `gleason.ts` port automatically; its manual `GLEASON_MANUAL` is data in `defs-grade.ts`).
- MORPHEOS tests for these: `test/more.test.ts`, 11 tests.

## Approach
1. Port by esbuild: `engine.js`, `defs-grade.js`, `defs-prog.js`, `defs-resp.js`,
   `defs-nonneo.js`, `gleason.js` (import paths `.ts` → `.js`); `tests/js/more.test.mjs`.
2. **Shared engine** `score-tool.js` (port of `ScoreTool.tsx` with the step-11 kit): blocks
   with their fields, conditional fields, "Очистити" when something is entered, result
   block (verdict, key-values, warnings, notes, wording + "Скопіювати"); pick = segments
   when ≤ 4 short options, else a select (same rule as MORPHEOS); diam with the
   "з профілю мікроскопа" button (active profile from step 11); list with add/remove rows.
   Manual from data (`ManualView`: Призначення, Сфера застосування, Методологія, Як
   користуватися, Обмеження, Джерела).
3. `gleason.js` screen ported by hand from `Gleason.tsx`, same wording.
4. `catalog.js` already lists all 34; the 23 cards become live (no "незабаром" left).
5. Tests first: ported `more.test.mjs`; one sample input per new tool recorded from the
   running MORPHEOS (`tools/record_morpheos.py`, as in step 11) and replayed here; every
   tool's "?" manual opens; values survive a reload; no sideways scroll at 390/820/1440.
6. You check a few tools of your choice side by side with MORPHEOS.

No questions: everything follows step 11 and SPEC "Tools".

## Progress
- Built (2026-12-04): `engine.js`, `defs-*.js`, `gleason.js` ported by esbuild (byte-for-byte
  code and wording); shared engine `score-tool.js`; Gleason screen `gleason-tool.js`; the
  catalog names each tool's Def (`tools/port_morpheos.py`). All 34 cards live.
- Ported MORPHEOS tests: 24 (13 + 11), green. Results recorded from MORPHEOS for all 34
  tools now include verdicts and key values, not only the wording: all match.
- Phone: segmented choices become separate chips (they wrap at 390px).
- Checked by the user side by side with MORPHEOS (2026-12-04): no differences.
