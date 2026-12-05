# DRAFT: M3 fallback deviation (D6). APPLIED to FOLLOWUP2.md on 5 Dec 2026 at 20:38 UTC (EE still blocked); kept for the record.

Status: draft written 5 Dec 2026, 01:40 UTC (4 Dec evening run, Toronto). It is **not** part of `FOLLOWUP2.md`
yet. The 5 Dec midday run copies it into `FOLLOWUP2.md` (fixing the time and the EE check line) **only if** Earth
Engine is still unusable at that run, and before any M3 analysis. If Earth Engine works, this file is deleted
and M3 runs as pre-registered. No M3 analysis has been run; the clearing-year rule in FOLLOWUP2 M3 is unchanged.

---

**D6 (5 Dec 2026, HH:MM UTC, M3; written BEFORE any M3 analysis).** M3 is reduced to a stated limitation.
Earth Engine has been unusable since 30 Nov (Colab asks for `ee.Authenticate()` and shows a Terms of Service
dialog the daily task does not answer; last checked 5 Dec at HH:MM UTC). The pre-registered clearing-date analysis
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
