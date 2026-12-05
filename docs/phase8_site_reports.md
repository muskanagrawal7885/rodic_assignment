# Phase 8 – One-page sheets for the top 3 sites

Code: `src/reports.py`. Run: `python scripts/site_reports.py` (`--n 5` for more sites).
Output: `outputs/site_reports/site_01_*.pdf` … and `top_sites.pdf` (all in one).

## What is on a sheet

| part | what it shows | data |
|---|---|---|
| header | rank, roads, type, city, coordinates, OpenStreetMap link | site table |
| site map | the site's crashes (red = major) inside its real area (150 m circle / 500 m cell); nearby crashes in grey trace the roads | 2016–19 |
| key numbers | both ranks, crashes/yr, expected for similar sites, EB estimate, weight w, major share, score | Phases 4–5 |
| quarterly chart | crashes per quarter split by reporting source; 2020–21 shaded as evaluation only | both periods |
| hours | crashes by hour, typical weekday vs weekend day | 2016–19 |
| conditions | night, wet, fog, peak, weekend, major and Source2 shares vs all sites of the same type | 2016–19 |
| notes | short rule-based notes (below) | all of the above |

No background map tiles are downloaded; the grey crash points show the
road layout well enough, and the link opens the real map.

## Rules behind the notes

The notes come from fixed rules, not from reading the map, so each one can be
explained:

- **data warning**: the 2019 count fell below 25% of the 2016–18 rate
  (Phase 6 continuity check); otherwise, if it fell below 50%, a softer note.
- **2020–21 vs 2016–19**, always shown, with the statewide change of
  each source so the reader does not read a coverage change as a safety change.
- **condition notes**: the site's share is clearly above similar sites
  (1.3× for night and weekend, 1.5× for wet and fog, 1.2× for weekday peak,
  and at least 5%). Each condition points to its own thing to check.
- **one source**: more than 80% of crashes from Source2, whose severity coding
  differs.
- **'Stop' tag**: more than 50% of crashes tagged Stop (on a freeway this
  usually means a toll plaza or metering).
- **interchanges**: the two road names may be aliases of one freeway.
- always: a site visit and police collision reports are the next step.
  The dataset has no crash type, direction or vehicle details, so the sheet
  says what to look at, not why crashes happen.

## The three sites (CA, 2016–2019)

| # | site | crashes/yr | major | notes |
|---|---|---:|---:|---|
| 1 | Bay Bridge approach / I-80, San Francisco | 325 | 74% | 72% tagged Stop (toll plaza); more crashes in wet weather and at weekends |
| 2 | I-105 interchange, Paramount | 197 | 84% | both names are I-105; crossing road to confirm on the map; 83% Source2; more crashes at weekends |
| 3 | I-605 & I-5, Downey | 187 | 90% | 2019 at 39% of the earlier rate (Source2 drop); 85% Source2; more crashes at weekends |
