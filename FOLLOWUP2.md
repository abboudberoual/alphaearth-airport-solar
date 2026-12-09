# Paper analyses M2-M5: plan fixed before running (29 November 2026, about 23:55 Toronto time; 30 Nov 04:55 UTC)

Written before any M2-M5 analysis has been run or any new data downloaded. HYPOTHESIS.md and FOLLOWUP.md are
unchanged. Anything decided after a result is seen goes in "Deviations" at the bottom, with the date and reason;
nothing above that heading is edited once its analysis has started.

Shared settings for M2-M4 unless stated otherwise: the 20,648 points in `data/points.parquet`, land seen **two
years before** opening (offset -2), the state-to-fold assignment **frozen** from `results/train_meta.json`
("folds"), not recomputed, training sizes 10, 50, 100, 500, 1,000, seeds 0-4, the same training rows for every
feature set within an analysis (`train.draw_training_rows` on that analysis's pool; if points are dropped, the rows
differ from the main study's and this is stated), logistic regression with standardised inputs and C = 1, no
tuning. Fold intervals are 95% t-intervals across the 5 folds, as in `train.hypothesis_test`.
No per-point out-of-fold scores were saved by the earlier runs, so M3 and M4 first regenerate them (no Earth
Engine) and save them to `results/paper/`; regenerated summary values must reproduce the published ones before use.

## M2. Does AlphaEarth beat simple siting rules?

**Question.** Is the embedding model better than the "flat, open, near a power line" rules that GIS siting
studies use?

**Rule features per point** (new module `src/aes/baseline_rules.py`):
- *Slope* in degrees from USGS 3DEP 10 m elevation (the source used in FOLLOWUP.md C), via Earth Engine. Points
  with no 3DEP value are dropped from **all** M2 models and counted, so every model is scored on identical rows.
- *Open land*: ESA WorldCover 2021 class already stored per point; open = classes 20, 30, 40, 60. Also used as
  one-hot class indicators in the logistic model.
- *Distance to the nearest transmission line* in km: HIFLD Electric Power Transmission Lines, the GeoPlatform item
  used in FOLLOWUP.md D, downloaded for the whole country; lines kept unless their status says they are not
  operating (the rule adopted in FOLLOWUP.md deviation 6). Computed locally in EPSG:5070.

**Models.**
1. *Rule score*: 1 if slope <= 5 degrees AND open AND within 2 km of a line, else 0; also a 0-3 count of rules met.
   No training, so one value per fold.
2. *Rule logistic*: logistic regression on slope, log(1 + distance km) and the WorldCover one-hot indicators, at
   every training size.
3. *Rules + AlphaEarth*: the 64 embedding values plus the rule features (secondary).

**Primary comparison.** Per fold, average precision of AlphaEarth at 1,000 labels minus rule logistic at 1,000
labels. Also reported: AlphaEarth at 100 labels minus rule logistic at 1,000, and ROC AUC for every model.

**Pass mark.** AlphaEarth "beats the rules" if the mean difference is > 0 and the fold interval excludes 0;
"matches" if the interval includes 0; "loses" if the mean is < 0 and the interval excludes 0. Each outcome is
reported as it falls. Rules + AlphaEarth "adds" information if its AP at 1,000 labels exceeds AlphaEarth alone by
more than 0.02 with an interval excluding 0.

**Known problems, stated now.**
- WorldCover 2021 shows land in 2021, which is after construction for farms that opened in 2019-2021, so the
  "open" rule can see panels or cleared ground for those farms. Results are also reported separately for farms
  that opened in 2019-2021 and in 2022-2024.
- The line data were last edited in 2023, after most farms opened; some lines may be the farm's own connection.
  Sensitivity: distance to lines of 230 kV or more only.
- 21 positives lie on WorldCover class 80 (water; probably floating solar) and no negatives do, because water
  negatives were dropped at sampling. They are kept and the class is not counted as open.
- The rules and the embeddings see different years; the comparison is "what a siting analyst would use" versus
  "what the embedding sees two years earlier", not a like-for-like data comparison.

## M3. How much of the skill comes from seeing construction early? (the time leak)

**Question.** Does the model score farms higher when their land had already been cleared in the embedding year?

**Clearing year per farm** (new module `src/aes/leak.py`, Earth Engine):
- Landsat 8 and 9 Collection 2 Level 2 surface reflectance, cloud and shadow masked (QA_PIXEL), so that years
  before Sentinel-2 coverage are available.
- For each farm, at its positive points (up to 3, averaged): median NDVI and median bare-soil index
  (BSI = ((SWIR1 + Red) - (NIR + Blue)) / ((SWIR1 + Red) + (NIR + Blue))) over April-October of each year from
  6 years before opening to the opening year.
- *Baseline* = mean of the two earliest years (6 and 5 years before opening).
- *Clearing year* = the first year, from 4 years before opening onward, in which NDVI is at least 0.10 below the
  baseline AND BSI is at least 0.05 above it.
- *Undetermined* farms: baseline NDVI below 0.20 (already bare, e.g. desert), fewer than 3 clear observations in
  any needed season, or no year meeting the rule. Expected to be more common for 2019 farms, whose baseline year
  2013 is Landsat 8's first, partial year. Undetermined farms are counted and reported, not dropped
  silently, and form their own group.

**Groups.** "Cleared by the embedding year" = clearing year <= opening year - 2; "cleared later"; "undetermined".

**Analysis.** Out-of-fold scores from the AlphaEarth and Sentinel-2 logistic models at 1,000 labels (seeds 0-4),
regenerated as above. For each group, average precision with that group's positives against all negatives of the
same test fold (so every group faces the same negatives), and recall at a 95%-precision threshold computed
separately for each model from its own pooled out-of-fold scores (all groups together).

**Pass mark.** The leak is **confirmed** if, for AlphaEarth, AP("cleared by the embedding year") minus
AP("cleared later") is at least 0.05 with a fold interval excluding 0. **Refuted** if the difference is below 0.02
or its interval includes 0. In between: "small effect", reported with the numbers. Also reported regardless of
outcome: the share of farms in each group, the same difference for Sentinel-2, and AP on the "cleared later"
group alone as the leak-free estimate of skill.

**Check of the method (before using it).** On 20 farms picked at random (seed 3), the clearing year is compared
by eye with the yearly image thumbnails; the rule's agreement is reported. The rule is not changed after this check;
if it is clearly wrong, that is reported and the analysis is stopped for a new pre-registration.

## M4. How useful would the model be on real land?

**Question.** Test sets are about half solar; real land is almost all not solar. What precision would a user see?

**Method** (new module `src/aes/prevalence.py`, no Earth Engine; out-of-fold scores regenerated with the
`train.final_model` procedure for AlphaEarth, and the same procedure on the Sentinel-2 features):
1. *Prevalence-adjusted precision*: from out-of-fold true- and false-positive rates at each threshold,
   precision(pi) = TPR x pi / (TPR x pi + FPR x (1 - pi)), for pi = 0.5 (as tested), 0.01 and 0.001, and for
   pi_US = total USPVDB array area in the snapshot / land area of the contiguous US (Census Bureau figure, source
   recorded in the results file).
2. Reported at each pi: precision at the published 95%-precision threshold, recall at 95% precision, precision at
   recall 0.5, and the area-under-precision-recall curve.
3. *Positive-unlabelled variant*: treat the negatives as unlabelled (some may become farms later). Elkan and Noto
   (2008) correction: c = mean score of held-out training positives; adjusted probability = score / c. This does not
   change the ranking (AP is unchanged by construction) but moves thresholds; report the recall at 95% precision
   after the adjustment.

**Pass mark.** None: M4 is descriptive. The paper states the pi = 0.001 and pi_US precision whatever they are.

## M5. More airports and how sensitive the supply numbers are

**Question.** Do the 20-airport supply figures hold up on a wider, unbiased sample, and which assumption moves
them most?

**Sample** (fixed before any computation):
- Frame: FAA NASR airport file (current 28-day cycle on the day of drawing; file name recorded), public-use
  facilities of type "AIRPORT" in the 48 contiguous states and DC, excluding the 20 already studied.
- Strata: 4 Census regions x urban/rural (rural = airport point outside every 2020 Census urban area) = 8 strata.
- Draw: 5 airports per stratum (40 in total) with numpy seed 2027. If the Earth Engine free quota allows after the
  first 40, a second draw of 5 per stratum with seed 2028 is added; the decision to add it is logged before its
  results are seen.

**Supply.** The FOLLOWUP.md C and D rules unchanged (available land, solar-like land, grid-ready land at 1, 2 and
5 km, PVWatts, 55 kWh/kg).

**Sensitivity** (each varied alone, others at their base value):
- Packing density: 25th and 75th percentiles of USPVDB `p_cap_dc / p_area` (base: median).
- Electrolyser energy: 51 kWh/kg (DOE target, as in FOLLOWUP.md) and 55 kWh/kg (base). Any other value is added
  only with a citation, before it is run.
- Grid-distance cutoff: 1, 2 (base), 5 km.
Reported as the change in median t H2/day per airport across the sample, per stratum.

**Comparison.** Where an NREL / National Laboratory of the Rockies county-level utility-scale PV technical
potential dataset can be downloaded, our available-land capacity per airport is compared with its county's figure
(descriptive; no pass mark).

**Negative result.** If the stratified sample's median grid-ready t H2/day is less than half of the 20-airport
median, the paper says the 20 airports overstate typical potential.

## Deviations after running
**D1 (2 Dec 2026, 21:50 UTC, M4; written before any M4 result was read).** The pre-registered check "regenerated
summary values must reproduce the published ones" cannot be met to the last digit: re-running the unchanged
`train.final_model` code on the unchanged data in today's environment (scikit-learn 1.9.1, numpy 2.5.3; the
version used on 26 Nov was not recorded) gives out-of-fold AP 0.78947 vs 0.78943 published, 95%-precision
threshold 0.98064 vs 0.98076, recall at that threshold 0.01382 vs 0.01373 (144 vs 143 of 10,416 positives).
The folds are identical to the frozen ones, so the gap is solver numerics. Tolerance adopted for M3 and M4:
AP and threshold within 0.001, recall at threshold within 2 positives. Values outside it stop the analysis.
M4 uses today's regenerated scores; the published final-model threshold is not replaced on the results page.

**D2 (2 Dec 2026, about 22:00 UTC, M4; added AFTER the first M4 results were seen).** Two things the plan did not
anticipate. (a) At pi = 0.01 and below, "recall at 95% precision" is reached only by the top-scored points that
have no false positive among the 10,232 test negatives, so it is set by the size of the negative sample, not by the
model. Added (descriptive, no pass mark): the number of false positives at each reported point, and the precision
when an observed false-positive rate of 0 is replaced by its 95% "rule of three" upper bound (3 / 10,232).
(b) The plan said the positive-unlabelled adjustment "does not change the ranking (AP is unchanged by
construction)". That holds within a fold, but c differs between the five folds, so the pooled ranking (and pooled
AP) changes slightly. The adjustment is reported as specified, with this note; nothing else was changed.
Caveat stated now for the paper: the negatives were drawn 2-20 km from farms (FOLLOWUP.md), not from all US land,
so precision at pi_US is "precision on land like our negatives at the US share of solar land", not on random land.

**D3 (2 Dec 2026, about 22:15 UTC, M4; after an independent red-team review of the M4 results).** Corrections and
additions, none changing a pre-registered quantity:
- D1, made more precise: the 0.001 tolerance was set after the gap was seen (it is about 25 times the gap), and M4
  re-implements the final-model procedure on the frozen folds in `prevalence.py` rather than calling
  `train.final_model`. The red team found the gap matches the effect of solver convergence (lbfgs at tol 1e-4 is not
  fully converged; changing only tol moves AP by about 1e-4 and recall by 1-2 positives), so "most likely solver
  numerics" replaces "solver numerics".
- The pi = 0.5 row is not the as-tested value (the test share is 0.5045); an "as tested" row at the test share is
  added and the 0.5 row is relabelled.
- Exact 95% Poisson intervals on the false-positive count at the fixed threshold, and the precision range they give,
  are added (only 7 and 12 false positives sit behind the fixed-threshold precision).
- Area under PR at pi <= 0.01 falls under D2(a) (mostly the top run without false positives), so the AlphaEarth vs
  Sentinel-2 comparison of that area is not interpreted.
- PU variant: with one pooled c the recall at 95% precision is unchanged, so the drop under per-fold c (D2(b)) comes
  only from fold-to-fold differences in c, not from the PU idea. c ~ 0.67 implies about half the negatives would
  be hidden farms, so the Elkan-Noto assumption does not hold here; reported as such, with the pooled-c value.
- Out-of-fold scores are now saved with 10 significant digits (6 created ties).

**D4 (3 Dec 2026, 17:50 UTC, M2; written BEFORE any M2 model has been fitted or scored).** Slope is cut from M2.
Earth Engine has been unusable since 30 Nov (Colab asks for `ee.Authenticate()` and shows a Terms of Service
dialog the daily task does not answer; checked again today at 17:45 UTC), and M2's target date is 5 Dec. As
planned in the 1-2 Dec log entries, M2 is run now without slope:
- *Rule score*: 1 if open (WorldCover 20, 30, 40, 60) AND within 2 km of a kept line, else 0; also the 0-2 count
  of rules met. AP and ROC AUC of each score are computed per test fold (ties handled by scikit-learn).
- *Rule logistic*: log(1 + line km) plus one-hot WorldCover indicators (one column per class present among the
  20,648 points, fixed from the whole point set before fitting; no labels used), same pipeline as the main study.
- *Rules + AlphaEarth*: the 64 embedding values plus the rule-logistic inputs.
- No points are dropped (slope was the only feature that could be missing), so the pool is the main study's
  20,648 usable rows at offset -2 and `train.draw_training_rows` with the main study's seeds
  (100000 k + 10 n + seed) draws the main study's training rows. Check: AlphaEarth AP per fold and size must
  reproduce `results/label_efficiency_runs.csv` within the D1 tolerance (0.001) before any comparison is read.
- Primary comparison, secondary comparisons and pass marks are unchanged.
- Opening-year split (pre-registered "reported separately", made exact now): within each test fold, AP with the
  positives of farms opening in 2019-2021 (or 2022-2024) against all negatives of that fold; models trained as
  above, not retrained per group.
- 230 kV sensitivity: the same models with log(1 + distance to lines of 230 kV or more); the 68 Hawaii points
  at the 1,310 km cap are kept at the cap (flagged in `m2_line_distance.csv`).
- Consequence stated now: without slope the rule baseline is weaker than the one GIS studies use, so an
  AlphaEarth "beats" result is against flat-agnostic rules and the paper must say so. If Earth Engine works
  before M6, the pre-registered slope version is run as written above and reported next to this one; this
  no-slope version is not replaced.

**D5 (3 Dec 2026, about 18:30 UTC, M2; after the M2 results and an independent red-team review).** Corrections,
none changing a pre-registered quantity or pass mark:
- D4's times are wrong: it says "17:50 UTC" and "checked again today at 17:45 UTC", but D4 was committed at
  17:40 UTC (commit f6757aa); the Earth Engine check was at about 17:38 UTC. The order is unchanged: D4 was pushed
  before any M2 model was fitted (first M2 results written about 17:42 UTC). D4 itself is left as written.
- The scoring code (`baseline_rules.rule_features`, `rule_scores`, `evaluate`) was written after D4 was committed
  and is committed together with the results, not before them.
- Added after the results were seen (descriptive, no pass mark): the AlphaEarth minus rule-logistic difference in
  ROC AUC per group (the pre-registration asked for ROC AUC for every model; it is now in the text), and the
  grassland share of negatives sampled around each opening-year group, as a control for regional mix.
- The WorldCover class-80 (water) indicator marks positives only (21 points); kept as pre-registered.

**D6 (5 Dec 2026, 20:38 UTC, M3; written BEFORE any M3 analysis).** M3 is reduced to a stated limitation.
Earth Engine has been unusable since 30 Nov (Colab asks for `ee.Authenticate()` and shows a Terms of Service
dialog the daily task does not answer; last checked 5 Dec at about 20:37 UTC: notebook "Untitled" reopened in the built-in browser, same `earthengine authenticate` error and Terms of Service dialog, left unanswered). The pre-registered clearing-date analysis
needs Landsat time series for about 3,472 farms through Earth Engine, and M3's target date is 8 Dec, with M6
(full draft) on 18 Dec and the IGARSS deadline on 11 Jan 2027. So:

- The clearing-date analysis (Landsat NDVI/BSI clearing year, the three groups, the AP difference and its pass
  mark, the 20-farm visual check) is **not run for this paper** and moves to the journal version. It is not
  replaced by a different test with a new pass mark.
- The paper reports, as **exploratory evidence, not a test of the M3 question**, only quantities that already
  exist in `results/` and were computed before this deviation:
  (a) average precision one year vs two years before opening for both feature sets
      (`results/label_efficiency_summary.csv`, offsets -1 and -2; HYPOTHESIS.md deviation 1 marks the one-year
      formal test as exploratory);
  (b) year-to-year embedding change at farm vs nearby points (`results/drift.json`, Y-2 vs Y-1; also
      exploratory per HYPOTHESIS.md deviation 1);
  (c) the M2 opening-year split (`results/paper/m2_result.json`; pre-registered in FOLLOWUP2 M2 and D4).
- Wording rule for the paper: these are called "consistent with" early clearing; the paper must not say the leak
  is "confirmed", "refuted" or "measured", and must say that how much clearing remains two years before opening
  (the main-test year) is unknown.
- The title's "partly by seeing construction" becomes a question or is dropped at M6 unless M3 runs; decision
  recorded in the M6 log entry.
- If Earth Engine starts working before M6 (18 Dec), M3 runs exactly as pre-registered and is reported next to
  this fallback; this deviation is then marked superseded, not deleted. Scheduling change (not an analysis change): M3 has priority over M5 for EE time.

Known weakness stated now: (a) and (b) cannot separate clearing from other change in the year before opening
(e.g. seasonal or crop rotation differences between years at farm points), and Sentinel-2 gains more than
AlphaEarth from the one-year shift, so the evidence speaks to the task set-up, not to AlphaEarth specifically.
Text copied unchanged from `paper/drafts/m3_fallback_D6_DRAFT.md` (drafted 5 Dec 01:40 UTC) except the two times.

**D7 (9 Dec 2026, committed 17:38 UTC (3a1a977), M5; written BEFORE any M5 analysis).** M5 is cut to a no-Earth-Engine
sensitivity on the existing 20 airports. Earth Engine is still unusable (checked 9 Dec at about 17:38 UTC: notebook
"Untitled" reopened in the built-in browser, "Review Terms of Service" dialog and the stored `earthengine
authenticate` error, left unanswered; 16th day). The stratified sample needs WorldCover, slope and runway masks per
airport through Earth Engine, M5's target is 14 Dec and M6 is 18 Dec. So:

- **Not run for this paper (moved to the journal version):** the stratified 40-airport sample (and the optional
  second draw), its supply figures, the per-stratum reporting, the NREL county comparison (the download is not
  reachable from the workspace) and the negative-result check "stratified median below half the 20-airport median".
  The paper keeps saying the 20 airports are busy and mostly urban and not a sample of small airports.
- **Run now, on the 20 airports only**, from files that existed before this deviation
  (`results/followup/airport_supply.csv`, `grid_areas.csv`, `supply_constants.json`, all from 26 Nov), with the
  sensitivity exactly as pre-registered in M5, each assumption varied alone, others at base:
  packing density USPVDB 25th / 75th percentile (base median; the quartiles already in `supply_constants.json`,
  n = 3,472), electrolyser 51 kWh/kg (base 55), grid cutoff 1 / 5 km (base 2).
  Quantity: grid-ready t H2/day per airport = grid-ready km2 x MW/km2 x PVWatts kWh/kW/yr / kWh per kg / 365,
  the same formula as `airport_supply.csv` (`h2_t_per_day_per_km2`), so the base must reproduce
  `\numAirGridHTwoMedian` exactly (check; a mismatch stops the analysis).
  Reported: median across the 20 airports for each variant, and its change from the base median (t/day and %);
  also the median of the per-airport change. Per-stratum reporting is impossible (one non-random group).
- Code: `src/aes/sensitivity.py`; output `results/paper/m5_sensitivity.json` and `.csv`. No pass mark (M5 has none
  for the sensitivity).
- **Known before running:** density and kWh/kg enter the formula as multipliers, so their effect on the median is
  fixed by the constants alone (x q25/median, x q75/median, x 55/51); only the grid cutoff depends on the airports.
  The paper must present density and electrolyser rows as arithmetic consequences, not findings.
- If Earth Engine returns before M6 (18 Dec), M3 still has priority (D6); M5's sample runs only after M3, and this
  deviation is then marked superseded, not deleted.
