# Phase 3 – How crashes are grouped into sites

Code: `src/sites.py`. Run: `python scripts/build_sites.py --sensitivity`.
Numbers below are from the California run (`outputs/sites/summary.md`).

## Rules

1. **Only 2016–2019 crashes define sites.** `build_sites` raises an error if
   it sees any other period. 2020–2021 crashes are matched to the frozen
   sites by `match_to_sites` using the same rules. A crash that lands where
   no before-period site exists stays unmatched; it never creates a site.
2. **Distances in metres.** Coordinates are projected with an azimuthal
   equidistant projection centred on the state's box from the config
   (distortion ~0.1% at 500 km). The centre is fixed, so site IDs do not move
   between runs.
3. **Road keys.** Street names come normalised from Phase 2. Freeway
   direction suffixes are dropped ("I-5 N" and "I-5 S" are one road, because
   a redesign treats both carriageways). Names ending in BRIDGE/BRG count as
   freeway class (the Bay Bridge is I-80).
4. **Intersections and interchanges.** Candidates are before-period crashes
   flagged Junction, Traffic_Signal, Stop, Give_Way or Roundabout. They are
   clustered with *leader clustering*:
   - take the location with the most candidates within the radius,
   - claim every unclaimed candidate within the radius,
   - put the centre at the weighted mean of what was claimed,
   - repeat.

   Surface streets use **76 m**, the Highway Safety Manual's 250 ft
   intersection influence area. Freeways use **150 m**, because ramps and
   merge zones spread further.
5. **Grade separation.** A freeway crash can only join an interchange, and a
   street crash can only join an intersection. A crash on a freeway bridge
   is not counted at the junction underneath.
6. **Road stretches.** Every remaining crash goes to a **500 m grid cell**.
   Street stretches are keyed by **(street name, cell)**, so parallel streets
   stay separate. Freeway stretches are keyed by **cell only** (see 7b).
7. **Site IDs** are readable and deterministic: `INT:x:y`, `IC:x:y`
   (centre in metres), `SS:street:cx:cy`, `FS:cx:cy` (cell indices).

## Why not just DBSCAN?

DBSCAN joins any points that are within `eps` of a neighbour. Along a busy
freeway there are crashes every few metres, so DBSCAN chains them into
clusters many kilometres long, which are not "sites". Leader clustering
caps every cluster at one disc. A test with crashes every 20 m along 1 km
checks this: DBSCAN with eps = 76 gives one cluster, our method gives at
least 6.

## Problems found while building, and what changed

a. **The leader sat at the edge of the junction.** When several locations
   tied on density, the tie-break picked the left-most one, so the disc
   missed crashes on the far side. Fixed by moving the centre to the
   weighted mean of the claimed crashes. A test covers this.

b. **Freeway names are ambiguous.** I first tried detecting name aliases
   from the data ("two names whose locations overlap are one road"). It
   found 17 correct aliases (SANTA MONICA FWY = I-10, ORANGE FWY = CA-57 …)
   but did not solve the problem:
   - one name covers several routes. SAN DIEGO FWY is I-405 *and* I-5 south
     of Irvine; its locations are a median of 30 m but a 90th percentile of
     88 km from I-405,
   - **49% of freeway-stretch crashes were in cells where the same freeway
     appeared under two or more names** (I-5 / GOLDEN STATE FWY, CA-60 /
     POMONA FWY, US-101 / BAYSHORE FWY …), so name-keyed sites split one
     road into two.

   Freeway stretches are now keyed by cell only, and the alias code was
   removed. Two different freeways in the same 500 m cell almost always
   meet at an interchange, which is handled by rule 4.

c. **The alias step had merged streets into freeways** (HEGENBERGER RD into
   I-880) and created a fake "intersection" called "I-80 & TREASURE IS". The
   change in (b) removes this entirely. Street and freeway stretches also
   use different ID prefixes, so they can never collide.

## Result (CA)

| site type | sites | before crashes | share of crashes | median per site |
|---|---:|---:|---:|---:|
| interchange | 6,269 | 271,267 | 41.1% | 23 |
| freeway_segment | 14,469 | 171,414 | 26.0% | 2 |
| street_segment | 39,345 | 124,056 | 18.8% | 1 |
| intersection | 14,524 | 92,736 | 14.1% | 2 |
| **total** | **74,607** | **659,473** | | |

- 2,121 crashes (0.13%) have no street name and are left out.
- 48.5% of sites have exactly 1 before-period crash, and 255 sites have 200
  or more. The distribution is very skewed, which is the expected shape for
  crash data and the reason Phase 4 needs a model that allows
  overdispersion.
- **Every site has at least 1 crash by construction.** Phase 4 has to deal
  with that zero truncation (see `docs/phase4_model.md` for what happened).

**After-period matching:** 459,206 of 564,895 crashes (81.3%) land on a
before-period site. By source: Source1 77.6%, Source2 91.3%, Source3 91.9%.
The lower Source1 rate fits the Phase 2 finding that Source1's coverage grew
into new locations after 2019. Unmatched crashes are at places with no
before-period crash, so **neither** ranking method could have selected
them; the comparison in Phase 6 is not biased by them. They are reported,
not hidden.

## Sensitivity

| intersection r | interchange r | cell | sites | at intersections | at interchanges | sites with 1 crash | after matched |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 50 | 150 | 500 | 75,972 | 12.4% | 41.1% | 49.0% | 81.1% |
| **76** | **150** | **500** | **74,607** | **14.1%** | **41.1%** | **48.5%** | **81.3%** |
| 100 | 150 | 500 | 73,049 | 15.3% | 41.1% | 48.1% | 81.6% |
| 76 | 100 | 500 | 75,692 | 14.1% | 34.5% | 47.8% | 81.3% |
| 76 | 250 | 500 | 72,278 | 14.1% | 47.0% | 49.7% | 81.4% |
| 76 | 150 | 300 | 81,157 | 14.1% | 41.1% | 50.4% | 78.9% |
| 76 | 150 | 1000 | 66,049 | 14.1% | 41.1% | 46.1% | 84.4% |

No single parameter changes the structure: the site count moves by at most
±11% across these variants. Phase 6 will also check whether the **top-50
list** is stable across a few of these variants, which is the question that
matters.

## Visual check

`outputs/maps/site_grouping_demo.html` (downtown Los Angeles): the 76 m
intersection circles sit on real street intersections (5th & Hope,
7th & Flower …), even though they were placed only from crash flags, with
no road map. The interchange circles follow the Harbor Freeway (CA-110)
ramps. `outputs/figures/09_sites_statewide.png` shows all sites with 3 or
more crashes.

## Known limitations

- **No road network.** Intersections come from crash flags, so an
  intersection with no flagged crash in 2016–2019 is treated as a stretch.
  With an OpenStreetMap road network, junctions would come from the
  geometry instead. That is not used here to keep within the assignment's
  data rule.
- **Grid cells, not true chainage.** A road that clips the corner of a cell
  gives a short stretch, and one that runs diagonally gives up to ~700 m. So
  stretch lengths vary, and without a road network this cannot be measured.
  The model in Phase 4 therefore compares stretches by type, not per km.
- **Large interchanges** (e.g. I-405/US-101 in Sherman Oaks) extend beyond
  150 m, and their outer ramps fall into freeway stretches.
