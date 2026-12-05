# Evaluation on 2020-2021 - CA

- rankings from 2016-2019 (3.78 y), tested on 2020-2021 (2.00 y)
- after-period crashes matched to a before-period site: 81.3%
- growth of matched crashes per year (after / before), by type: freeway_segment 1.57, interchange 1.23, intersection 1.19, street_segment 1.25
- by source: Source1 2.88, Source2 0.52, Source3 1.69
- bootstrap: 2000 replicates, resampling calendar weeks (seed 42)

## Site consistency: crashes in 2020-2021 at each top 50

| list                                    |   after_total_per_year |   after_major_per_year |   after_weighted_per_year |   after_source2_per_year |   share_of_all_after_crashes |   share_of_best_possible_total |   share_of_best_possible_weighted |   before_total_per_year |   after_vs_trend |
|:----------------------------------------|-----------------------:|-----------------------:|--------------------------:|-------------------------:|-----------------------------:|-------------------------------:|----------------------------------:|------------------------:|-----------------:|
| EB, major weight 3 (main)               |               4149.660 |               1462.999 |                  7075.657 |                 1771.288 |                        0.018 |                          0.714 |                             0.779 |                5871.261 |            0.779 |
| raw count                               |               4989.585 |               1367.064 |                  7723.713 |                 2040.603 |                        0.022 |                          0.859 |                             0.851 |                6356.409 |            0.797 |
| EB, major weight 1                      |               4670.803 |               1329.590 |                  7329.983 |                 1919.186 |                        0.020 |                          0.804 |                             0.807 |                6276.477 |            0.768 |
| raw minor + 3*major                     |               4335.033 |               1466.496 |                  7268.025 |                 1835.244 |                        0.019 |                          0.746 |                             0.800 |                6012.597 |            0.781 |
| EB, before period cut at Aug 2019       |               3856.860 |               1377.057 |                  6610.975 |                 1664.860 |                        0.017 |                          0.664 |                             0.728 |                5784.448 |            0.760 |
| EB, continuity screen (post-hoc)        |               4301.056 |               1513.464 |                  7327.984 |                 1816.257 |                        0.019 |                          0.740 |                             0.807 |                5876.026 |            0.789 |
| raw count, continuity screen (post-hoc) |               4989.585 |               1367.064 |                  7723.713 |                 2040.603 |                        0.022 |                          0.859 |                             0.851 |                6356.409 |            0.797 |

after_vs_trend: after-period crashes / what the same sites would have if each of their sources followed its statewide change. Below 1 = the sites fell back by more than the reporting change explains (regression to the mean, or local coverage loss).

## Continuity screen (POST-HOC)

A flagged site stopped having crashes recorded under it in the last before-year. In CA the cause was a source renaming the road (e.g. MANCHESTER AVE -> FIRESTONE BLVD, WHITTIER BLVD -> I-605 in 2019), not a feed that stopped.

Flag: crashes in 2019 below 25% of the site's earlier yearly rate (before-period data only; sites with at least 12 crashes a year). 287 of 74,607 sites flagged. This rule was added after seeing the 2020-2021 results, so the screened lists are an optimistic, exploratory check, not a clean test.

| list                      |   flagged_sites |
|:--------------------------|----------------:|
| EB, major weight 3 (main) |               5 |
| raw count                 |               0 |
| EB, major weight 1        |               2 |
| raw minor + 3*major       |               4 |

## Bootstrap (crashes per year, 95% interval)

| measure   | comparison                                                                     |    mean |   ci_low |   ci_high |   share_of_reps_above_0 |
|:----------|:-------------------------------------------------------------------------------|--------:|---------:|----------:|------------------------:|
| total     | EB, major weight 3 (main)                                                      | 4143.64 |  3789.34 |   4517.92 |                  nan    |
| total     | raw count                                                                      | 4982.60 |  4509.90 |   5478.82 |                  nan    |
| total     | EB, major weight 1                                                             | 4664.08 |  4208.11 |   5144.48 |                  nan    |
| total     | raw minor + 3*major                                                            | 4328.13 |  3960.78 |   4709.31 |                  nan    |
| total     | EB, continuity screen (post-hoc)                                               | 4294.78 |  3912.82 |   4688.82 |                  nan    |
| total     | raw count, continuity screen (post-hoc)                                        | 4982.60 |  4509.90 |   5478.82 |                  nan    |
| total     | EB, major weight 3 (main) minus raw count                                      | -838.96 |  -984.86 |   -702.48 |                    0.00 |
| total     | EB, major weight 1 minus raw count                                             | -318.51 |  -378.74 |   -261.32 |                    0.00 |
| total     | EB, major weight 3 (main) minus raw minor + 3*major                            | -184.49 |  -233.84 |   -136.41 |                    0.00 |
| total     | EB, continuity screen (post-hoc) minus raw count, continuity screen (post-hoc) | -687.82 |  -818.96 |   -567.09 |                    0.00 |
| major     | EB, major weight 3 (main)                                                      | 1463.53 |  1383.04 |   1540.95 |                  nan    |
| major     | raw count                                                                      | 1367.02 |  1285.62 |   1452.52 |                  nan    |
| major     | EB, major weight 1                                                             | 1329.61 |  1253.62 |   1405.54 |                  nan    |
| major     | raw minor + 3*major                                                            | 1466.63 |  1390.05 |   1545.94 |                  nan    |
| major     | EB, continuity screen (post-hoc)                                               | 1514.04 |  1429.52 |   1595.92 |                  nan    |
| major     | raw count, continuity screen (post-hoc)                                        | 1367.02 |  1285.62 |   1452.52 |                  nan    |
| major     | EB, major weight 3 (main) minus raw count                                      |   96.51 |    57.96 |    133.92 |                    1.00 |
| major     | EB, major weight 1 minus raw count                                             |  -37.41 |   -68.45 |     -8.48 |                    0.00 |
| major     | EB, major weight 3 (main) minus raw minor + 3*major                            |   -3.10 |   -27.48 |     23.98 |                    0.40 |
| major     | EB, continuity screen (post-hoc) minus raw count, continuity screen (post-hoc) |  147.01 |   110.41 |    185.87 |                    1.00 |
| weighted  | EB, major weight 3 (main)                                                      | 7070.71 |  6613.46 |   7535.48 |                  nan    |
| weighted  | raw count                                                                      | 7716.64 |  7135.49 |   8304.83 |                  nan    |
| weighted  | EB, major weight 1                                                             | 7323.30 |  6758.37 |   7895.71 |                  nan    |
| weighted  | raw minor + 3*major                                                            | 7261.39 |  6797.85 |   7723.75 |                  nan    |
| weighted  | EB, continuity screen (post-hoc)                                               | 7322.85 |  6831.74 |   7816.70 |                  nan    |
| weighted  | raw count, continuity screen (post-hoc)                                        | 7716.64 |  7135.49 |   8304.83 |                  nan    |
| weighted  | EB, major weight 3 (main) minus raw count                                      | -645.94 |  -841.92 |   -464.67 |                    0.00 |
| weighted  | EB, major weight 1 minus raw count                                             | -393.34 |  -495.69 |   -298.30 |                    0.00 |
| weighted  | EB, major weight 3 (main) minus raw minor + 3*major                            | -190.69 |  -279.31 |   -104.43 |                    0.00 |
| weighted  | EB, continuity screen (post-hoc) minus raw count, continuity screen (post-hoc) | -393.80 |  -570.61 |   -225.83 |                    0.00 |

## Robustness: sites by location only (ignoring road names)

| list                      |   strict_total_per_year |   location_only_total_per_year |   strict_major_per_year |   location_only_major_per_year |
|:--------------------------|------------------------:|-------------------------------:|------------------------:|-------------------------------:|
| EB, major weight 3 (main) |                  4149.7 |                         5925.9 |                  1463.0 |                         1965.7 |
| raw count                 |                  4989.6 |                         6474.1 |                  1367.1 |                         1702.3 |
| EB, major weight 1        |                  4670.8 |                         6417.6 |                  1329.6 |                         1699.8 |
| raw minor + 3*major       |                  4335.0 |                         6034.9 |                  1466.5 |                         1974.6 |

strict = crashes matched to the site by the Phase 3 rules (street stretches by name). location_only = every 2020-2021 crash in the site's circle or 500 m cell, whatever its road name (a loose upper bound: a cell can also hold a freeway). If a source renames a road, the strict count misses those crashes; the location-only count does not.

## Major crashes by reporting source (2020-2021)

| source   |   crashes |   major |   major_share | list                      |
|:---------|----------:|--------:|--------------:|:--------------------------|
| Source1  |      4184 |      38 |         0.009 | EB, major weight 3 (main) |
| Source2  |      3545 |    2476 |         0.698 | EB, major weight 3 (main) |
| Source3  |       576 |     414 |         0.719 | EB, major weight 3 (main) |
| Source1  |      5259 |      99 |         0.019 | raw count                 |
| Source2  |      4084 |    2281 |         0.559 | raw count                 |
| Source3  |       643 |     356 |         0.554 | raw count                 |

Sources code severity differently, so the fair comparison of major shares is within one source.

## Method consistency and total rank difference (same method in both periods)

| method             |   method_consistency |   total_rank_difference |
|:-------------------|---------------------:|------------------------:|
| raw count          |                   26 |                    4745 |
| EB, major weight 3 |                   22 |                  138810 |

The EB list made with the before period cut at 2019-08-31 shares 47 of 50 sites with the main EB list.

## Sites that only one method picked

| group              |   sites |   before_per_year |   trend_per_year |   after_per_year |   after_major_per_year |
|:-------------------|--------:|------------------:|-----------------:|-----------------:|-----------------------:|
| in EB top 50 only  |      17 |           1449.62 |          1075.64 |           708.02 |                 301.29 |
| in raw top 50 only |      17 |           1934.77 |          2012.23 |          1547.94 |                 205.36 |

| group              | roads                      | city             |   n_before |   n_major |   source2_share | flagged_2019   |   before_per_year |   trend_per_year |   after_per_year |   after_major_per_year |   after_vs_trend |
|:-------------------|:---------------------------|:-----------------|-----------:|----------:|----------------:|:---------------|------------------:|-----------------:|-----------------:|-----------------------:|-----------------:|
| in raw top 50 only | NIMITZ FWY & I-880         | Hayward          |        413 |       243 |            0.55 | False          |            109.31 |           160.91 |           126.41 |                  39.97 |             0.79 |
| in raw top 50 only | I-10 & CA-57               | San Dimas        |        397 |       283 |            0.94 | False          |            105.08 |            67.95 |            96.93 |                  43.97 |             1.43 |
| in raw top 50 only | I-880 & BAYSHORE FWY       | San Jose         |        495 |       202 |            0.69 | False          |            131.01 |           151.88 |           116.92 |                  23.48 |             0.77 |
| in raw top 50 only | I-405 & SAN DIEGO FWY      | Sherman Oaks     |        376 |       152 |            0.68 | False          |             99.52 |           123.09 |           104.93 |                  12.49 |             0.85 |
| in raw top 50 only | I-605 & CA-60              | Whittier         |        417 |       221 |            0.90 | False          |            110.37 |            80.36 |            39.97 |                   5.00 |             0.50 |
| in raw top 50 only | I-580 & CA-24              | Oakland          |        384 |       220 |            0.82 | False          |            101.63 |            89.22 |            68.45 |                  24.48 |             0.77 |
| in raw top 50 only | SANTA CRUZ HWY             | Los Gatos        |        677 |        23 |            0.69 | False          |            179.18 |           207.11 |           144.90 |                  12.99 |             0.70 |
| in raw top 50 only | RONALD REAGAN FWY & I-405  | Granada Hills    |        377 |       141 |            0.74 | False          |             99.78 |           111.70 |            78.45 |                  11.99 |             0.70 |
| in raw top 50 only | CA-110 & SANTA ANA FWY     | Los Angeles      |        495 |        15 |            0.96 | False          |            131.01 |            75.77 |            52.96 |                   0.50 |             0.70 |
| in raw top 50 only | I-405 & CA-55              | Santa Ana        |        373 |       126 |            0.68 | False          |             98.72 |           123.63 |           110.92 |                  13.49 |             0.90 |
| in raw top 50 only | S AZUSA AVE                | Rowland Heights  |        404 |         8 |            0.88 | False          |            106.93 |            80.43 |            45.97 |                   0.50 |             0.57 |
| in raw top 50 only | S HACIENDA BLVD            | Hacienda Heights |        392 |         7 |            0.78 | False          |            103.75 |           102.19 |            49.47 |                   0.00 |             0.48 |
| in raw top 50 only | POMONA FWY & CA-57         | Diamond Bar      |        537 |         9 |            0.79 | False          |            142.13 |           142.10 |           104.43 |                   0.50 |             0.73 |
| in raw top 50 only | CA-57 & CA-60              | Diamond Bar      |        376 |         8 |            0.81 | False          |             99.52 |            95.34 |            90.94 |                   0.50 |             0.95 |
| in raw top 50 only | SANTA CRUZ HWY             | Los Gatos        |        459 |        17 |            0.68 | False          |            121.49 |           146.65 |            93.94 |                  13.49 |             0.64 |
| in raw top 50 only | JAMES LICK FWY             | San Francisco    |        365 |        14 |            0.58 | False          |             96.61 |           133.72 |            76.45 |                   1.50 |             0.57 |
| in raw top 50 only | POMONA FWY & CA-57         | Diamond Bar      |        373 |        19 |            0.68 | False          |             98.72 |           120.17 |           145.90 |                   0.50 |             1.21 |
| in EB top 50 only  | I-405 & SAN DIEGO FWY      | Los Angeles      |        363 |       346 |            0.97 | True           |             96.08 |            55.16 |            33.48 |                   3.00 |             0.61 |
| in EB top 50 only  | I-10                       | Los Angeles      |        360 |       344 |            0.95 | False          |             95.28 |            55.34 |            63.46 |                  37.97 |             1.15 |
| in EB top 50 only  | SKIRBALL CENTER DR         | Los Angeles      |        330 |       327 |            0.93 | True           |             87.34 |            53.09 |             7.99 |                   7.00 |             0.15 |
| in EB top 50 only  | BEVERLY BLVD               | Whittier         |        339 |       287 |            0.79 | False          |             89.72 |            82.40 |            73.45 |                  31.98 |             0.89 |
| in EB top 50 only  | MANCHESTER AVE             | South Gate       |        292 |       288 |            0.99 | True           |             77.28 |            40.73 |             0.00 |                   0.00 |             0.00 |
| in EB top 50 only  | S LA BREA AVE              | Los Angeles      |        322 |       305 |            0.95 | False          |             85.22 |            54.21 |            51.96 |                  29.98 |             0.96 |
| in EB top 50 only  | S AZUSA AVE                | Azusa            |        308 |       274 |            0.90 | False          |             81.52 |            59.15 |            48.97 |                  29.98 |             0.83 |
| in EB top 50 only  | WHITTIER BLVD              | Whittier         |        291 |       278 |            0.99 | True           |             77.02 |            41.22 |             6.50 |                   0.00 |             0.16 |
| in EB top 50 only  | HARBOR FWY & I-405         | Gardena          |        308 |       295 |            0.94 | True           |             81.52 |            51.03 |            15.99 |                   6.00 |             0.31 |
| in EB top 50 only  | LAKEWOOD BLVD              | Downey           |        290 |       257 |            0.90 | False          |             76.76 |            55.73 |            35.48 |                  16.49 |             0.64 |
| in EB top 50 only  | I-10                       | West Covina      |        313 |       275 |            0.88 | False          |             82.84 |            64.51 |            49.47 |                  24.48 |             0.77 |
| in EB top 50 only  | FOOTHILL FWY               | Baldwin Park     |        306 |       267 |            0.89 | False          |             80.99 |            61.06 |            72.45 |                  37.97 |             1.19 |
| in EB top 50 only  | I-8 & I-15                 | San Diego        |        357 |       241 |            0.66 | False          |             94.49 |           118.91 |            78.45 |                  19.99 |             0.66 |
| in EB top 50 only  | SAN DIEGO FWY & I-405      | Long Beach       |        332 |       315 |            0.93 | False          |             87.87 |            56.19 |            37.47 |                  16.49 |             0.67 |
| in EB top 50 only  | RIVERSIDE DR & STADIUM WAY | Los Angeles      |        338 |       245 |            0.67 | False          |             89.46 |           108.81 |            25.98 |                   7.00 |             0.24 |
| in EB top 50 only  | I-80 & I-880               | Oakland          |        341 |       292 |            0.87 | False          |             90.25 |            71.17 |            47.97 |                  14.99 |             0.67 |
| in EB top 50 only  | I-10 & I-405               | Los Angeles      |        287 |       269 |            0.95 | False          |             75.96 |            46.91 |            58.96 |                  17.99 |             1.26 |

## Coverage of the after period by source

| src     |   after_crashes |   matched_share |   matched_crashes |
|:--------|----------------:|----------------:|------------------:|
| Source1 |      414252.000 |           0.776 |        321545.000 |
| Source2 |      128088.000 |           0.913 |        116941.000 |
| Source3 |       22555.000 |           0.919 |         20720.000 |