# M6 cut list (drafted 7 Dec 2026, midday run; not applied)

Planning note, not a paper number. Build of commit after 4e54324 + new abstract: 6 pages, body ends on page 5,
references fill the rest of page 5 and all of page 6 (45 entries, all cited). Words per PDF page from
`pdftotext` (measured before the abstract's red-team edits; re-measure): p1 819, p2 945, p3 1006, p4 907, p5 1251, p6 852. Section source word counts (`wc -w`, includes
LaTeX and comments): related 907, results 988, data_methods 583, introduction 497, airports 499, discussion 465,
abstract about 210 words of prose (`wc -w` 251 includes comments).

Target: IGARSS 4-page full paper. Check in the Paper Kit whether references count towards the 4 pages (if a 5th
page for references only is allowed, the body cut halves). Until then assume references count.

## Cuts, in order (largest saving, least loss first)
1. **[APPLIED 8 Dec: 24 cited; body ends on p4, refs on p5]** **References 45 -> about 20-22** (saves about one page). Keep one or two per area: rule siting (2), solar
   mapping (Kruitwagen + 1), foundation models (AlphaEarth + 2-3 others), leakage/spatial CV (Roberts + 1-2),
   PU learning (Elkan), data sources (USPVDB, WorldCover, line layer, Sentinel-2/AlphaEarth dataset, PVWatts,
   DOE, EIA, NREL LCA), hydrogen at airports (2). Everything dropped stays in `refs.bib` and `lit_matrix.csv`
   for the journal version.
2. **[APPLIED 8 Dec: about 360 words by detex; full version in drafts/related_full_journal.tex]** **Related work 907 -> about 350 words.** One sentence per area; drop the per-paper narration.
3. **[APPLIED 9 Dec: about 240 words by detex after red-team fixes; full version in drafts/airports_full_journal.tex; references start on p4, 22 cited]** **Airports section 499 -> about 120 words**: one paragraph (usable 187 / grid-ready 125 km2 for 20
   airports, t H2/day range, upper-bound caveat, line-status dependence) plus a pointer to the results page
   and FOLLOWUP.md. Move the method details (runway band, PVWatts settings, CO2 comparison) to an appendix /
   supplement if the venue allows one, else to the repository.
4. **M4 prevalence subsection**: keep the US-share sentence, the recall-0.5 ratio and the two cautions;
   move the PU paragraph and the Poisson-range detail to the supplement (about 150 words).
5. **Discussion**: "Real prevalence" repeats Results; drop it (about 60 words). Merge "Seeing construction
   early" with the M3 stub in Results so the time-leak evidence appears once.
6. **Introduction**: shorten the contributions list to three items (about 80 words).
7. **Figures**: keep fig_m2_rules and fig_m4_prevalence; the label-efficiency figure is referenced in a comment
   but not included. Decide at M6 whether it replaces fig_m4_prevalence (the headline result has no figure).

Expected total: about 1,100-1,300 body words plus about one page of references, which should reach 4 pages.
Re-measure after each cut with `make` + `pdfinfo main.pdf`.

## Not cut
Pre-registration statement, decision rule, the "matches" result with its interval, the D4 no-slope caveat,
the D6 wording on the time leak, the line-layer caveat (100 kV or more, HIFLD-format copy).

## Added after the 7 Dec red team
- Abstract grew to about 275 words of prose after the red-team fixes (scope of "pre-registered", exploratory
  one-year result, 7 false positives). Check the IGARSS Paper Kit for an abstract limit; trim at M6.
- Reviewer objection to answer in Results (M2), about one sentence: the rule logistic was trained on all farms,
  including the 2019-2021 farms whose post-build grassland label leaks, so on 2022-2024 farms it carries a
  leak-learned grassland weight; part of AlphaEarth's late-farm lead may come from that. AlphaEarth also beats the
  untrained rule count on late farms, which only partly answers it. Use existing numbers from
  `results/paper/m2_result.json` only.
- Title still says "Partly by Seeing Construction"; D6 requires a question or removal at M6 unless M3 runs.
