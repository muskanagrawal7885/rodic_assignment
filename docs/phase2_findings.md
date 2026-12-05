# Phase 2 findings – California (working assumption)

All numbers come from `python scripts/run_eda.py` on `US_Accidents_March23.csv`
(see `outputs/eda/summary.md` and `outputs/figures/`), plus the checks
described below.

## 1. Cleaning

| step | removed |
|---|---:|
| CA rows in the CSV | 1,741,433 (22.5% of 7,728,394) |
| unparseable time / missing severity / bad coordinates / duplicate ID | 0 |
| same minute + same point (~11 m) | **116,929 (6.7%)** |
| **clean rows** | **1,624,504** |

**What the duplicates are.** Of the 98,789 duplicate groups, all but 4 come
from a single source. In 98% of groups the rows share the exact second, the
severity and the street. So they are one incident logged several times, not
two providers reporting the same crash (my first assumption, now corrected).
They are concentrated in Source1 from 2020: about 13% of Source1 rows in
2020–2022, against 1–2% before. Keeping them would have inflated
after-period counts at Source1-covered sites.

**Cross-source double counting is rare.** In 2018, only 409 of 34,806
Source1 crashes (1.2%) had a Source2 record within ~110 m and 15 minutes.
No extra handling is needed.

## 2. Coverage changes over time (matters for the 2020–21 test)

| period | dates | crashes | per year |
|---|---|---:|---:|
| before | 2016-03-22 → 2019-12-31 (**3.78 years**, not 4) | 659,474 | 174,672 |
| after | 2020-01-01 → 2021-12-31 | 565,529 | 282,958 |

- **The after period records 1.62× more crashes per year.** This comes from
  data collection, not from real roads. Source1 grows from 34–35k/year
  (2016–2018) to 184k (2020) and 231k (2021), while Source2 shrinks from
  116k (2018) to 57k (2020). Real-world crashes are unlikely to have risen
  that much in 2020, a year of reduced traffic.
- **The Source1 surge starts in September 2019, inside the before period.**
  18.2% of before-period crashes fall in Sep–Dec 2019.
- **There is a gap in July–August 2020:** Source1 records almost nothing
  for about two months (monthly figure).

**Consequences**
- Offsets use the *actual* years covered (3.78 before, 2.00 after).
- No absolute claims of the form "the model predicted N crashes in 2021".
  The rankings are compared on the *same* after-period data, so a uniform
  rise in coverage affects both lists equally. A rise that is *not* uniform
  (Source1 covering some areas or road types more than others) could favour
  one method. Phase 6 adds a check that uses Source2 records only, and one
  with the before period ending in August 2019.

## 3. Severity depends on the data source

| share of Severity 3–4 | 2016 | 2018 | 2019 | 2020 | 2021 |
|---|---:|---:|---:|---:|---:|
| Source1 | 0.147 | 0.194 | 0.049 | 0.031 | **0.004** |
| Source2 | 0.456 | 0.434 | 0.376 | 0.291 | 0.304 |

The statewide share of Severity 3 falls from 37% (2016) to 7% (2021). That
is mostly a change in which source dominates and in how Source1 codes
severity, not safer roads. Severity in this dataset already measures delay,
not injury (assumption A2), and it is also inconsistent across providers.

**Consequences for Phase 5/6**
- Severity weighting is kept because the assignment asks for it, but a
  "major" crash in this dataset is partly a marker of *being recorded by
  Source2*.
- Severe-crash results in the evaluation are reported with this caveat, and
  also on Source2 records only, whose coding is more stable (0.29–0.46).
- The sensitivity test (major weight 1, 2, 3, 5) matters more than usual.
  Weight 1, which means no severity weighting, is a legitimate main option.

## 4. Road-feature tags change too

The Junction share falls from 0.137 (2016) to 0.081 (2021), mainly in
Source1 (0.25 → 0.07). Traffic_Signal falls from 0.094 to 0.065. So the
crash-level flags are not stable over time.

**Consequence for Phase 3:** a site's type (intersection or stretch) is
decided from before-period data and frozen, and preferably from the geometry
(different streets meeting) rather than the Junction flag alone.

## 5. The network is dominated by freeways

- 67% of before-period crashes are on freeway or highway-type streets
  (I-5, US-101, CA-xx, "... FWY"). The busiest names are I-5 N (19,901),
  I-10 E, I-405 N and US-101 N.
- The same road appears under more than one name: "SAN DIEGO FWY S" is
  I-405. There are 49,577 distinct street names, and 2,121 rows have no
  street.

**Consequence for Phase 3:** freeway "intersections" are interchanges, and
freeway stretches need a direction-aware definition. Name aliases mean the
street name alone cannot define a site; grouping has to be spatial first,
with the street as a check.

## 6. Smaller observations

- Missing values are small: Visibility 2.3%, Weather 2.3%, Street 0.14%.
  None of these are model predictors.
- No coordinates fall outside the CA bounding box (0 removed).
- The spatial density map follows the freeway network, densest in the LA
  basin, the Bay Area and along I-5 / CA-99.
