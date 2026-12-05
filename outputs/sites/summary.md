# Sites - CA

Built from before-period crashes only. See docs/phase3_sites.md for the rules.

- crashes dropped for missing street: 2,121
- before-period crashes assigned: 659,473 of 659,473
- sites: 74,607

## Sites by type

| site_type       |   sites |   crashes |   median |   max |   share_of_crashes |
|:----------------|--------:|----------:|---------:|------:|-------------------:|
| freeway_segment |   14469 |    171414 |        2 |   826 |              0.26  |
| interchange     |    6269 |    271267 |       23 |  1227 |              0.411 |
| intersection    |   14524 |     92736 |        2 |   404 |              0.141 |
| street_segment  |   39345 |    124056 |        1 |   404 |              0.188 |

## Crashes per site (before period)

| n_before   |   sites |   share |
|:-----------|--------:|--------:|
| 1          |   36172 |   0.485 |
| 2-4        |   19870 |   0.266 |
| 5-9        |    7043 |   0.094 |
| 10-49      |    8304 |   0.111 |
| 50-199     |    2963 |   0.04  |
| 200+       |     255 |   0.003 |

## After period (2020-2021) matched to frozen sites

- matched: 459,206 of 564,895 (81.3%)

Matched share by source:

| Source   |   matched_share |
|:---------|----------------:|
| Source1  |           0.776 |
| Source2  |           0.913 |
| Source3  |           0.919 |

Matched crashes by site type:

| site_type       |   share |
|:----------------|--------:|
| interchange     |   0.384 |
| freeway_segment |   0.31  |
| street_segment  |   0.178 |
| intersection    |   0.127 |

## 15 sites with most before-period crashes (raw count, not the ranking)

| site_id           | site_type       | roads                                | city             |   n_before |   n_minor |   n_major |
|:------------------|:----------------|:-------------------------------------|:-----------------|-----------:|----------:|----------:|
| IC:-270037:66369  | interchange     | SAN FRANCISCO-OAKLAND BAY BRG & I-80 | San Francisco    |       1227 |       325 |       902 |
| FS:221:-748       | freeway_segment | I-605 & ARTESIA FWY                  | Cerritos         |        826 |       559 |       267 |
| IC:103641:-369689 | interchange     | I-105 & GLENN ANDERSON FWY           | Paramount        |        745 |       120 |       625 |
| IC:111188:-366331 | interchange     | I-605 & I-5                          | Downey           |        707 |        71 |       636 |
| IC:94776:-355917  | interchange     | CA-110 & I-10                        | Los Angeles      |        682 |       194 |       488 |
| IC:-238504:-8244  | interchange     | SANTA CRUZ HWY                       | Los Gatos        |        677 |       654 |        23 |
| IC:94316:-368026  | interchange     | I-105 & HARBOR FWY                   | Los Angeles      |        649 |        50 |       599 |
| IC:120064:-352544 | interchange     | I-605 & I-10                         | Baldwin Park     |        634 |        93 |       541 |
| IC:102455:-373905 | interchange     | ARTESIA FWY & I-710                  | Long Beach       |        572 |       328 |       244 |
| IC:136460:-358480 | interchange     | POMONA FWY & CA-57                   | Diamond Bar      |        537 |       528 |         9 |
| IC:136054:-388376 | interchange     | I-5 & SANTA ANA FWY                  | Tustin           |        533 |       277 |       256 |
| IC:131891:-384128 | interchange     | CA-22 & I-5                          | Orange           |        526 |       284 |       242 |
| IC:111680:-365350 | interchange     | SAN GABRIEL RIVER FWY & I-605        | Santa Fe Springs |        509 |        55 |       454 |
| IC:-263807:69943  | interchange     | EASTSHORE FWY & I-580                | Emeryville       |        508 |       229 |       279 |
| FS:153:-685       | freeway_segment | I-405 & US-101                       | Sherman Oaks     |        507 |       236 |       271 |

## Sensitivity to radius and cell size

|   intersection_radius_m |   interchange_radius_m |   segment_length_m |   sites |   share_crashes_at_intersections |   share_crashes_at_interchanges |   share_sites_with_1_crash |   median_crashes_per_site |   after_matched_share |
|------------------------:|-----------------------:|-------------------:|--------:|---------------------------------:|--------------------------------:|---------------------------:|--------------------------:|----------------------:|
|                      50 |                    150 |                500 |   75972 |                            0.124 |                           0.411 |                      0.49  |                         2 |                 0.811 |
|                      76 |                    150 |                500 |   74607 |                            0.141 |                           0.411 |                      0.485 |                         2 |                 0.813 |
|                     100 |                    150 |                500 |   73049 |                            0.153 |                           0.411 |                      0.481 |                         2 |                 0.816 |
|                      76 |                    100 |                500 |   75692 |                            0.141 |                           0.345 |                      0.478 |                         2 |                 0.813 |
|                      76 |                    250 |                500 |   72278 |                            0.141 |                           0.47  |                      0.497 |                         2 |                 0.814 |
|                      76 |                    150 |                300 |   81157 |                            0.141 |                           0.411 |                      0.504 |                         1 |                 0.789 |
|                      76 |                    150 |               1000 |   66049 |                            0.141 |                           0.411 |                      0.461 |                         2 |                 0.844 |