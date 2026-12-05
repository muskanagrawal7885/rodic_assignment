# EB ranking - CA

- before period 2016-03-22 to 2019-12-31 (3.78 years); 2020-2021 not used
- score = excess_minor + 3 x excess_major (crashes over the before period)
- alpha per site type (calibrated, Phase 4): interchange 0.261, intersection 1.25, freeway_segment 2.23, street_segment 1e+03
- **EB top 50 and raw-count top 50 share 33 sites**

## EB top 50

| site_id                    |   rank_eb |   rank_raw | site_type       | roads                                | city             |   n_before |   n_major |   mu_before |    w |   eb_total |   p_major_post |   score |   prob_above_expected |
|:---------------------------|----------:|-----------:|:----------------|:-------------------------------------|:-----------------|-----------:|----------:|------------:|-----:|-----------:|---------------:|--------:|----------------------:|
| IC:-270037:66369           |         1 |          1 | interchange     | SAN FRANCISCO-OAKLAND BAY BRG & I-80 | San Francisco    |       1227 |       902 |        9.71 | 0.28 |     882.03 |           0.73 | 2161.24 |                  1.00 |
| IC:103641:-369689          |         2 |          3 | interchange     | I-105 & GLENN ANDERSON FWY           | Paramount        |        745 |       625 |       81.30 | 0.05 |     715.07 |           0.84 | 1709.12 |                  1.00 |
| IC:111188:-366331          |         3 |          4 | interchange     | I-605 & I-5                          | Downey           |        707 |       636 |       79.00 | 0.05 |     677.90 |           0.90 | 1696.30 |                  1.00 |
| IC:94316:-368026           |         4 |          7 | interchange     | I-105 & HARBOR FWY                   | Los Angeles      |        649 |       599 |       74.17 | 0.05 |     620.71 |           0.92 | 1570.73 |                  1.00 |
| IC:94776:-355917           |         5 |          5 | interchange     | CA-110 & I-10                        | Los Angeles      |        682 |       488 |       50.36 | 0.07 |     637.26 |           0.71 | 1477.07 |                  1.00 |
| IC:120064:-352544          |         6 |          8 | interchange     | I-605 & I-10                         | Baldwin Park     |        634 |       541 |       78.58 | 0.05 |     608.13 |           0.85 | 1447.37 |                  1.00 |
| FS:221:-748                |         7 |          2 | freeway_segment | I-605 & ARTESIA FWY                  | Cerritos         |        826 |       267 |       19.06 | 0.02 |     807.42 |           0.32 | 1285.18 |                  1.00 |
| IC:111680:-365350          |         8 |         13 | interchange     | SAN GABRIEL RIVER FWY & I-605        | Santa Fe Springs |        509 |       454 |       68.14 | 0.05 |     485.49 |           0.89 | 1205.16 |                  1.00 |
| FS:201:-737                |         9 |         19 | freeway_segment | I-105 & GLENN ANDERSON FWY           | Lynwood          |        485 |       397 |       28.26 | 0.02 |     477.86 |           0.82 | 1185.94 |                  1.00 |
| IC:-264528:68077           |        10 |         16 | interchange     | I-80 & I-880                         | Oakland          |        507 |       446 |       47.23 | 0.08 |     472.44 |           0.88 | 1181.83 |                  1.00 |
| SS:FLORENCE AVE:209:-728   |        11 |         28 | street_segment  | FLORENCE AVE                         | Bell Gardens     |        404 |       362 |        4.34 | 0.00 |     403.91 |           0.90 | 1119.98 |                  1.00 |
| FS:268:-694                |        12 |         25 | freeway_segment | FOOTHILL FWY & CA-210                | Glendora         |        414 |       341 |        7.71 | 0.06 |     391.64 |           0.82 | 1020.45 |                  1.00 |
| INT:76787:-341172          |        13 |         27 | intersection    | BURBANK BLVD                         | Van Nuys         |        404 |       360 |        6.95 | 0.10 |     363.01 |           0.89 |  999.38 |                  1.00 |
| FS:156:-709                |        14 |         51 | freeway_segment | I-405 & SAN DIEGO FWY                | Los Angeles      |        363 |       346 |       19.06 | 0.02 |     355.08 |           0.95 |  981.93 |                  1.00 |
| FS:153:-685                |        15 |         15 | freeway_segment | I-405 & US-101                       | Sherman Oaks     |        507 |       271 |       19.06 | 0.02 |     495.77 |           0.54 |  979.68 |                  1.00 |
| FS:178:-713                |        16 |         53 | freeway_segment | I-10                                 | Los Angeles      |        360 |       344 |       19.06 | 0.02 |     352.15 |           0.95 |  975.35 |                  1.00 |
| FS:263:-693                |        17 |         43 | freeway_segment | FOOTHILL FWY & I-210                 | Glendora         |        373 |       334 |        7.71 | 0.06 |     352.89 |           0.89 |  967.98 |                  1.00 |
| FS:324:-704                |        18 |         37 | freeway_segment | I-15 & I-10                          | Ontario          |        378 |       325 |       19.06 | 0.02 |     369.74 |           0.86 |  957.08 |                  1.00 |
| IC:104183:-358167          |        19 |         30 | interchange     | LONG BEACH FWY & I-5                 | Los Angeles      |        403 |       358 |       67.39 | 0.05 |     384.91 |           0.88 |  925.04 |                  1.00 |
| FS:222:-733                |        20 |         21 | freeway_segment | I-5 & SAN GABRIEL RIVER FWY          | Downey           |        451 |       265 |       19.24 | 0.02 |     441.15 |           0.59 |  916.97 |                  1.00 |
| IC:-263807:69943           |        21 |         14 | interchange     | EASTSHORE FWY & I-580                | Emeryville       |        508 |       279 |       48.50 | 0.07 |     474.30 |           0.55 |  914.53 |                  1.00 |
| INT:75828:-346669          |        22 |         70 | intersection    | SKIRBALL CENTER DR                   | Los Angeles      |        330 |       327 |       17.35 | 0.04 |     316.22 |           0.99 |  908.83 |                  1.00 |
| IC:86159:-367946           |        23 |         22 | interchange     | I-405 & SAN DIEGO FWY                | Inglewood        |        436 |       342 |       64.71 | 0.06 |     415.21 |           0.78 |  907.78 |                  1.00 |
| SS:BEVERLY BLVD:228:-719   |        24 |         66 | street_segment  | BEVERLY BLVD                         | Whittier         |        339 |       287 |        4.34 | 0.00 |     338.92 |           0.85 |  905.19 |                  1.00 |
| IC:112830:-362700          |        25 |         38 | interchange     | SAN GABRIEL RIVER FWY & I-605        | Whittier         |        378 |       362 |       67.90 | 0.05 |     361.41 |           0.95 |  903.23 |                  1.00 |
| INT:94281:-364520          |        26 |         31 | intersection    | W MANCHESTER AVE                     | Los Angeles      |        398 |       314 |        6.07 | 0.12 |     352.38 |           0.79 |  898.72 |                  1.00 |
| SS:VALLEY BLVD:239:-708    |        27 |         50 | street_segment  | VALLEY BLVD                          | La Puente        |        365 |       270 |        4.35 | 0.00 |     364.92 |           0.74 |  897.35 |                  1.00 |
| IC:102455:-373905          |        28 |          9 | interchange     | ARTESIA FWY & I-710                  | Long Beach       |        572 |       244 |       66.92 | 0.05 |     544.60 |           0.43 |  877.42 |                  1.00 |
| IC:131891:-384128          |        29 |         12 | interchange     | CA-22 & I-5                          | Orange           |        526 |       242 |       33.36 | 0.10 |     475.16 |           0.46 |  866.05 |                  1.00 |
| SS:MANCHESTER AVE:208:-732 |        30 |        103 | street_segment  | MANCHESTER AVE                       | South Gate       |        292 |       288 |        4.34 | 0.00 |     291.93 |           0.98 |  859.84 |                  1.00 |
| INT:87769:-356379          |        31 |         73 | intersection    | S LA BREA AVE                        | Los Angeles      |        322 |       305 |       20.95 | 0.04 |     310.92 |           0.95 |  852.39 |                  1.00 |
| IC:123921:-344865          |        32 |         39 | interchange     | FOOTHILL FWY & I-605                 | Baldwin Park     |        378 |       326 |       61.35 | 0.06 |     359.35 |           0.86 |  851.10 |                  1.00 |
| SS:S AZUSA AVE:257:-693    |        33 |         84 | street_segment  | S AZUSA AVE                          | Azusa            |        308 |       274 |        4.34 | 0.00 |     307.93 |           0.89 |  848.05 |                  1.00 |
| IC:81509:-358951           |        34 |         23 | interchange     | SAN DIEGO FWY & I-405                | Culver City      |        434 |       281 |       47.90 | 0.07 |     405.35 |           0.64 |  843.31 |                  1.00 |
| IC:134890:-351930          |        35 |         46 | interchange     | I-10                                 | Covina           |        370 |       364 |       83.16 | 0.04 |     357.34 |           0.98 |  840.85 |                  1.00 |
| SS:WHITTIER BLVD:227:-722  |        36 |        104 | street_segment  | WHITTIER BLVD                        | Whittier         |        291 |       278 |        4.34 | 0.00 |     290.93 |           0.95 |  838.88 |                  1.00 |
| FS:188:-752                |        37 |         83 | freeway_segment | HARBOR FWY & I-405                   | Gardena          |        308 |       295 |        7.71 | 0.06 |     291.47 |           0.95 |  832.22 |                  1.00 |
| IC:136054:-388376          |        38 |         11 | interchange     | I-5 & SANTA ANA FWY                  | Tustin           |        533 |       256 |       81.95 | 0.04 |     512.82 |           0.48 |  815.75 |                  1.00 |
| IC:117410:-352272          |        39 |         34 | interchange     | I-10                                 | El Monte         |        390 |       313 |       62.56 | 0.06 |     371.07 |           0.80 |  813.03 |                  1.00 |
| IC:103729:-367662          |        40 |         36 | interchange     | LONG BEACH FWY & IMPERIAL HWY        | Lynwood          |        379 |       294 |       55.01 | 0.07 |     357.87 |           0.77 |  803.85 |                  1.00 |
| SS:LAKEWOOD BLVD:219:-730  |        41 |        108 | street_segment  | LAKEWOOD BLVD                        | Downey           |        290 |       257 |        4.34 | 0.00 |     289.93 |           0.88 |  796.07 |                  1.00 |
| FS:257:-704                |        42 |         80 | freeway_segment | I-10                                 | West Covina      |        313 |       275 |       19.06 | 0.02 |     306.23 |           0.88 |  795.81 |                  1.00 |
| IC:126822:-351678          |        43 |         49 | interchange     | I-10                                 | West Covina      |        365 |       340 |       81.99 | 0.04 |     352.34 |           0.93 |  795.37 |                  1.00 |
| FS:252:-691                |        44 |         85 | freeway_segment | FOOTHILL FWY                         | Baldwin Park     |        306 |       267 |        7.71 | 0.06 |     289.58 |           0.87 |  778.07 |                  1.00 |
| IC:83288:-361557           |        45 |         47 | interchange     | I-405 & SAN DIEGO FWY                | Culver City      |        369 |       291 |       45.79 | 0.08 |     344.00 |           0.79 |  776.70 |                  1.00 |
| FS:410:-988                |        46 |         54 | freeway_segment | I-8 & I-15                           | San Diego        |        357 |       241 |       19.06 | 0.02 |     349.22 |           0.67 |  776.20 |                  1.00 |
| IC:104970:-380693          |        47 |         68 | interchange     | SAN DIEGO FWY & I-405                | Long Beach       |        332 |       315 |       65.13 | 0.06 |     317.14 |           0.94 |  774.60 |                  1.00 |
| INT:97434:-349450          |        48 |         67 | intersection    | RIVERSIDE DR & STADIUM WAY           | Los Angeles      |        338 |       245 |       22.68 | 0.03 |     327.25 |           0.72 |  763.50 |                  1.00 |
| IC:-265577:67965           |        49 |         64 | interchange     | I-80 & I-880                         | Oakland          |        341 |       292 |       30.28 | 0.11 |     306.04 |           0.85 |  758.86 |                  1.00 |
| FS:160:-714                |        50 |        113 | freeway_segment | I-10 & I-405                         | Los Angeles      |        287 |       269 |       19.06 | 0.02 |     280.83 |           0.94 |  757.50 |                  1.00 |

w = weight on the model's expected value; eb_total = EB estimate of crashes in the before period; prob_above_expected = P(true mean > mu).

## What makes the two lists differ

| ranking                              |   overlap_with_raw |
|:-------------------------------------|-------------------:|
| raw count                            |                 50 |
| EB estimate (shrinkage only)         |                 48 |
| EB minus expected (excess), weight 1 |                 41 |
| excess, major weight 3 (final)       |                 33 |

- weight on the expected value in the EB top 50: 0.00-0.28, so EB trusts these sites' own counts and shrinkage changes little at the top
- mean major share: EB top 50 0.81, raw top 50 0.59

## Site types in each list

| site_type       |   EB top 50 |   raw top 50 |
|:----------------|------------:|-------------:|
| interchange     |          24 |           34 |
| freeway_segment |          14 |           10 |
| street_segment  |           7 |            4 |
| intersection    |           5 |            2 |

## In the EB top 50 but not the raw top 50

| site_id                    |   rank_eb |   rank_raw | site_type       | roads                      | city         |   n_before |   n_major |   mu_before |   eb_total |   score |
|:---------------------------|----------:|-----------:|:----------------|:---------------------------|:-------------|-----------:|----------:|------------:|-----------:|--------:|
| FS:156:-709                |        14 |         51 | freeway_segment | I-405 & SAN DIEGO FWY      | Los Angeles  |        363 |       346 |       19.06 |     355.08 |  981.93 |
| FS:178:-713                |        16 |         53 | freeway_segment | I-10                       | Los Angeles  |        360 |       344 |       19.06 |     352.15 |  975.35 |
| INT:75828:-346669          |        22 |         70 | intersection    | SKIRBALL CENTER DR         | Los Angeles  |        330 |       327 |       17.35 |     316.22 |  908.83 |
| SS:BEVERLY BLVD:228:-719   |        24 |         66 | street_segment  | BEVERLY BLVD               | Whittier     |        339 |       287 |        4.34 |     338.92 |  905.19 |
| SS:MANCHESTER AVE:208:-732 |        30 |        103 | street_segment  | MANCHESTER AVE             | South Gate   |        292 |       288 |        4.34 |     291.93 |  859.84 |
| INT:87769:-356379          |        31 |         73 | intersection    | S LA BREA AVE              | Los Angeles  |        322 |       305 |       20.95 |     310.92 |  852.39 |
| SS:S AZUSA AVE:257:-693    |        33 |         84 | street_segment  | S AZUSA AVE                | Azusa        |        308 |       274 |        4.34 |     307.93 |  848.05 |
| SS:WHITTIER BLVD:227:-722  |        36 |        104 | street_segment  | WHITTIER BLVD              | Whittier     |        291 |       278 |        4.34 |     290.93 |  838.88 |
| FS:188:-752                |        37 |         83 | freeway_segment | HARBOR FWY & I-405         | Gardena      |        308 |       295 |        7.71 |     291.47 |  832.22 |
| SS:LAKEWOOD BLVD:219:-730  |        41 |        108 | street_segment  | LAKEWOOD BLVD              | Downey       |        290 |       257 |        4.34 |     289.93 |  796.07 |
| FS:257:-704                |        42 |         80 | freeway_segment | I-10                       | West Covina  |        313 |       275 |       19.06 |     306.23 |  795.81 |
| FS:252:-691                |        44 |         85 | freeway_segment | FOOTHILL FWY               | Baldwin Park |        306 |       267 |        7.71 |     289.58 |  778.07 |
| FS:410:-988                |        46 |         54 | freeway_segment | I-8 & I-15                 | San Diego    |        357 |       241 |       19.06 |     349.22 |  776.20 |
| IC:104970:-380693          |        47 |         68 | interchange     | SAN DIEGO FWY & I-405      | Long Beach   |        332 |       315 |       65.13 |     317.14 |  774.60 |
| INT:97434:-349450          |        48 |         67 | intersection    | RIVERSIDE DR & STADIUM WAY | Los Angeles  |        338 |       245 |       22.68 |     327.25 |  763.50 |
| IC:-265577:67965           |        49 |         64 | interchange     | I-80 & I-880               | Oakland      |        341 |       292 |       30.28 |     306.04 |  758.86 |
| FS:160:-714                |        50 |        113 | freeway_segment | I-10 & I-405               | Los Angeles  |        287 |       269 |       19.06 |     280.83 |  757.50 |

## In the raw top 50 but not the EB top 50

| site_id                     |   rank_eb |   rank_raw | site_type       | roads                     | city             |   n_before |   n_major |   mu_before |   eb_total |   score |
|:----------------------------|----------:|-----------:|:----------------|:--------------------------|:-----------------|-----------:|----------:|------------:|-----------:|--------:|
| IC:-238504:-8244            |        86 |          6 | interchange     | SANTA CRUZ HWY            | Los Gatos        |        677 |        23 |       27.80 |     598.23 |  593.77 |
| IC:136460:-358480           |       191 |         10 | interchange     | POMONA FWY & CA-57        | Diamond Bar      |        537 |         9 |       68.15 |     512.00 |  397.78 |
| FS:194:-707                 |       133 |         17 | freeway_segment | CA-110 & SANTA ANA FWY    | Los Angeles      |        495 |        15 |       13.88 |     479.93 |  491.54 |
| IC:-230445:15847            |        65 |         18 | interchange     | I-880 & BAYSHORE FWY      | San Jose         |        495 |       202 |       69.08 |     472.58 |  697.66 |
| IC:-238229:-6793            |       235 |         20 | interchange     | SANTA CRUZ HWY            | Los Gatos        |        459 |        17 |       61.13 |     435.49 |  358.17 |
| IC:117678:-355915           |        80 |         24 | interchange     | I-605 & CA-60             | Whittier         |        417 |       221 |       81.32 |     401.87 |  620.05 |
| IC:-247805:50150            |        56 |         26 | interchange     | NIMITZ FWY & I-880        | Hayward          |        413 |       243 |       67.55 |     394.42 |  741.36 |
| SS:S AZUSA AVE:253:-721     |       180 |         29 | street_segment  | S AZUSA AVE               | Rowland Heights  |        404 |         8 |        4.34 |     403.91 |  413.28 |
| IC:137890:-352335           |        61 |         32 | interchange     | I-10 & CA-57              | San Dimas        |        397 |       283 |       83.35 |     383.19 |  712.24 |
| SS:S HACIENDA BLVD:246:-718 |       190 |         33 | street_segment  | S HACIENDA BLVD           | Hacienda Heights |        392 |         7 |        4.34 |     391.91 |  399.37 |
| IC:-261254:67835            |        84 |         35 | interchange     | I-580 & CA-24             | Oakland          |        384 |       220 |       73.63 |     368.62 |  605.69 |
| IC:76246:-330825            |       127 |         40 | interchange     | RONALD REAGAN FWY & I-405 | Granada Hills    |        377 |       141 |       65.36 |     359.71 |  503.82 |
| FS:153:-686                 |        79 |         41 | freeway_segment | I-405 & SAN DIEGO FWY     | Sherman Oaks     |        376 |       152 |       19.06 |     367.78 |  622.03 |
| FS:270:-719                 |       224 |         42 | freeway_segment | CA-57 & CA-60             | Diamond Bar      |        376 |         8 |       13.88 |     364.65 |  363.53 |
| IC:132356:-394306           |       178 |         44 | interchange     | I-405 & CA-55             | Santa Ana        |        373 |       126 |       78.14 |     359.19 |  420.59 |
| IC:137315:-357195           |       358 |         45 | interchange     | POMONA FWY & CA-57        | Diamond Bar      |        373 |        19 |       67.75 |     356.63 |  270.92 |
| IC:-273409:60271            |       306 |         48 | interchange     | JAMES LICK FWY            | San Francisco    |        365 |        14 |       37.27 |     334.39 |  300.23 |

## Sensitivity of the top 50

| variant                                          |   overlap_with_main_top50 |   overlap_with_raw_top50 |
|:-------------------------------------------------|--------------------------:|-------------------------:|
| major weight 1                                   |                        36 |                       41 |
| major weight 2                                   |                        47 |                       36 |
| major weight 3                                   |                        50 |                       33 |
| major weight 5                                   |                        47 |                       32 |
| ML alpha instead of calibrated                   |                        44 |                       33 |
| mu without crash-flag shares (type + road class) |                        47 |                       34 |
| rank by EB_total (not excess)                    |                        34 |                       48 |
| rank by EB minor + W*major (not excess)          |                        43 |                       36 |
| raw weighted count (minor + 3*major)             |                        42 |                       36 |

## Top-50 sites with an expected value in the lowest 10% for their type

5 sites. Their attributes (crash-flag shares) predict few crashes, so part of their excess comes from the model; check these in the site sheets (Phase 8).

| site_id          |   rank_eb | site_type       | roads                                |   n_before |   mu_before |   share_stop |   share_traffic_signal |   share_junction |
|:-----------------|----------:|:----------------|:-------------------------------------|-----------:|------------:|-------------:|-----------------------:|-----------------:|
| IC:-270037:66369 |         1 | interchange     | SAN FRANCISCO-OAKLAND BAY BRG & I-80 |       1227 |        9.71 |         0.72 |                   0.00 |             0.31 |
| FS:268:-694      |        12 | freeway_segment | FOOTHILL FWY & CA-210                |        414 |        7.71 |         0.00 |                   0.00 |             0.00 |
| FS:263:-693      |        17 | freeway_segment | FOOTHILL FWY & I-210                 |        373 |        7.71 |         0.00 |                   0.00 |             0.00 |
| FS:188:-752      |        37 | freeway_segment | HARBOR FWY & I-405                   |        308 |        7.71 |         0.00 |                   0.00 |             0.00 |
| FS:252:-691      |        44 | freeway_segment | FOOTHILL FWY                         |        306 |        7.71 |         0.00 |                   0.00 |             0.00 |