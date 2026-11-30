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
