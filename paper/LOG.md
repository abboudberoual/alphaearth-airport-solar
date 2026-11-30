# Paper log

## 2026-11-29 (setup)
Plan written (PAPER_PLAN.md) and daily prompt (ops/prompts/daily-paper.md). Next step: M0, verify venue deadlines and create the LaTeX skeleton.

## 2026-11-30 (evening run, fired 04:33 UTC; M0)
- **Milestone:** M0 venue and skeleton. Done.
- **Venues (official pages):** CCAI at ICLR 2027 not announced (ICLR workshop decisions 7 Dec; suggested workshop deadline 1 Feb 2027). IGARSS 2027 full 4-page paper due 11 Jan 2027. AIAA Region I abstract due 15 Jan 2027 (needs AIAA student membership). Decision: write to IGARSS 4-page format now; re-check CCAI after 7 Dec. Details in PAPER_PLAN.md.
- **Files:** FOLLOWUP2.md (M2-M5 pre-registered), paper/main.tex + sections/, paper/IEEEtran.cls/.bst (from texlive-publishers), paper/Makefile, paper/refs.bib (empty), paper/lit_matrix.csv (header), src/aes/paper_numbers.py -> paper/numbers.tex.
- **Numbers produced:** none new; numbers.tex reformats existing values from results/ (hypothesis_result.json, label_efficiency_summary.csv, final_model.json, train_meta.json, stage2_report.json, followup/followupA_result.json, followup/followupB_result.json).
- **Red team:** every macro reproduces from results/, including a recompute of the hypothesis test from label_efficiency_runs.csv. Fixed: minus signs, NPos/NNeg now from train_meta (usable rows), "t-interval across five state groups" and "matches" wording, abstract softened to "resembling". FOLLOWUP2.md fixed before any run: folds frozen from train_meta.json, M2 drops no-slope points from all models, OOF scores must be regenerated (none saved), M3 threshold per model, class-80 and Landsat-2013 notes. Provenance gaps noted: followupA `auc_rule` written outside committed code; FwdAp copied from Colab.
- **Blockers:** IEEE/CTAN and doi.org not reachable from the sandbox shell, so reference checks need WebFetch.
- **Next:** M1 literature (target 4 Dec): first 10-15 verified references across the five areas; M2 needs Earth Engine (3DEP slope) and the national HIFLD line download at the midday run.

## 2026-11-30 (midday run, fired 18:22 UTC; M2, part 1)
- **Milestone:** M2 rule-based baseline (target 5 Dec). Step: rule features. Distance to lines done; slope blocked.
- **Earth Engine:** blocked. A fresh Colab runtime asked for `ee.Authenticate()`, which needs a Google OAuth consent click. The daily task does not grant permissions unattended, so no EE work was done and slope (3DEP) is still missing.
- **Done without EE (Colab used only as a computer with internet):** downloaded the full HIFLD line layer (52,244 lines = server count; status: 41,237 IN SERVICE, 10,942 NOT AVAILABLE, 53 INACTIVE, 11 UNDER CONSTRUCTION, 1 PROPOSED; 52,179 kept by the deviation-6 rule; 10,481 of 230 kV or more). Distance from every point to the nearest kept line and the nearest kept line of 230 kV or more, EPSG:5070, 20 m resolution.
- **Files:** `src/aes/baseline_rules.py` (slope via EE, national lines, distances, transport helpers), `results/paper/m2_line_distance.csv`, `..._meta.json`, `..._packed.json` (the exact strings copied out of Colab; md5 checked).
- **Numbers produced (from `results/paper/m2_line_distance.csv`):** median distance to a line 2.30 km over all 20,648 points; red team reports medians 1.58 km for solar points and 3.28 km for non-solar points. 158 points are over 50 km away (ME 133, HI 20, AK 3, NM 1, MI 1). These are probably gaps in the line file (northern Maine runs on a separate grid tied to New Brunswick). The ME gap falls almost entirely on solar points, so it works against the "near a line" rule; reported, not altered. All 68 Hawaii points sit at the 1,310 km encoding cap for the 230 kV distance (Hawaii has no such line) and are flagged.
- **Red team:** code, status rule and CSV sanity pass. Transport failed on two counts: the HI cap was undocumented, and the packing code that ran was not committed. Both fixed (`pack_km`/`unpack_km`/`save_lines`, `line230_capped` column, packed strings archived). Notes: unknown-voltage lines are excluded from the 230 kV set, so that distance is an upper bound; HI/AK distances carry CONUS-projection distortion.
- **Blockers:** EE needs Aboud to authorise Colab once (run `ee.Authenticate()` in the Colab tab of the Claude desktop browser and click Allow), or to say that the task may click Allow itself.
- **Next:** M2 slope at the next run with EE (20,648 points, `baseline_rules.slope_at_points`, batches of 2,000), then score models 1-3. If EE is still blocked: M1 literature (evening run).
