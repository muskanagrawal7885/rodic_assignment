# Phase 4 – Expected-crash model

Code: `src/model.py`, `src/eb.py`. Run: `python scripts/fit_model.py` (~10 min).
Numbers are from the California run (`outputs/model/summary.md`).
Only 2016–2019 data is used. 2020–2021 is not read by this phase.

## Set-up

- **One row per site**, target = 2016–2019 crash count, offset = log(years).
  The CA data starts on 2016-03-22, so the before period is **3.78 years**,
  not 4.
- **Predictors** (site attributes only): share of the site's crashes flagged
  Traffic_Signal / Stop / Crossing / Junction / Railway, and the road class:
  interstate, numbered route, named freeway, major street (BLVD/AVE/PKWY),
  local street (CT/LN/PL/…), other street. There is **no traffic volume** in
  the data, and none is invented. The street suffix is a rough stand-in
  for traffic volume, and it is listed as an assumption.
- **One model per site type**: total AIC is lower than one pooled model for
  every family (NB 411,568 vs 414,367), and each type gets its own α.
- 20% of sites (seed 42) are held out for a predictive comparison.

## 1. Poisson vs negative binomial

| site type | Poisson dispersion¹ | NB dispersion¹ | LR test α = 0 | held-out log-lik/site Poisson → NB |
|---|---:|---:|---|---|
| interchange | 92.0 | 4.0 | p < 0.0001 | −24.8 → −4.7 |
| intersection | 25.6 | 3.1 | p < 0.0001 | −7.2 → −2.7 |
| freeway_segment | 64.9 | 3.2 | p < 0.0001 | −14.2 → −3.3 |
| street_segment | 31.3 | 7.0 | p < 0.0001 | −4.7 → −2.3 |

¹ Pearson χ²/df of the ordinary models; ~1 means the model's variance
matches the data.

**Poisson is rejected everywhere.** It assumes variance = mean, while the
variance between sites is 30–90 times larger. Figure
`10_count_frequencies.png` shows the consequence: Poisson expects almost
no sites with 1–2 crashes and almost none above 50, and the data has
thousands of each. The LR test of α = 0 uses half the χ²(1) p-value
because α = 0 is on the edge of its allowed range.

## 2. The zero-truncation problem (and why the plan changed)

Sites are made from crashes (Phase 3), so no site has 0 crashes. The
theoretically right likelihood is therefore **zero-truncated**:
P(K = k | K ≥ 1). It was fitted, and this is what happened:

| site type | truncated NB α | verdict |
|---|---:|---|
| interchange | 1.45 | fine, fits the frequencies well |
| intersection | ~98,000 | degenerate |
| freeway_segment | ~3,400 | degenerate |
| street_segment | overflow | degenerate |

When α → ∞ the Gamma prior's shape (1/α) goes to 0. Only the product α·μ
is identified, so μ (the prior mean EB needs) is not. The cause is
that these site types have more 1-crash sites and a longer tail than any
NB can produce. Fitting only sites with ≥ 2 or ≥ 3 crashes (truncation at
1 or 2) gave the same result, so the 1-crash sites are not the only
cause. Hidden behind each type is a huge population of zero-crash places
(every 500 m of every street), which crash-only data cannot describe.

The **ordinary NB** (ignoring truncation) is well-behaved (α ≈ 1.0–1.8),
but it is fitted on crash sites only. It therefore overstates the mean of
low-count sites, and the ML α is biased.

**Decision:** μ comes from the ordinary NB per site type. α, which controls
how hard EB shrinks, is chosen by a check inside the before period (below).
Both truncated and ordinary fits are reported.

## 3. Split check: choosing α without touching 2020–2021

The point of EB is regression to the mean: a site with an unusually high
count will usually have fewer crashes next period. This can be
measured inside 2016–2019:

1. Use crashes from 2016-03-22 to 2017-12-31 (1.78 y) as "period 1". Keep
   sites with ≥ 1 crash in it (selection on period 1 only).
2. Fit the NB on period 1, compute EB for each site.
3. Compare with each site's real count in 2018–2019 (2.00 y). Crash
   reporting grew over time (Phase 2), so each method gets one scale factor
   per type; only the *shape* across sites is judged, by Poisson deviance.
4. Calibrated α = the value (grid 0.05–1000, plus the ML value) with the
   lowest deviance. α has no units, so it carries over to the full period.

Mean Poisson deviance, lower is better:

| site type | raw count | EB, ML α | EB, truncated NB | **EB, calibrated α** | α ML → used |
|---|---:|---:|---:|---:|---:|
| interchange | 7.58 | 6.88 | 7.09 | **6.33** | 1.09 → **0.26** |
| intersection | 4.42 | 4.32 | 4.38 | **4.31** | 1.10 → **1.25** |
| freeway_segment | 5.76 | 5.71 | 5.75 | **5.69** | 1.78 → **2.23** |
| street_segment | 2.97 | 3.20 | 2.94 | **2.97** | 1.00 → **1000** |

What it shows (`12_split_check.png`, `split_check_by_count.csv`):

- **Interchanges:** EB matters a lot. Sites with 1 crash in period 1 had
  3.6 on average in period 2 (raw count says 1.2, calibrated EB 4.2). Sites
  with 51+ had 90.7 (raw says 104.1, EB 93.9). Shrinkage is
  stronger than the ML α suggests.
- **Intersections / freeway stretches:** EB helps a little, in the right
  direction at both ends.
- **Street stretches:** the NB *hurts*. Street hotspots with 51+ crashes
  had 74.3 next period; the raw count said 69.1, EB with the ML α only
  50.6. The model cannot explain why some arterials have 400 crashes
  (their attributes look like every other street), so it treats them as
  flukes, and they are not. The calibrated α hits the top of the grid,
  i.e. **no shrinkage for street segments**: EB ≈ the count. (The truncated
  NB scores 2.94, marginally better, but its full-data fit fails, and in
  the degenerate limit it is also just a scaled raw count.) Adding the
  street-suffix class improved the model (dispersion 8.4 → 7.0) but not
  enough to change this.

## 4. Severity: share of major crashes

The minor and major counts are not modelled separately. A site exists if
its total is ≥ 1, which biases a model of one part on its own. Instead:

- total count: NB as above;
- major share given the total: **binomial vs beta-binomial**.

Conditioning on the total makes this immune to the truncation. Because
the likelihood splits into Poisson(total) × Binomial(major | total), EB
also splits: EB_major = EB_total × p_post, with
p_post = (m·p_prior + k_major) / (m + k_total).

| site type | major share | m (prior worth, in crashes) | LR test vs binomial | Source2 coefficient |
|---|---:|---:|---|---:|
| interchange | 0.39 | 4.8 | p < 0.0001 | 2.52 |
| intersection | 0.19 | 1.3 | p < 0.0001 | 1.43 |
| freeway_segment | 0.39 | 3.1 | p < 0.0001 | 1.96 |
| street_segment | 0.21 | 0.6 | p < 0.0001 | 0.59 |

Sites differ in severity much more than the binomial allows, so the
beta-binomial is used. The share of a site's crashes reported by Source2 is
a control: Source2 logs far more severity 3–4 (Phase 2), so without it a
site would look "severe" just because of who reported it.

## Output for Phase 5

`data/processed/CA_site_expected.parquet`, one row per site:
`mu_before` (expected crashes 2016–2019 for a site like this), `alpha` (calibrated,
per type), `p_major_prior`, `m_major`, plus `alpha_nb` (ML), `mu_ztnb`,
`alpha_ztnb` and `mu_poisson` for comparison.

## Limitations (say these in the viva)

- **No exposure.** Without traffic volume the "expected" value compares a
  site with others of the same type and attributes, not with others
  carrying the same traffic. A busy arterial will look worse than a quiet
  one for that reason alone.
- **Attributes come from crash flags** (share of crashes with a signal,
  etc.). For a 1-crash site that share is just 0 or 1.
- **μ is biased upward for low-count sites** (no zero-crash sites in the
  fit). This affects sites far from the top-50; the split check shows the
  high end is what EB gets right or wrong, and α is tuned on that.
- **Street segments get no shrinkage.** That is what the data supports, but
  it means their ranking is close to the raw count.
- The split check uses the same before data that sites were built from;
  it is a model-selection check, not the final evaluation (Phase 6).
  Intersection and interchange centres were placed using all of 2016–19,
  so the part being predicted (2018–19) helped place them. The effect is
  small (sites are kept only if they had a crash in 2016–17).
- **The NB is an approximation.** Even the NB leaves Pearson dispersion of
  3–7 (1 would be a perfect fit of the variance), because the counts have a
  heavier tail than a Gamma mixture. α is therefore checked on prediction
  (the split check) rather than trusted from the likelihood.
- **α also absorbs reporting differences.** Two sites with the same true
  risk but covered by different sources have different counts; the model
  reads that as "sites differ", so α is partly a measure of reporting
  heterogeneity, not only of safety.
- **Two-step beta-binomial.** The mean major share comes from a binomial
  GLM and the prior strength m is then fitted with that mean fixed. A joint
  fit would be slightly more efficient; the point estimates are what EB
  needs.
