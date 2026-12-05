# Accident Blackspot Ranking with Empirical Bayes

Case 3 of the AI/ML case study: *which accident blackspots should we fix first?*

A road authority can redesign 50 locations. Ranking sites by how many crashes
they had last period sends money to sites that were simply unlucky, because
their counts drop back towards normal on their own (regression to the mean).
This project ranks California sites with the Empirical Bayes (EB) method used
in road safety engineering, on 2016–2019 data. It then tests on 2020–2021
whether that ranking picks better sites than a plain crash count.

**Short answer:** EB's top 50 caught **7% more major crashes** in 2020–2021
than the raw-count top 50, but **17% fewer crashes overall** (8% fewer when
sites are matched by location instead of road name). The main reason was not
the method but the data. One reporting source halved and another tripled
after 2019, and the same source renamed some roads, which moved their crashes
to other sites. Details in [Results](#results); the statistical review is in
`docs/statistical_review.md`.

All numbers below come from the scripts in `scripts/`; none are typed in by
hand.

## Data

- **Source:** [US Accidents (2016–2023)](https://www.kaggle.com/datasets/sobhanmoosavi/us-accidents)
  by Sobhan Moosavi et al., CC BY-NC-SA 4.0. About 7.7M records, ~3 GB as CSV.
- **State:** the panel has not assigned one, so **California (CA)** is used as a
  working assumption. Change it in `config/config.yaml` or with the `STATE`
  environment variable.
- **Periods:** ranking uses 2016–2019 only. 2020–2021 is used only to evaluate
  the ranking (one script, `evaluate.py`, reads it).

Getting the CSV: `kaggle auth login` once, then the pipeline downloads it
(`scripts/download_data.py`, ~650 MB zip). Or download it by hand from the
Kaggle page and put `US_Accidents_March23.csv` in `data/raw/`. Kaggle
credentials and data are in `.gitignore`.

## Quick start (4 commands)

Windows (cmd or PowerShell):

```bash
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\kaggle auth login                # once; or put the CSV in data/raw/ by hand
.venv\Scripts\python scripts/run_pipeline.py   # downloads if needed, then runs every phase (~20 min)
```

Linux/macOS: the same with `.venv/bin/` instead of `.venv\Scripts\`.
To reproduce the exact numbers, install `requirements-lock.txt` (exact
versions used) instead of `requirements.txt`. The data file is the Kaggle
"March 2023" release (`US_Accidents_March23.csv`); random seeds are fixed in
the config (`random_seed: 42`).

**Tests:** `pytest` (76 tests, ~3 min). `pytest -m "not slow"` skips the
end-to-end test, which runs the whole pipeline on a small synthetic dataset
in a temporary folder and checks that the real outputs are not touched.

### Running steps one at a time

`python scripts/run_pipeline.py --list` shows the steps. `--from model`
starts at a step and `--only rank` runs one. Each step is also a script:

```bash
python scripts/run_eda.py       # Phase 2: load + clean the state, EDA figures and tables
python scripts/build_sites.py   # Phase 3: group crashes into sites (add --sensitivity for variants)
python scripts/fit_model.py     # Phase 4: Poisson vs NB, alpha check, severity share (~10 min)
python scripts/rank_sites.py    # Phase 5: EB ranking, top 50 EB vs raw count (seconds)
python scripts/evaluate.py      # Phase 6: test both top 50s on 2020-2021 (~1 min)
python scripts/make_maps.py     # Phase 7: top-50 map
python scripts/site_reports.py  # Phase 8: one-page sheets for the top 3 sites
```

The first run reads the 3 GB CSV in chunks (several minutes) and caches the
state's rows to `data/processed/<STATE>_raw.parquet`. `loading.sample_frac`
in the config gives a quick development run of phases 2–4; ranking refuses
to run on sampled data, because thinning the counts changes every EB weight.

## Deliverables

| deliverable | file |
|---|---|
| Top-50 map (interactive; raw-count top 50 as a second layer) | `outputs/maps/top50_map.html` |
| Top-50 map (static, for slides) | `outputs/figures/15_top50_map.png` |
| Top-50 list with data warnings | `outputs/rankings/top50_final.csv` |
| EB top 50 vs raw-count top 50 on 2020–2021 | `outputs/evaluation/summary.md`, figures 13–14 |
| One-page sheets, top 3 sites | `outputs/site_reports/top_sites.pdf` |
| Indian highway design | `docs/india_highway_design.md` |
| Slides (15, with speaker notes) | `presentation/Accident_Blackspots_Case3.pptx`; rebuild with `cd presentation && npm install && node build_deck.js` |
| Statistical review (14 checks) and viva example | `docs/statistical_review.md` |
| Code walkthrough, file by file | `docs/code_walkthrough.md` |

## Method

1. **Clean** (Phase 2): 1,741,433 CA rows → 1,624,504. 116,929 near-duplicates
   (same minute, same point, almost all from one source) are removed.
2. **Sites** (Phase 3, `docs/phase3_sites.md`): intersections (76 m, the HSM
   250 ft rule) and freeway interchanges (150 m) are found by clustering crashes
   flagged as junctions/signals. Leader clustering is used instead of DBSCAN,
   which chains crashes along freeways into clusters many km long. All other
   crashes go to 500 m road stretches. Freeway and street crashes never share a
   site. Sites are built from 2016–2019 only and then frozen.
3. **Expected crashes** (Phase 4, `docs/phase4_model.md`): Poisson vs negative
   binomial (NB), one model per site type, one row per site, offset
   log(3.78 years), site attributes only (no traffic volume exists in the
   data). How strongly EB shrinks (α) is checked by letting 2016-03..2017
   predict 2018–2019, inside the ranking period.
4. **EB ranking** (Phase 5, `docs/phase5_ranking.md`):
   `EB = w·μ + (1−w)·K`, with `w = 1/(1+αμ)`. Severity is handled with a second
   EB step for the share of major crashes (beta-binomial), so that
   `EB_major = EB_total × p_post`. Score = excess minor + 3 × excess major,
   where excess = EB − expected.
5. **Evaluation** (Phase 6, `docs/phase6_evaluation.md`): 2020–2021 crashes at
   each top 50 (site consistency), the same method rerun in 2020–2021 (method
   consistency), total rank difference (Cheng & Washington 2008), and a 95%
   bootstrap that resamples calendar weeks.
6. **Outputs** (Phases 7–8): the map and the site sheets
   (`docs/phase8_site_reports.md`).

## Results

### The data shifted between sources

Crashes per year in CA, after cleaning:

| year | Source1 | Source2 | Source3 | total |
|---|---:|---:|---:|---:|
| 2016 | 34,032 | 105,852 | 38 | 139,922 |
| 2017 | 35,400 | 113,907 | 2,781 | 152,088 |
| 2018 | 34,806 | 116,178 | 4,997 | 155,981 |
| 2019 | 106,714 | 89,452 | 15,317 | 211,483 |
| 2020 | 183,679 | 57,287 | 16,968 | 257,934 |
| 2021 | 231,206 | 70,802 | 5,587 | 307,595 |

Source2 records far more severity 3–4 crashes than Source1, whose share of
severity 3–4 falls to 0.4% in 2021. So "severity" depends on who reported
the crash. This shapes every result below.

### Sites

74,607 sites from 659,473 crashes (2016–2019):

| type | sites | share of crashes | median crashes |
|---|---:|---:|---:|
| interchange | 6,269 | 41.1% | 23 |
| freeway stretch | 14,469 | 26.0% | 2 |
| street stretch | 39,345 | 18.8% | 1 |
| intersection | 14,524 | 14.1% | 2 |

48.5% of sites have exactly one crash. 81.3% of 2020–2021 crashes fall on a
2016–2019 site. Changing the radii or the cell size moves the site count by
at most ±11%.

### Poisson vs negative binomial

| site type | Pearson dispersion, Poisson | Pearson dispersion, NB | α used for EB |
|---|---:|---:|---:|
| interchange | 92.0 | 4.0 | 0.26 |
| intersection | 25.6 | 3.1 | 1.25 |
| freeway stretch | 64.9 | 3.2 | 2.23 |
| street stretch | 31.3 | 7.0 | 1000 (no shrinkage) |

- **NB wins everywhere** (LR test p < 0.0001, better held-out likelihood).
- **The zero-truncated NB**, the textbook choice for sites built from crashes,
  **breaks down** (α → ∞) on 3 of the 4 types. The counts have a heavier tail
  than any NB can describe.
- The **split check** sets α by type. It shows strong regression to the mean at
  interchanges: sites with 1 crash in 2016–17 had 3.6 on average in 2018–19;
  the raw count predicted 1.2, EB 4.2. For street stretches, any shrinkage
  made predictions worse, so EB there equals the count.

### Ranking (2016–2019)

The **EB top 50 and the raw-count top 50 share 33 sites.** What moves the
other 17:

| ranking | overlap with raw top 50 |
|---|---:|
| EB estimate only | 48 |
| EB minus expected, weight 1 | 41 |
| final: excess with major weight 3 | 33 |

At the top, shrinkage hardly matters: these sites have hundreds of crashes,
so EB trusts their counts (weight on the model 0.00–0.28). The differences
come from comparing each site with similar sites, and from severity. Weights
2–5 give almost the same list (47 of 50).

Top 5 (EB): the Bay Bridge approach / I-80 (San Francisco, 1,227 crashes),
I-105 interchange (Paramount), I-605 & I-5 (Downey), I-105 & Harbor Fwy (Los
Angeles), CA-110 & I-10 (Los Angeles). 44 of the 50 are in the Los Angeles
area.

### Evaluation on 2020–2021

Crashes per year at each top 50:

| top 50 picked by | total | major | share of best possible (total) |
|---|---:|---:|---:|
| EB, major weight 3 (main) | 4,150 | **1,463** | 71% |
| raw count | **4,990** | 1,367 | **86%** |
| EB, major weight 1 | 4,671 | 1,330 | 80% |

- **Total:** EB − raw = −839 per year (95% interval −985 to −702).
- **Major:** EB − raw = +97 per year (58 to 134).
- **Method consistency** (same top-50 sites picked again in 2020–2021):
  raw 26, EB 22.

**Why EB lost on total crashes:**

1. Both lists are mostly Source2 sites, and Source2 halved (×0.52) while
   Source1 tripled (×2.88). Compared with each site's own source trend, both
   lists fall to about 0.8; that drop is regression to the mean, and it hits
   both equally.
2. Some EB picks lost their crashes to a road renaming. Manchester Ave
   (South Gate) went from 77 crashes a year to 0, because from 2019 the
   sources call the same road Firestone Blvd (149 crashes in that cell in
   2020–21). Street stretches are keyed by name, so those crashes no longer
   matched. 5 of the EB top 50 had already fallen below 25% of their usual
   rate in 2019, against 0 of the raw top 50.
3. Counting by location instead of road name narrows the gap to −548 a year
   (−8%), with EB +263 on major crashes. Either way EB is behind on total
   and ahead on major crashes. Within one source the major-crash advantage
   holds (Source2 major share 0.70 vs 0.56), so it is not just more Source2
   sites.
4. A continuity screen built from that observation (post-hoc, so
   optimistic) improves EB but does not change the verdict: −688 total,
   +147 major per year.

### What this means for the road authority

- **The 33 sites on both lists are the solid core.** Every method agrees, and
  they stayed high in 2020–2021.
- **Use EB to choose between the remaining candidates**, because it asks the
  right question (how much worse than similar sites, i.e. where a fix would
  help most), and it catches more severe crashes. Use it **only after a data
  continuity check**: a site whose crash reports stop suddenly is a data
  question (a renamed road, lost coverage), not a safety one.
- **Do not weight by severity unless severity means injury.** Here it is
  traffic delay and depends on the source.
- At this scale (75–330 crashes a year per top site) Poisson noise is small,
  so EB's shrinkage matters less at the top than in textbook examples. It
  matters much more for small sites (Phase 4 split check) and on roads with
  less traffic.

## Limitations

- **No traffic volume.** "Expected" compares a site with others of the same
  type and attributes, not with others carrying the same traffic. A busy
  freeway looks worse than a quiet one for that reason alone. The Indian
  design (`docs/india_highway_design.md`) shows how toll counts would fix
  this.
- **No road network.** Junctions come from crash flags, so a junction with no
  flagged crash is treated as a road stretch. Stretches are grid cells, not
  true road lengths, and freeway names have aliases (I-105 = Glenn Anderson
  Fwy).
- **Severity is delay, not injury,** and depends on the source.
- **The data changed between periods** (sources, coverage). The evaluation
  measures "crashes recorded at the site", which mixes road safety with
  reporting.
- **Street stretches are keyed by road name,** so a source renaming a road
  moves its crashes to another site. The location-only check measures the
  effect (−17% becomes −8%).
- **The truncated NB could not be used,** so μ is biased upwards for
  low-count sites. This barely affects the top 50. The ordinary NB still
  leaves Pearson dispersion of 3–7, so the prior is only an approximation.
- **μ uses attributes computed from the crashes** (shares flagged
  Stop/Signal/...). Re-ranking with site type and road class only keeps 47
  of the 50 sites.
- **The major-crash weight (3) is a judgement,** not derived from crash
  costs, because severity is delay. It is configurable, and 1/2/3/5 are
  reported.
- **Post-hoc screen.** The continuity check was designed after looking at
  2020–2021, so its result is exploratory.
- **Not done:** re-running the ranking and evaluation for the alternative site
  radii (each refit takes ~10 min). Only the site structure was checked
  (±11%).
- **One state, one split.** The results are for California 2016–2019 →
  2020–2021, which also includes the COVID-19 traffic changes of 2020.

## Assumptions

| # | Assumption | Why |
|---|---|---|
| A1 | State = CA until the panel assigns one | The assignment says to assume and continue |
| A2 | `Severity` measures traffic delay, not injury | Dataset documentation. Severity weights are a stated choice and are sensitivity-tested |
| A3 | No traffic volume, so no crash rates per vehicle-km | Not in the data. Site type and attributes are used instead, and this is a stated limitation |
| A4 | Sites: intersections 76 m (HSM 250 ft), interchanges 150 m, stretches = 500 m grid cells | The site count moves by at most ±11% across variants (`docs/phase3_sites.md`) |
| A5 | Same minute + same point (~11 m) = one crash | 98% of these share the exact second, severity and street, and come from one source. 116,929 rows (6.7%) dropped (`docs/phase2_findings.md`) |
| A6 | Coordinates outside a rough state box are bad geocodes | Removes rows tagged with the wrong state; boxes in `config.yaml` |
| A7 | Sites are defined from 2016–2019 only, then frozen | No 2020–2021 data in site definitions; the unmatched share is reported |
| A8 | Expected crashes: ordinary NB per site type, offset log(3.78 years); α calibrated per type on a split inside 2016–2019 | The zero-truncated NB degenerates on 3 of 4 types (`docs/phase4_model.md`) |
| A9 | Severity: EB_major = EB_total × EB major share (beta-binomial); score = excess minor + 3 × excess major; weights 1, 2, 3, 5 tested | A weighted count is not Poisson; separate minor/major models would be biased, because sites are selected on the total |
| A10 | Severity 3–4 = "major", although it depends on the source | Source1's severity 3–4 share falls from 19% (2018) to 0.4% (2021). Controlled for in the model; Source2-only counts are reported in the evaluation |
| A11 | Freeway stretches are keyed by location only, not by name | 49% of freeway-stretch crashes were in cells where one freeway had several names |
| A12 | Street class from the name suffix (BLVD/AVE/PKWY = major; CT/LN/PL/… = local) | A rough stand-in for the missing traffic volume |
| A13 | The major-share model controls for the site's Source2 share | Otherwise a site looks severe because of who reported it |

## Project layout

```
config/config.yaml   all settings: state, periods, site distances, severity weights
src/                 reusable code (loading, sites, models, EB, ranking, evaluation, maps, reports)
scripts/             one script per phase + run_pipeline.py
notebooks/           exploration and model checks (phases 2-4)
tests/               pytest: unit tests per module + an end-to-end run on synthetic data
outputs/             generated figures, maps, rankings, evaluation, site sheets
data/                raw / processed data (not committed)
docs/                method notes per phase and the Indian highway design
presentation/        slide deck
```

## Tools and AI assistance

- Python 3.11, pandas, numpy, scipy, statsmodels, pyproj, folium, matplotlib,
  pytest.
- **Claude Code (Anthropic)** was used throughout as a coding assistant. It
  drafted code, tests and documentation, phase by phase. Each phase was
  reviewed, run on the real data and checked by the author before the next
  one started. Modelling decisions (e.g. calibrating α, reporting the
  negative evaluation result) are explained in the `docs/` notes.

## References

- Hauer, E. (1997). *Observational Before-After Studies in Road Safety.* Pergamon.
- AASHTO (2010). *Highway Safety Manual*, Part B (network screening, EB method).
- Cheng, W. & Washington, S. (2008). New criteria for evaluating methods of
  identifying hot spots. *Transportation Research Record* 2083, 76–85.
- Moosavi, S. et al. (2019). A countrywide traffic accident dataset. arXiv:1906.05409.
