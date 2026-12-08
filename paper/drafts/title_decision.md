# Title decision draft (8 Dec 2026, 7 Dec evening run; not applied)

FOLLOWUP2 D6: the title's "partly by seeing construction" becomes a question or is dropped at M6 unless M3 runs.
M3 has not run (Earth Engine blocked since 30 Nov). The decision is made and recorded at M6 (18 Dec); if M3 runs
before then, revisit. Planning note; numbers quoted are existing macros in `paper/numbers.tex`.

Current: *Satellite Embeddings Learn Where Solar Farms Will Be Built, Partly by Seeing Construction: A
Pre-Registered Test of AlphaEarth for Solar Siting Near Airports*

Problems with the current title, from the results we have:
- "Learn where ... will be built" is stronger than the evidence: AlphaEarth with 100 labels *matched* Sentinel-2
  with 1,000; it only matched simple rules at 1,000 labels (M2 interval -0.0004 to 0.092 just includes 0) and
  lost to them with 100 labels; at the US share of solar land, about 1 in 134 points flagged at the strict
  (95%-precision) threshold is solar, with wide uncertainty and on land like our negatives.
- "Partly by seeing construction" asserts the leak, which D6 forbids.
- Long (23 words); IGARSS titles are usually shorter.

## Options
A. **Do Satellite Embeddings See Solar Farms Before They Are Built? A Pre-Registered Test of AlphaEarth for
   Solar Siting** (question form; keeps the leak as the open question; drops "near airports", which would shrink to
   one paragraph after the planned cut 3).
B. **Few Labels, Possible Early Clearing and Rare Positives: A Pre-Registered Test of AlphaEarth Embeddings for Solar
   Farm Siting** (names the three themes; "possible" keeps it within D6).
C. **AlphaEarth Embeddings for Solar Farm Siting: Label Efficiency, Rule Baselines and a Possible Time Leak**
   (descriptive; "possible" fits D6).

## Recommendation
B or C. A puts the question we could not test in the headline, so a reviewer will expect an answer the paper
does not give. B (with "Possible", as required by D6) foregrounds what the paper actually shows (matching with 10x fewer labels, the rule
comparison, prevalence) and keeps the leak as one of three themes. Aboud's call; apply at M6.
If M3 runs before 18 Dec and finds a clear effect either way, a declarative title becomes possible again.
