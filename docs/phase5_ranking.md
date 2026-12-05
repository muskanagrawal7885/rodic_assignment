# Phase 5 – EB ranking

Code: `src/ranking.py`. Run: `python scripts/rank_sites.py` (seconds).
Numbers are from the California run (`outputs/rankings/summary.md`).
Only 2016–2019 is used; 2020–2021 is kept for Phase 6.

## The score

For each site, with μ, α from Phase 4 (α calibrated per site type) and the
Beta prior for the major share (p_prior, m):

```
w         = 1 / (1 + α μ)                      weight on the model
EB_total  = w μ + (1 − w) K                     expected crashes, 2016–2019
p_post    = (m p_prior + K_major) / (m + K)     expected share of major crashes
EB_major  = EB_total × p_post
EB_minor  = EB_total × (1 − p_post)
excess    = EB − expected for a site like this  (μ p_prior for major, μ (1 − p_prior) for minor)
score     = excess_minor + 3 × excess_major
```

EB_major = EB_total × p_post is exact, not an approximation. The
likelihood is Poisson(total) × Binomial(major | total), and the two priors
are independent, so the posterior splits into two parts. With weight 1 the
score is just EB_total − μ (a test checks this).

Worked example (`tests/test_ranking.py`): μ = 4, α = 0.5, K = 10,
K_major = 4, p_prior = 0.2, m = 5:
w = 1/3, EB_total = 8, p_post = (1 + 4)/15 = 1/3, EB_major = 2.67,
excess_major = 2.67 − 0.8 = 1.87, excess_minor = 5.33 − 3.2 = 2.13,
score = 2.13 + 3 × 1.87 = 7.73.

The raw-count ranking is simply the 2016–2019 crash count. Ties are broken
by count and then site ID, so both rankings are reproducible.

Rankings are refused if `loading.sample_frac` is set, because thinned data
changes α and with it every EB weight.

## Result

**The EB top 50 and the raw-count top 50 share 33 sites.** Both lists are in
`outputs/rankings/top50_eb.csv` and `top50_raw.csv`.

What makes them differ, step by step (overlap with the raw top 50):

| ranking | overlap |
|---|---:|
| raw count | 50 |
| EB estimate only (shrinkage) | 48 |
| EB minus expected, weight 1 | 41 |
| excess with major weight 3 (final) | 33 |

- **Shrinkage barely matters at the top.** The top-50 sites have hundreds
  of crashes, so w is 0.00–0.28: EB trusts their own counts. EB is
  about the many small sites, not the top of the list.
- **Comparing with similar sites moves 7 sites.** A busy interchange is
  compared with other interchanges; a boulevard with 400 crashes, where a
  street segment is expected to have about 4, stands out much more.
- **Severity moves 8 more.** The mean major share is 0.81 in the EB top 50
  against 0.59 in the raw top 50. The sites that drop out have hundreds of
  crashes but almost all severity 2: Santa Cruz Hwy in Los Gatos has 677
  crashes and 23 major, Pomona Fwy & CA-57 has 537 and 9. They are mostly
  Source2, which normally records many severity 3–4 crashes, and the model
  allows for that (their p_prior is 0.3–0.5). So this is not a
  reporting artefact: these places have many crashes that cause little
  delay.

Site types: the EB list has 24 interchanges, 14 freeway stretches, 7 street
stretches and 5 intersections. The raw list has 34, 10, 4 and 2.

## Sensitivity of the top 50

| variant | overlap with main top 50 |
|---|---:|
| major weight 1 / 2 / 5 | 36 / 47 / 47 |
| ML α instead of calibrated | 44 |
| μ from site type + road class only (no crash-flag shares) | 47 |
| rank by EB minor + 3·major (no subtraction of μ) | 43 |
| raw weighted count (minor + 3·major) | 42 |

Weights 2–5 give almost the same list; weight 1 (no severity) is the real
alternative, and it is reported. The calibrated α changes 6 sites compared
with the ML α.

## Points to check later

- **5 top-50 sites have an expected value in the lowest 10% for their
  type.** The Bay Bridge approach has 72% of its crashes flagged "Stop"
  (probably the toll plaza), which the model links to fewer crashes; it
  would be #1 anyway, with 1,227 crashes. Four freeway stretches (three
  on FOOTHILL FWY) are classed as "named freeway" because that is their most
  common name, but FOOTHILL FWY is I-210. The same road classed as
  "interstate" would get μ = 19 instead of 7.7. Next to scores of 300–800
  this moves them only a few places, but it is a naming artefact from
  Phase 3.
- `prob_above_expected` is 1.00 for every top-50 site, so it does not
  help separate sites at the top. It is kept for the site sheets.
- Severity in US Accidents measures traffic delay, not injury (A2). A
  delay-weighted ranking is a stated choice, which is why weight 1 is also
  evaluated in Phase 6.
