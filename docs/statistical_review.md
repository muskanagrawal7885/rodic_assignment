# Statistical review of the EB implementation

A strict review of the whole pipeline: what holds, what does not, and what
was changed. Every check was run against the code and the CA data, not the
documentation.

## The 14 checks

| # | Question | Verdict | Evidence (code) |
|---|---|---|---|
| 1 | Expected-crash model trained only on 2016–2019? | **Yes** | `fit_model.py` reads the site table, built by `build_sites.py` from `period == "before"` rows; `sites.build_sites` raises an error on any other period. The α split check uses 2016-03..2017 vs 2018–19 only. |
| 2 | Observed count from the right period? | **Yes** | `n_before` = before-period crashes per site; the offset is the same 3.78 years (data start 2016-03-22, not 1 Jan), so K and μ cover the same time. |
| 3 | EB formula correct for the distribution? | **Yes** | Poisson counts with a Gamma prior (= NB2, Var = μ + αμ²): posterior mean (1/α + K)/(1/(αμ) + 1) = wμ + (1−w)K with w = 1/(1+αμ); posterior variance (1−w)·EB. Checked against a 2-million-draw simulation (`tests/test_eb.py`). Fixed: element-wise handling when α = 0 and α > 0 are mixed (R4). |
| 4 | Prior parameters estimated correctly? | **With caveats** | μ: ordinary NB per site type. The textbook zero-truncated NB degenerates (α → ∞) on 3 of 4 types, so α is chosen by prediction on a split inside 2016–19. Caveats R5, R6, R8. |
| 5 | Regression to the mean addressed? | **Yes, and measured** | The split check shows it (interchanges with 1 crash in 2016–17 had 3.6 next period; raw said 1.2, EB 4.2). At the top of the list w ≤ 0.28, so EB changes little there. |
| 6 | Poisson reasonable? | **No for between-site variation, yes within a site** | Poisson dispersion 26–92. Within a site, Poisson given the site's rate is the standard assumption, but rates change over time with reporting (R6). |
| 7 | Overdispersion tested, NB used? | **Yes** | LR test of α = 0 with the boundary (half χ²) p-value, Pearson dispersion, held-out log-likelihood. NB used. The NB itself still leaves dispersion 3–7 (R5). |
| 8 | Severity weights justified and configurable? | **Configurable, weakly justified** | `severity.major_weight` and `sensitivity_weights` in the config; 1/2/3/5 reported. The value 3 is a judgement, because severity here is traffic delay (R7). |
| 9 | Locations defined the same way in both periods? | **Same rules, but fragile to renaming** | 2020–21 crashes go through the same `assign_sites` rules onto frozen sites. But street stretches are keyed by street name, and a source renamed roads in 2019 (R1). |
| 10 | Leakage from 2020–2021? | **No data leakage** | Only `evaluate.py` (and the evaluation-only popups/sheets) read the after file. Two softer points: the continuity screen was designed after seeing 2020–21 and is labelled post-hoc; the EDA showed the 2020–21 source shares before modelling (R9). |
| 11 | Raw and EB rankings on the same eligible sites? | **Yes** | Both rank the same 74,607 sites (`ranking.parquet`); unmatched 2020–21 crashes (18.7%) are excluded for both. |
| 12 | Future counts evaluated independently? | **Yes** | After counts come only from the frozen-site match; the bootstrap is paired (the same resampled weeks for every list). |
| 13 | Coverage changes discussed honestly? | **Yes after correction** | The source shift is reported throughout; the review corrected the explanation of the vanished sites (R1). |
| 14 | Reproducible? | **Yes after correction** | Seeds fixed (holdout, bootstrap), site IDs deterministic, one command, end-to-end test. Added exact versions (`requirements-lock.txt`, R10). |

## Issues found and what was done

**R1. The "feed stopped" explanation was wrong for street stretches.**
Checked cell by cell: Source2 logged ~100 crashes a year as MANCHESTER AVE
in 2016–18 and, from 2019, calls the same road FIRESTONE BLVD (149 crashes
in that cell in 2020–21, 0 under the old name). WHITTIER BLVD crashes became
I-605 crashes (the interchange next to it). Because street stretches are
keyed by (name, cell), those crashes stopped matching their site.
*Fix:* corrected every write-up; added a location-only count (every 2020–21
crash in a site's circle or cell, whatever its name). EB − raw on total
crashes: −840 (strict) → −548 (location-only), on major crashes: +96 → +263.
The verdict holds, but its size was overstated. Only 4 of 264 busy street
stretches have no 2020–21 crashes, but two of them were in the EB top 50.

**R2. Was EB's "+7% major" a source effect?** EB picked more Source2 sites,
and Source2 codes more crashes as major. *Checked within one source:* major
share at EB sites vs raw-count sites is 0.70 vs 0.56 in Source2 records and
0.72 vs 0.55 in Source3. The advantage is real, not a source mix. Added to
the evaluation output (`major_by_source.csv`).

**R3. μ uses attributes computed from the crashes** (share of crashes
flagged Stop, Signal, ...). They are noisy for small sites and partly
circular. *Fix:* re-ranked with μ from site type and road class only: 47 of
50 sites stay the same. Reported in the Phase 5 sensitivity table.

**R4. `eb_mean` with a mix of α = 0 and α > 0** divided by zero (not
triggered in this run). *Fix:* element-wise computation and a test.

**R5. The NB is an approximation.** Pearson dispersion 3–7 remains: the
counts have a heavier tail than any Gamma mixture. This is why α is checked
on prediction instead of trusted from the likelihood. *Documented.*

**R6. α also measures reporting differences.** Two equally risky sites
covered by different sources have different counts; the model reads that as
sites differing. *Documented.*

**R7. The weight 3 on major crashes is a judgement.** Not derived from crash
costs (severity = delay). Configurable, and weights 1/2/3/5 are reported.
*Documented.*

**R8. Small issues inside the split check:** intersection centres were
placed with all of 2016–19 (including the part being predicted); the
beta-binomial is fitted in two steps. Both small. *Documented.*

**R9. Researcher knowledge.** The 2020–21 source shift was seen in the EDA
before modelling. It did not enter any model, but it shaped what was
checked. *Documented.*

**R10. Package versions were ranges only.** *Fix:* `requirements-lock.txt`
with the exact versions behind these results.

Not an issue on checking: **cross-source duplicates.** Only 0.7% of
crashes from Sep 2019 to 2021 have a crash from another source within
~200 m and ~10 minutes, so double counting does not drive the results.

---

## The EB workflow in one example (for the viva)

**Set-up.** Three sites, 4 years of data. Sites like A and B (street
intersections) have μ = 4 crashes expected over the 4 years; sites like C
(busy interchanges) have μ = 40. The NB model says how much sites of the
same kind really differ: α = 0.5.

**Step 1 – count (K).** A had 10 crashes, B had 2, C had 50.
Raw ranking: C (50) > A (10) > B (2).

**Step 2 – expected for similar sites (μ).** From the NB model:
A and B: 4, C: 40.

**Step 3 – how much to trust the count: w = 1 / (1 + α μ).**

| site | K | μ | w | meaning |
|---|---:|---:|---:|---|
| A | 10 | 4 | 1/(1 + 0.5·4) = **0.33** | few crashes expected → lean on the model |
| B | 2 | 4 | **0.33** | same |
| C | 50 | 40 | 1/(1 + 0.5·40) = **0.05** | lots of data → trust the count |

**Step 4 – EB estimate = w·μ + (1 − w)·K.**

- A: 0.33·4 + 0.67·10 = **8.0** (10 was partly bad luck)
- B: 0.33·4 + 0.67·2 = **2.67** (2 was partly good luck)
- C: 0.05·40 + 0.95·50 = **49.5** (barely changes)

This is regression to the mean in numbers: A is expected to have about 8
crashes next period, not 10.

**Step 5 – excess = EB − μ** (how much worse than similar sites).
A: 8 − 4 = **4.0**; B: 2.67 − 4 = **−1.33**; C: 49.5 − 40 = **9.5**.
Ranking by excess: C > A > B. Same order here, but the gaps are honest: A's
"10 vs 4" is really "8 vs 4".

**Step 6 – severity.** Site A: 4 of its 10 crashes were major. Similar sites
have 20% major, and that prior is worth m = 5 crashes:

- major share = (5·0.2 + 4) / (5 + 10) = **1/3**
- EB major = 8 × 1/3 = **2.67**; expected major = 4 × 0.2 = 0.8
- EB minor = 8 − 2.67 = 5.33; expected minor = 4 − 0.8 = 3.2
- **score = (5.33 − 3.2) + 3 × (2.67 − 0.8) = 7.73**

**Step 7 – test on new data.** Rank on 2016–19, then count each top-50's
crashes in 2020–21. Result here: EB catches more major crashes (+7%), the
raw count catches more crashes overall, mainly because the data sources
changed between the periods.

**Two real sites from this project** (`notebooks/03_expected_crash_model.ipynb`):

- An interchange with **1 crash** in 2016–19, μ = 12.1, α = 0.26:
  w = 1/(1 + 0.26·12.1) = 0.24 → EB = 0.24·12.1 + 0.76·1 = **3.7**.
  One crash at a busy interchange is mostly luck; EB expects about 3.7.
- The Bay Bridge approach, **1,227 crashes**, μ = 9.7, α = 0.26:
  w = 0.28 → EB = **882**. Even with that much data, EB pulls it down,
  because the model expects few crashes for a site with its attributes. It
  stays #1.

**One-sentence summary:** EB is a weighted average of what this site did
and what similar sites do, and the weight depends on how much data the site
has and how much sites really differ.
