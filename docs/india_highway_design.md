# Design: blackspot ranking for an Indian national highway

**Setting.** One national highway, a few hundred km long. Accidents are
recorded by **chainage** (km from the start of the road) and carriageway
direction. Traffic is counted **only at toll plazas**, usually several tens
of km apart. The aim is the same as in this project: rank places by how
much safer they could be, without being fooled by chance or by changes in
the data.

This design reuses the US pipeline wherever it still fits, and changes the
parts that the Indian data makes easier or harder. The lessons from the US
run are marked **(US lesson)**.

---

## 1. Data needed

| source | fields | known problems |
|---|---|---|
| Accident records (police FIR data; iRAD/e-DAR where available) | date, time, chainage, carriageway (LHS/RHS), severity (fatal / grievous / minor / non-injury), vehicles involved, collision type, GPS if recorded | chainage often rounded to the nearest km stone; older records have no GPS; minor and non-injury crashes are under-reported; the recording system changed when e-DAR was rolled out |
| Toll plaza data (FASTag/ETC + cash) | vehicles per day by toll class (car, LCV, bus/truck, multi-axle) and direction | two-wheelers and exempt vehicles are not counted; local pass holders may not be counted; a plaza only counts traffic that passes it |
| Road inventory (strip plan / asset data) | lanes, median type, median openings, junctions and access points, service roads, bridges, curves, speed limits, town/village sections, construction zones, kilometre-stone GPS | may be out of date after widening or bypasses |
| Short traffic counts (to be collected) | 7-day classified counts, including two-wheelers and pedestrians, at a sample of points between plazas | cost; only a sample |

## 2. Sites: fixed chainage segments instead of clustering

In the US data, sites had to be built from crash points (Phase 3). Here the
road itself gives the structure:

1. **Clean chainage first.** Snap GPS records to the centreline and convert
   them to chainage; compare them with the recorded chainage to measure
   the error. Check for **heaping at whole kilometres** (like the
   duplicate check in Phase 2). Map old chainage to new after realignments
   and bypasses, using the km-stone GPS table.
2. **Homogeneous sections** from the road inventory: break at changes in
   lanes, median type, town limits, bridges and toll plazas. Inside a
   section, use **500 m segments** per carriageway. Junctions and major
   median openings get their own **junction zone** (e.g. ±100 m), as the
   intersection discs did in the US run.
3. **Sliding window for the final list.** After EB has been computed per
   segment, scan a 500 m window in 100 m steps, so that a blackspot
   lying across a segment boundary is not split in two.

**Benefit (US lesson):** every segment exists whether or not it had a crash,
so **segments with zero crashes are in the data**. The zero-truncation problem
that broke the truncated NB in Phase 4 does not arise; an ordinary NB
fits correctly.

## 3. Exposure: traffic from toll plazas only

The US data had no traffic volume at all; here we have it at a few points.

**Per segment AADT, in increasing order of effort:**

1. **Toll-section value:** each segment takes the AADT of the plaza whose
   section it lies in. Simple, and as good as the plaza data.
2. **Interpolation between plazas,** broken at major junctions and towns
   where traffic joins or leaves: linear in chainage between the two plazas,
   with a step at each major junction. The size of each step is estimated
   from the short counts.
3. **Correction for uncounted vehicles:** two-wheelers and exempt vehicles
   do not pay tolls. Their share comes from the 7-day counts, by section
   type (it is much higher near towns). It enters the model as a
   separate covariate, not as a hidden scale factor.

**Model form (safety performance function), per section type:**

```
mu = exp(b0) * L * AADT^b1 * exp(b2 * truck_share + b3 * access_points_per_km + ...)
```

The truck share comes from the toll classes, which is a real advantage of toll
data. The AADT exponent b1 is usually below 1, so traffic enters as a
covariate, not as a fixed offset.

**AADT uncertainty is tested, not ignored.** Rank three times, with AADT
from (a) the upstream plaza, (b) the downstream plaza and (c) the
interpolation. Report how much the top list changes, as was done for the
site radius in Phase 3. Segments whose rank depends on the choice are
marked.

## 4. Model and ranking

Same steps as Phases 4–5, with Indian severity classes:

- **NB per section type** (e.g. rural 4-lane divided, town section,
  junction zone, bridge), Poisson vs NB compared as in Phase 4.
- **α (how strongly EB shrinks) is calibrated on a split inside the
  ranking period** (e.g. years 1–2 predict year 3) **(US lesson: the
  maximum-likelihood α was biased, and the split check fixed it)**. With
  zeros present the ML α should be close, and the check confirms it.
- **Severity: rank on fatal + grievous (KSI)**, using the same factorised EB:
  EB_total × EB share of KSI, the share having a Beta prior. Fatal crashes are
  the best-recorded class in India, while minor ones are heavily
  under-reported, so the KSI share is more stable than "severity" was in
  US Accidents, which measured traffic delay and depended on the source.
- **Score = excess KSI + weight × excess other crashes**, i.e. EB minus
  expected, as in Phase 5.
- **Compare with the MoRTH black-spot rule** (about 500 m with 5
  fatal/grievous accidents, or 10 fatalities, in the last 3 years; check the
  current wording). Report where EB and the rule agree and disagree,
  because the rule is what engineers already use.

## 5. Checks before trusting the list (US lessons)

1. **Recording continuity.** Phase 6 showed that a change in how the data
   is recorded (a source renaming a road) can create or remove a
   "blackspot". Chainage avoids name-based sites, but the same risk applies
   to chainage revisions. Here: flag a police station
   area or segment whose yearly count drops or jumps sharply, especially
   around the e-DAR rollout, and compare crash counts per police station
   before ranking.
2. **Construction zones and new bypasses.** Widening works or a new bypass
   change both crashes and traffic. Segments under construction in a year
   are flagged, and that year is excluded or modelled separately.
3. **Toll plaza neighbourhood.** Crashes at a plaza (queueing, lane
   changing) are real, but the plaza is also where traffic is measured.
   The plaza ±500 m is a separate site type.
4. **Hold-out evaluation**, as in Phase 6: rank on years 1–3 and test on
   years 4–5 with site consistency, method consistency and a bootstrap by
   week. Report it even if raw counts do better, as they did in the US run.

## 6. Outputs

- A **strip chart** along chainage, one line per carriageway: crashes, EB
  estimate, expected, AADT, with junctions, median openings, bridges, towns
  and plazas marked. A road engineer reads this more easily than a map.
- The top-N list as chainage ranges (e.g. "km 143.2–143.7, LHS"),
  with the nearest km stone and GPS.
- One sheet per top site, as in Phase 8, including collision types and
  vehicle mix, which iRAD has but US Accidents did not.

## 7. What carries over from this code

| US module | Indian version |
|---|---|
| `loader.py`, `preprocessing.py` | new loader for police/iRAD records; same cleaning pattern (missing chainage, duplicates, heaping check) |
| `sites.py` (clustering) | replaced by chainage segmentation, which is simpler |
| `model.py` | same NB code, plus AADT, length and section covariates; zeros present, so no truncation |
| `eb.py`, `ranking.py` | unchanged |
| `evaluation.py` | unchanged, plus the continuity check per police station |
| `reports.py` | add the strip chart and the collision-type panel |

## 8. A sensible first pilot

One 100–150 km stretch with 2–3 toll plazas and 5 years of accident data:

1. clean the chainage and build the segments;
2. get the toll class counts and 7-day counts at about 6 points;
3. fit the model, rank, and compare with the MoRTH list;
4. visit the top 10 with the local engineer and check whether the list makes
   sense before scaling up.

## Assumptions

- The accident records can be linked to a consistent chainage system
  (or GPS) for all years used.
- Toll data by class and direction is available per day or month.
- Severity classes are recorded consistently across police stations; this is
  checked, not assumed, in step 5.1.
