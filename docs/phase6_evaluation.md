# Phase 6 – Does the ranking hold up in 2020–2021?

Code: `src/evaluation.py`. Run: `python scripts/evaluate.py` (~1 min).
Numbers are from the California run (`outputs/evaluation/summary.md`).

Rankings come unchanged from Phase 5, which used 2016–2019 only. This is the
only phase that reads the 2020–2021 crash-to-site file.

## Set-up

- 2020–2021 crashes are matched to the frozen 2016–2019 sites (Phase 3);
  81.3% match. An unmatched crash is at a place with no 2016–2019 crash, so
  neither method could have picked it.
- Tests from Cheng & Washington (2008):
  - **site consistency**: crashes in 2020–2021 at each method's top 50
    (higher = the method picked places that really are dangerous);
  - **method consistency**: sites the same method picks again in 2020–2021;
  - **total rank difference**: Σ |rank 2016–19 − rank 2020–21| over the top 50.
- **95% intervals** come from a bootstrap that resamples calendar weeks of
  2020–2021 (2,000 replicates, seed 42), so crashes in the same week
  (weather, holidays) stay together.
- "Best possible" = the 50 sites with the most 2020–2021 crashes. No method
  can beat that.

## Main result (decided before looking)

Crashes per year in 2020–2021 at each top 50:

| top 50 picked by | total | major | share of best possible (total) |
|---|---:|---:|---:|
| **EB, major weight 3 (main)** | 4,150 | **1,463** | 71% |
| **raw count** | **4,990** | 1,367 | **86%** |
| EB, major weight 1 | 4,671 | 1,330 | 80% |
| raw minor + 3 × major | 4,335 | 1,466 | 75% |

Differences (bootstrap 95% interval):

- **Total crashes: EB is worse than the raw count**, by −839 per year
  (−985 to −702). That holds for weight 1 as well (−319; −379 to −261).
- **Major crashes: EB is better**, by +97 per year (58 to 134).
- On the weighted measure EB was built for (minor + 3 × major), EB still loses
  to the raw count (−646; −842 to −465).

Method consistency: raw count 26 of 50, EB 22 of 50. Total rank difference:
raw 4,745, EB 138,810. The EB figure is dominated by a few sites that
dropped to almost no crashes (next section).

**So the claim "EB finds blackspots that stay bad better than raw counts"
is not supported here.** The EB list catches more severe crashes but fewer
crashes overall.

## Why: the data changed under the ranking

**1. Coverage shifted between sources.** Matched crashes per year,
2020–21 against 2016–19: **Source1 × 2.88, Source2 × 0.52**, Source3 × 1.69.
Both top-50 lists are mostly Source2 sites (Source2 records many more
severity 3–4 crashes), so all of them "lose" crashes in 2020–2021. Compared
with what each site would have if each of its sources followed that
source's statewide change, both lists land at about the same place: EB
0.78, raw 0.80 of trend. The remaining ~20% drop is regression to the mean,
plus places where Source2 lost coverage. It hits both lists about equally.

**2. Some EB picks lost their crashes to a road renaming.** The sites only EB
picked are even more Source2-heavy (Source2 crashes after/before: 0.26,
against 0.41 for raw-only sites). Looking at the crashes cell by cell (the
statistical review, `docs/statistical_review.md`) showed what happened to
the worst cases:

| site | 2016–19 | 2020–21 per year | what happened |
|---|---|---:|---|
| MANCHESTER AVE, South Gate (street stretch) | 77/yr, 99% Source2 | 0 | from 2019 Source2 (and Source1) name the same road FIRESTONE BLVD: 149 crashes in that cell in 2020–21 |
| WHITTIER BLVD, Whittier (street stretch) | 77/yr, 99% Source2 | 6.5 | from 2019 Source2 names these crashes I-605 (the interchange next to it), so they move to a freeway site |
| SKIRBALL CENTER DR, LA (intersection) | 87/yr, 93% Source2 | 8 | matched by distance, not name: Source2 simply records far fewer crashes there |

Street stretches are keyed by (street name, cell), so when a source renames a
road its crashes stop matching the site. These are not road improvements;
a road does not go from 77 crashes a year to 0. Their 95–99% "major" share
is what the 3× weight rewards.

**How much this matters:** counting by location only (every 2020–21 crash in
each site's circle or cell, whatever its road name; `location_only.csv`):

| | strict (name-based) | location only |
|---|---:|---:|
| EB total / raw total | 4,150 / 4,990 | 5,926 / 6,474 |
| EB − raw, total | −840 (−17%) | −548 (−8%) |
| EB − raw, major | +96 | +263 |

The location-only count is a loose upper bound (a cell can also hold a
freeway). Either way EB is behind on total and ahead on major crashes; the
renaming makes the strict comparison about 300 crashes a year harsher on EB.

**Is EB's major-crash advantage real, or just more Source2 sites?** Within
one source it holds: in Source2 records the EB sites have a 0.70 major
share against 0.56 at the raw-count sites, and in Source3 0.72 against 0.55
(`major_by_source.csv`). EB's list has fewer Source2 crashes (3,545 vs
4,084) but more major ones (2,476 vs 2,281).

**3. It was visible inside 2016–2019.** 5 of the EB top 50 had a 2019 count
below 25% of their 2016–18 yearly rate, against 0 of the raw top 50 (and
287 of 74,607 sites overall, counting only sites with ≥ 12 crashes a year).

## Post-hoc check (exploratory, not a clean test)

**Found after looking at 2020–2021, so optimistic.** A continuity screen
that uses only before-period data: drop sites whose 2019 count is below
25% of their earlier yearly rate (sites with ≥ 12 crashes a year). Then
rank again.

| | total | major |
|---|---:|---:|
| EB, screened | 4,301 | 1,513 |
| raw count, screened | 4,990 | 1,367 |
| difference (95% interval) | −688 (−819 to −567) | **+147 (110 to 186)** |

The screen helps EB a little, but it does not change the conclusion. A
proper test of this rule would need a new period (e.g. 2022).

## Other robustness checks

- **Before period cut at Aug 2019** (the Source1 surge starts in
  Sep 2019): the EB top 50 keeps 47 of 50 sites, but does worse in
  2020–2021 (3,857 total). The surge months are not what drives the main
  result.
- **Severity weight 1** (no extra weight on major): closer to the raw count,
  still behind on total (−319/yr).
- **Not done:** re-running phases 3–6 for the alternative site radii and
  cell sizes of Phase 3. A full refit takes ~10 min per variant. Phase 3
  showed the site structure moves by at most ±11%.

## How to read this (for the slides and viva)

1. **At the very top, raw counts are already reliable.** The top-50 sites
   have 75–330 crashes a year; Poisson noise on that is under 10%. EB's
   shrinkage is built for small counts, and Phase 4's split check shows it
   does help there (e.g. interchanges with 1–3 crashes). For a top-50 list
   in a large state, the noise EB removes is small.
2. **"Excess over expected" and "most crashes next year" are different
   questions.** EB ranks sites by how much worse they are than similar
   sites, which is the right question for *where a fix will help most*.
   Site consistency asks *where the most crashes will be*, which favours the
   raw count by construction.
3. **Severity weighting needs a stable severity field.** In US Accidents,
   severity is traffic delay and depends on the source. With weight 3, EB
   catches 7% more major crashes than the raw count (and the advantage holds
   within one source), but it is also more exposed to data artefacts.
4. **Data-quality checks must come before ranking.** A continuity check on
   the last before-year would have caught the renamed sites using
   before-period data alone. A site definition by location rather than by
   road name would avoid the problem altogether.
