# Code walkthrough (for the viva)

Read this with the code open. Files are in the order the pipeline runs them
(`scripts/run_pipeline.py`). For each: what it does, the lines that matter,
and the questions you are likely to get.

---

## 0. `src/config.py`, `config/config.yaml`

- `load_config()` reads the YAML, lets `STATE=TX` override the state, turns
  every path into an absolute path under the project root, then `_check()`.
- `_check()` refuses a config where the before period does not end before
  the after period (that would leak test data), or where severity groups do
  not cover levels 1–4 exactly once.
- **Q: Why a config file?** Every choice (radii, periods, weights, seeds) is
  in one place, visible and changeable without touching code.

## 1. `src/loader.py` – reading 3 GB safely

- `pd.read_csv(..., chunksize=500_000, usecols=...)`: reads the CSV in pieces
  and only the needed columns, because the laptop has 7.7 GB of RAM.
- Each chunk is filtered to the state (`chunk[chunk["State"] == state]`)
  before it is kept, so only ~23% of rows stay in memory.
- Booleans: `.eq("True")` (the CSV stores them as text). Dates:
  `to_datetime(format="ISO8601", errors="coerce")`, so a bad date becomes NaT
  instead of crashing the run.
- Cache: the state's rows go to `<STATE>_raw.parquet` with a small JSON file
  that records which columns were read; if the config changes, the cache is
  rebuilt.
- **Q: Why parquet?** Typed, compressed, read in seconds instead of minutes.

## 2. `src/preprocessing.py` – cleaning (`clean()`)

Each step removes rows and logs how many (the "funnel"):

1. unparseable time, 2. missing severity, 3. coordinates outside the
   state's box (bad geocodes), 4. duplicate IDs,
5. **near-duplicates**: same minute and same point rounded to 4 decimals
   (~11 m) = the same crash logged twice. 116,929 rows in CA.

Then it adds `Year`, `Hour`, `DayOfWeek` (Monday = 0), `period` (before /
after / outside) and `Street_norm` (upper case, "STREET" → "ST" etc.), so
"Main Street" and "MAIN ST" are one street.
- **Q: Why remove near-duplicates?** A duplicated crash would count twice
  at a site and inflate its rank. Checked: 98% of the pairs share the exact
  second, severity and street.

## 3. `src/sites.py` – crashes → sites

- `make_projection()`: converts lat/lng to metres (azimuthal equidistant
  projection centred on the state) so distances like 76 m are real metres.
- `road_keys()`: freeway or street? `FREEWAY_RE` matches "I-5", "US-101",
  "SR-60", "... FWY", bridges. For freeways it drops the direction ("I-5 N"
  and "I-5 S" are one road).
- `leader_cluster(x, y, radius)`: **the core grouping**.
  1. count, for every flagged crash, how many others are within the radius;
  2. take the densest point as a centre; claim all unclaimed crashes within
     the radius; put the centre at their mean;
  3. repeat until none are left.
  It cannot chain (each cluster is at most one circle), unlike DBSCAN, which
  joins crashes every few metres along a freeway into one 10 km "site".
- `build_sites()`: makes intersection centres (street crashes flagged
  junction/signal/stop, 76 m) and interchange centres (freeway crashes,
  150 m). Raises an error if it sees any non-2016–19 row: **no leakage by
  construction**.
- `assign_sites()`: every crash goes to the nearest centre of *its own
  class* within the radius (a freeway crash never joins a street junction:
  grade separation), otherwise to a 500 m cell: `np.floor(x / 500)`.
  Street stretches are keyed by (name, cell), freeway stretches by cell only
  (freeway names have aliases).
- `match_to_sites()`: the same rules for 2020–21 crashes; anything that does
  not hit a 2016–19 site stays unmatched.
- **Q: Why 76 m?** The Highway Safety Manual's 250 ft intersection influence
  area. **Q: Did you test other values?** Yes, 50/100 m, 100/250 m, 300/1000 m
  cells: site count moves at most ±11%.

## 4. `src/model.py` – expected crashes

- `design_matrix()`: dummy columns for site type and road class (most common
  level is the baseline, rare levels folded in), plus shares such as
  "share of crashes flagged Signal"; constant columns are dropped.
- `fit_counts()`: one model by maximum likelihood with L-BFGS. For NB, α is
  bounded ≥ 1e-6 so it cannot go negative; it starts from the Poisson
  solution. `offset = log(years)` makes μ "crashes over 3.78 years".
- `lr_test_alpha()`: LR = 2(llNB − llPoisson); p-value halved because α = 0
  is on the edge of its range.
- `pearson_dispersion()`: Σ(y − mean)²/variance / df; ≈1 if the model's
  variance fits. Poisson: 26–92, NB: 3–7.
- `split_validation()`: fit on 2016-03..2017, compute EB, predict 2018–19,
  score with Poisson deviance after one scale factor (reporting grew). Then
  a grid search over α picks the value that predicts best:
  `best = min(grid, key=lambda a: deviance(eb_mean(kf, mu, a)))`.
- `fit_major_share()`: binomial GLM for the share of major crashes, then the
  beta-binomial strength m by a 1-D search.
- **Q: Why not the zero-truncated NB?** Fitted and reported; α ran to
  infinity on 3 of 4 site types, so μ was not identified.

## 5. `src/eb.py` – the formula (10 lines that matter most)

```python
a = 1.0 / alpha            # Gamma prior shape
b = 1.0 / (alpha * mu)     # Gamma prior rate
eb = (a + k) / (b + 1.0)   # posterior mean = w*mu + (1-w)*k, w = 1/(1+alpha*mu)
```
`eb_weight(mu, alpha) = 1/(1+alpha*mu)`, `eb_variance = (1-w)*EB`.
If α = 0 (Poisson, no difference between sites), EB = μ.

## 6. `src/ranking.py` – the score

```python
p_post   = (m*p0 + k_major) / (m + k)        # EB share of major crashes
eb_major = eb_total * p_post
excess_major = eb_major - mu*p0
excess_minor = (eb_total - eb_major) - mu*(1 - p0)
score = excess_minor + weight * excess_major   # weight = 3 from the config
```
- `rank_by()`: sorts by the score, ties broken by raw count and then site ID,
  so the order is identical on every run.
- `refuse_sample_mode()`: no ranking on thinned data (it changes α).

## 7. `src/evaluation.py` – the test on 2020–21

- `after_counts()`: per site, 2020–21 crashes (total, major, Source2).
- `site_consistency()`: sum of 2020–21 crashes at a top-50 list.
- `total_rank_difference()`: Σ |rank 2016–19 − rank 2020–21|.
- `week_block_bootstrap()`: builds a week × site table of counts, then each
  replicate picks 104 weeks with replacement and sums them; the same weeks
  are used for every list, so the difference is paired.
- `source_trend()`: what each site would have if each of its sources
  followed its statewide change (Source1 ×2.88, Source2 ×0.52).
- `continuity_flag()`: 2019 count below 25% of the earlier rate (post-hoc).
- `area_counts()`: location-only counts (ignores road names).
- `major_by_source()`: major share within one source.

## 8. Outputs: `src/maps.py`, `src/reports.py`

- `top50_map()`: folium map; circles for junctions, 500 m squares for
  stretches, numbered markers, a red ring for the data warning, the raw-count
  list as a second layer.
- `site_sheet()`: one A4 page per site with matplotlib; the notes come from
  `site_notes()`, fixed rules (e.g. "night share > 1.3 × similar sites")
  that say what to check, not why crashes happen.

## 9. `scripts/` and tests

- Each `scripts/*.py` is one phase: load inputs, call `src/`, write outputs.
- `run_pipeline.py` runs them in order as separate processes.
- `tests/`: 76 tests. Unit tests use small hand-made inputs with known
  answers (e.g. the NB recovers α = 1.0 from simulated data; EB = 8 in the
  worked example). `test_pipeline.py` runs everything on synthetic data.

---

## Likely viva questions, short answers

- **Why not rank by count?** A site with an unlucky year looks dangerous and
  then "improves" on its own; EB corrects for that by weighting the count
  against what similar sites have.
- **What does w mean?** How much to trust the model: large when the site has
  little data (small μ) or sites are alike (small α).
- **How did you handle no traffic volume?** Not invented. Sites are compared
  only with similar sites (type, road class as a stand-in); stated as the
  main limitation; the India design shows how toll counts would fix it.
- **Did you use 2020–21 anywhere in the model?** No. Sites, model, α and
  ranking use 2016–19; only `evaluate.py` reads 2020–21.
- **EB lost on total crashes. Is EB wrong?** At the top, counts are large and
  EB changes little; the difference came from the excess criterion,
  severity weighting and data changes (sources, renamed roads). EB still
  caught more major crashes, also within one source.
- **Where did you use AI?** Claude Code drafted code, tests and docs phase
  by phase; I reviewed, ran and checked each phase (README "Tools and AI
  assistance").
