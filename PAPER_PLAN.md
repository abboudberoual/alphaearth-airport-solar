# Paper plan: from results page to a publishable paper

Started 29 Nov 2026. Owner: Aboud Beroual. Daily work is done by the scheduled task "AES daily paper sprint" following `ops/prompts/daily-paper.md`; progress is logged in `paper/LOG.md`.

## Working title and claim
**"Satellite embeddings learn where solar farms will be built, partly by seeing construction: a pre-registered test of AlphaEarth for solar siting near airports."**

Main contribution (to be confirmed by M3): with AlphaEarth embeddings, a linear model needs about 10× fewer labelled examples than Sentinel-2 features. But part of its skill comes from land already being cleared before a farm opens, a time leak that also affects other "predict where X gets built" studies. Second contribution: an open, reproducible estimate of grid-ready land and clean-hydrogen potential around US general-aviation airports.

## Target venue (verified in M0, never assumed)
1. First choice: Climate Change AI workshop at ICLR 2027, if announced (4-page papers; mixed results welcome).
2. Fallbacks: IGARSS 2027; an AIAA regional student conference (hydrogen-aviation framing).
3. Later: a journal version (e.g. *Remote Sensing*, *Applied Energy*) once M5 is done.

### Verified on 30 Nov 2026 (official pages)
| Venue | What is known | Key dates | Source |
|---|---|---|---|
| CCAI workshop at ICLR 2027 | **Not announced.** No climate workshop named on the ICLR 2027 pages; climatechange.ai/events could not be fetched. ICLR 2027 is 26-30 April 2027, California. | ICLR workshop acceptances 7 Dec 2026; suggested workshop paper deadline 1 Feb 2027 (each workshop sets its own) | https://iclr.cc/Conferences/2027/CallForWorkshops |
| IGARSS 2027 | Reykjavík, 11-16 July 2027. Full paper = 4 pages (in IEEE Xplore, eligible for the Student Paper Competition); or a 400-600-word abstract (not in Xplore). Template only in the portal's Paper Kit. | Portal opened 10 Nov 2026; **final submission deadline 11 Jan 2027**; notification 12 Mar 2027 | https://2027.ieeeigarss.org/call_for_papers.php |
| AIAA Region I Student Conference 2027 | WPI, Worcester MA, 20-21 March 2027. Ontario is in Region I. All authors must be AIAA student members. Abstract ≤ 1,000 words; paper ≤ 11 pages, AIAA format; undergraduate and graduate categories. | **Abstract 15 Jan 2027**; manuscript 17 Feb 2027 (23:59 US Eastern) | https://aiaa.org/events/2027-region-i-student-conference/ |

**Decision (M0):** write to the IGARSS 4-page full-paper format now (`paper/`, IEEEtran conference class as a stand-in until the Paper Kit is downloaded), since it is the only confirmed venue whose deadline fits the 22 Dec submission-ready date. Re-check CCAI after 7 Dec; if a CCAI ICLR 2027 workshop appears, move the same sections into its template and check both venues' dual-submission rules before submitting to both. The AIAA route needs a paid student membership, so it is Aboud's call.

## Milestones
Schedule compressed on 29 Nov: two runs a day (12:37 and 20:37 Toronto); M1 (literature) runs in parallel with M2–M4, with literature as the default work whenever an analysis is blocked.

Each milestone is pre-registered in `FOLLOWUP2.md` **before** its analysis runs: question, method, pass mark, what counts as a negative result.

| # | Milestone | Done when | Needs Earth Engine | Target |
|---|---|---|---|---|
| M0 ✅ (30 Nov) | Venue and skeleton | Venue deadlines verified from official pages and written here; LaTeX skeleton in `paper/` (venue template); `FOLLOWUP2.md` with M2–M5 pre-registered | no | 30 Nov |
| M1 ✅ (4 Dec) | Literature review | ≥ 40 references in `paper/refs.bib`, every DOI/URL checked to resolve; related-work section drafted. Areas: GIS rule-based solar siting (MCDA/AHP); mapping solar farms from satellites (Kruitwagen et al. 2021); satellite foundation-model evaluations (AlphaEarth, Prithvi, Clay, SatCLIP…); time leakage and spatial CV in remote sensing; hydrogen aviation and airport energy | no | 4 Dec |
| M2 ✅ (3 Dec, without slope: FOLLOWUP2 D4) | Rule-based baseline | "Flat, open, near a line" rule set and a logistic model on rule features scored on the same state folds as AlphaEarth; table + figure; result reported whichever way it goes | partly (slope, distance to lines per point) | 5 Dec |
| M3 (reduced by FOLLOWUP2 D6, 5 Dec: EE blocked; clearing-date test moved to the journal version unless EE returns before 18 Dec) | Measure the time leak | Clearing date per farm from an NDVI / bare-soil time series; results grouped by "cleared before / after the embedding year"; headline finding confirmed or refuted | yes | 8 Dec |
| M4 ✅ (2 Dec) | Realistic evaluation | Precision at a realistic share of solar land, and a positive-unlabelled variant; recall at 95 % precision restated | no (uses existing samples) | 9 Dec |
| M5 (reduced by FOLLOWUP2 D7, 9 Dec: EE blocked; sensitivity done on the 20 airports, stratified sample and NREL comparison moved to the journal version) | More airports + sensitivity | Stratified sample of public-use airports (urban/rural × region, size set in FOLLOWUP2 within the free quota); supply recomputed; sensitivity of t H2/day to packing density, electrolyser kWh/kg, grid-distance cutoff; compare with NREL technical-potential data where available | yes | 14 Dec |
| M6 | Full draft | 4-page paper + appendix; all figures from code (matplotlib, PDF); every number generated by a script into `paper/numbers.tex` | no | 18 Dec |
| M7 | Red team and reproducibility | Independent review agent checks every claim and number against `results/`; clean-clone rerun of the no-EE parts; supervisor feedback incorporated | no | 21 Dec |
| M8 | Submit | Submitted; arXiv preprint (if venue allows); results page gains a "Paper" section | no | submission-ready 22 Dec; submit at the venue deadline |

## Things only Aboud can do (the daily task will remind, never do these for you)
- Ask your NSERC supervisor to read the draft and consider co-authoring (by 4 Dec).
- Check the Earth Engine quota page: the project showed "restricted mode" on 26 Nov. M3 and M5 need compute.
- Create an OpenReview account early if the venue uses it (CCAI notes creation can take up to two weeks).
- Keep the Claude desktop app open in the evening so the daily task can drive Colab.

## Rules (unchanged from the start of the project)
Never invent numbers. Pre-register before running. Report negative results. Plain language. Free Earth Engine tier.
