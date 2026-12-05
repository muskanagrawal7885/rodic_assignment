# Expected-crash model - CA

- before period: 2016-03-22 to 2019-12-31 = **3.78 years** (offset log(years))
- sites: 74,607; held out for the predictive comparison: 20% (seed 42)
- split check: 2016-03-22 to 2018-01-01 (1.78 y) predicts 2018-01-01 to 2019-12-31 (2.00 y)
- **prior used for EB (Phase 5): ordinary NB mu, alpha calibrated on the split check**

## 1. Poisson vs NB (all fits)

| scope           | family            | truncated   |   params |      loglik |         aic |     alpha |   degenerate |   median_mu |   pearson_dispersion |   heldout_loglik_per_site |
|:----------------|:------------------|:------------|---------:|------------:|------------:|----------:|-------------:|------------:|---------------------:|--------------------------:|
| pooled          | poisson           | True        |   14.000 | -650184.571 | 1300397.141 |     0.000 |        0.000 |       4.018 |               45.983 |                    -8.823 |
| pooled          | poisson           | False       |   14.000 | -653234.823 | 1306497.645 |     0.000 |        0.000 |       4.137 |               42.822 |                    -8.866 |
| pooled          | negative_binomial | True        |   15.000 | -168490.523 |  337011.046 | 53075.422 |        1.000 |       0.000 |                4.823 |                    -2.271 |
| pooled          | negative_binomial | False       |   15.000 | -207168.725 |  414367.449 |     1.216 |        0.000 |       4.121 |                5.015 |                    -2.788 |
| interchange     | poisson           | True        |    8.000 | -154392.027 |  308800.054 |     0.000 |        0.000 |      41.738 |               92.498 |                   -24.803 |
| interchange     | poisson           | False       |    8.000 | -154394.771 |  308805.541 |     0.000 |        0.000 |      41.739 |               92.041 |                   -24.803 |
| interchange     | negative_binomial | True        |    9.000 |  -28509.714 |   57037.427 |     1.448 |        0.000 |      40.247 |                4.119 |                    -4.613 |
| interchange     | negative_binomial | False       |    9.000 |  -28866.904 |   57751.808 |     1.091 |        0.000 |      42.638 |                4.002 |                    -4.664 |
| intersection    | poisson           | True        |    8.000 |  -96406.055 |  192828.110 |     0.000 |        0.000 |       4.978 |               27.130 |                    -7.141 |
| intersection    | poisson           | False       |    8.000 |  -97090.057 |  194196.114 |     0.000 |        0.000 |       5.065 |               25.568 |                    -7.192 |
| intersection    | negative_binomial | True        |    9.000 |  -32629.607 |   65277.214 | 97995.625 |        1.000 |       0.000 |                2.430 |                    -2.255 |
| intersection    | negative_binomial | False       |    9.000 |  -39435.647 |   78889.294 |     1.096 |        0.000 |       5.140 |                3.108 |                    -2.737 |
| freeway_segment | poisson           | True        |    8.000 | -214590.877 |  429197.754 |     0.000 |        0.000 |       7.702 |               64.962 |                   -14.200 |
| freeway_segment | poisson           | False       |    8.000 | -214594.512 |  429205.024 |     0.000 |        0.000 |       7.706 |               64.852 |                   -14.200 |
| freeway_segment | negative_binomial | True        |    9.000 |  -41523.397 |   83064.794 |  3436.953 |        1.000 |       0.007 |                2.306 |                    -2.903 |
| freeway_segment | negative_binomial | False       |    9.000 |  -48207.434 |   96432.867 |     1.777 |        0.000 |       7.710 |                3.225 |                    -3.344 |
| street_segment  | poisson           | True        |    8.000 | -174935.755 |  349887.510 |     0.000 |        0.000 |       2.577 |               36.469 |                    -4.667 |
| street_segment  | poisson           | False       |    8.000 | -177596.090 |  355208.181 |     0.000 |        0.000 |       2.789 |               31.327 |                    -4.737 |
| street_segment  | negative_binomial | True        |  nan     |     nan     |     nan     |   nan     |      nan     |     nan     |              nan     |                   nan     |
| street_segment  | negative_binomial | False       |    9.000 |  -89238.125 |  178494.249 |     1.005 |        0.000 |       2.790 |                6.958 |                    -2.271 |

degenerate = alpha above 1000: the truncated NB has run to the limit where only alpha*mu is identified (docs/phase4_model.md).

## Overdispersion: LR test of alpha = 0

| scope           | truncated   |   lr_statistic |   p_value |
|:----------------|:------------|---------------:|----------:|
| pooled          | True        |    963388.0953 |    0.0000 |
| pooled          | False       |    892132.1962 |    0.0000 |
| interchange     | True        |    251764.6269 |    0.0000 |
| interchange     | False       |    251055.7329 |    0.0000 |
| intersection    | True        |    127552.8957 |    0.0000 |
| intersection    | False       |    115308.8204 |    0.0000 |
| freeway_segment | True        |    346134.9604 |    0.0000 |
| freeway_segment | False       |    332774.1564 |    0.0000 |
| street_segment  | False       |    176715.9317 |    0.0000 |

## Pooled vs one model per site type (AIC, lower is better)

| family            | truncated   |   aic_pooled |   aic_per_type_total |
|:------------------|:------------|-------------:|---------------------:|
| negative_binomial | False       |       414367 |               411568 |
| poisson           | False       |      1306498 |              1287415 |
| poisson           | True        |      1300397 |              1280713 |

## Observed vs expected number of sites

| site_type       | crashes   |   observed_sites |   zt_poisson |   poisson |   zt_nb |     nb |
|:----------------|:----------|-----------------:|-------------:|----------:|--------:|-------:|
| interchange     | 1         |              383 |          9.5 |       9.4 |   361.2 |  241.0 |
| interchange     | 2         |              307 |         22.1 |      21.9 |   290.1 |  217.6 |
| interchange     | 3         |              289 |         40.3 |      40.0 |   247.9 |  199.8 |
| interchange     | 4         |              220 |         59.0 |      58.7 |   218.5 |  185.4 |
| interchange     | 5         |              201 |         72.0 |      71.8 |   196.3 |  173.1 |
| interchange     | 6-10      |              699 |        336.8 |     337.2 |   767.8 |  727.4 |
| interchange     | 11-20     |              896 |        587.2 |     587.6 |   992.9 | 1031.0 |
| interchange     | 21-50     |             1515 |       2847.6 |    2847.9 |  1494.7 | 1667.0 |
| interchange     | 51-100    |             1067 |       2270.9 |    2270.9 |   974.6 | 1102.1 |
| interchange     | 101+      |              692 |         23.6 |      23.6 |   725.0 |  724.7 |
| intersection    | 1         |             6384 |       1662.8 |    1422.8 |  5440.0 | 2733.2 |
| intersection    | 2         |             2323 |       1997.1 |    1884.6 |  2384.1 | 2067.3 |
| intersection    | 3         |             1265 |       1945.7 |    1970.5 |  1409.4 | 1609.2 |
| intersection    | 4         |              732 |       1723.2 |    1807.7 |   945.9 | 1275.5 |
| intersection    | 5         |              605 |       1458.0 |    1541.1 |   682.3 | 1025.0 |
| intersection    | 6-10      |             1368 |       3677.3 |    3819.9 |  1731.7 | 2951.7 |
| intersection    | 11-20     |              903 |       1360.3 |    1381.3 |  1088.0 | 1879.6 |
| intersection    | 21-50     |              655 |        696.6 |     693.9 |   642.0 |  844.5 |
| intersection    | 51-100    |              206 |          2.9 |       2.2 |   147.3 |  123.6 |
| intersection    | 101+      |               83 |          0.0 |       0.0 |    53.2 |   14.4 |
| freeway_segment | 1         |             5189 |         27.4 |      27.3 |  3840.1 | 1781.9 |
| freeway_segment | 2         |             2074 |        104.5 |     104.2 |  1865.0 | 1314.3 |
| freeway_segment | 3         |             1208 |        267.2 |     266.6 |  1207.9 | 1060.2 |
| freeway_segment | 4         |              718 |        514.9 |     514.0 |   880.3 |  892.0 |
| freeway_segment | 5         |              606 |        797.7 |     796.7 |   684.4 |  769.1 |
| freeway_segment | 6-10      |             1479 |       5449.4 |    5449.5 |  2046.3 | 2722.0 |
| freeway_segment | 11-20     |             1139 |       5913.8 |    5916.9 |  1742.5 | 2782.4 |
| freeway_segment | 21-50     |             1217 |       1394.0 |    1393.7 |  1503.8 | 2440.5 |
| freeway_segment | 51-100    |              569 |          0.0 |       0.0 |   503.8 |  605.5 |
| freeway_segment | 101+      |              270 |          0.0 |       0.0 |   194.9 |  101.2 |
| street_segment  | 1         |            24216 |       7515.4 |    6352.4 |   nan   | 9828.7 |
| street_segment  | 2         |             6436 |       9274.8 |    8773.1 |   nan   | 7279.5 |
| street_segment  | 3         |             2773 |       8333.5 |    8522.3 |   nan   | 5417.7 |
| street_segment  | 4         |             1525 |       6092.3 |    6566.2 |   nan   | 4049.5 |
| street_segment  | 5         |              925 |       3853.1 |    4289.1 |   nan   | 3039.1 |
| street_segment  | 6-10      |             1827 |       4215.0 |    4774.5 |   nan   | 7100.7 |
| street_segment  | 11-20     |              917 |         60.8 |      67.4 |   nan   | 2392.8 |
| street_segment  | 21-50     |              469 |          0.0 |       0.0 |   nan   |  236.8 |
| street_segment  | 51-100    |              172 |          0.0 |       0.0 |   nan   |    0.4 |
| street_segment  | 101+      |               85 |          0.0 |       0.0 |   nan   |    0.0 |

## 2. Split check inside the before period

| site_type       | method              |   sites |     alpha |   scale |   mean_poisson_deviance |   spearman |
|:----------------|:--------------------|--------:|----------:|--------:|------------------------:|-----------:|
| interchange     | raw_count           |    5596 |   nan     |   1.177 |                   7.577 |      0.850 |
| interchange     | eb_ordinary_nb      |    5596 |     1.072 |   1.177 |                   6.877 |      0.853 |
| interchange     | eb_truncated_nb     |    5596 |     1.766 |   1.182 |                   7.090 |      0.853 |
| interchange     | poisson_mean_only   |    5596 |   nan     |   1.177 |                  25.593 |      0.452 |
| interchange     | eb_calibrated_alpha |    5596 |     0.261 |   1.177 |                   6.330 |      0.856 |
| intersection    | raw_count           |    9377 |   nan     |   1.044 |                   4.418 |      0.615 |
| intersection    | eb_ordinary_nb      |    9377 |     0.894 |   1.044 |                   4.316 |      0.629 |
| intersection    | eb_truncated_nb     |    9377 | 79908.374 |   1.162 |                   4.378 |      0.625 |
| intersection    | poisson_mean_only   |    9377 |   nan     |   1.044 |                   8.872 |      0.385 |
| intersection    | eb_calibrated_alpha |    9377 |     1.250 |   1.044 |                   4.306 |      0.628 |
| freeway_segment | raw_count           |    9395 |   nan     |   1.220 |                   5.759 |      0.719 |
| freeway_segment | eb_ordinary_nb      |    9395 |     1.444 |   1.220 |                   5.705 |      0.711 |
| freeway_segment | eb_truncated_nb     |    9395 | 67370.019 |   1.270 |                   5.753 |      0.711 |
| freeway_segment | poisson_mean_only   |    9395 |   nan     |   1.220 |                  20.246 |      0.179 |
| freeway_segment | eb_calibrated_alpha |    9395 |     2.227 |   1.220 |                   5.690 |      0.711 |
| street_segment  | raw_count           |   20795 |   nan     |   0.747 |                   2.973 |      0.483 |
| street_segment  | eb_ordinary_nb      |   20795 |     0.863 |   0.747 |                   3.200 |      0.446 |
| street_segment  | eb_truncated_nb     |   20795 | 69974.506 |   0.922 |                   2.936 |      0.446 |
| street_segment  | poisson_mean_only   |   20795 |   nan     |   0.747 |                   6.859 |      0.117 |
| street_segment  | eb_calibrated_alpha |   20795 |  1000.000 |   0.747 |                   2.973 |      0.446 |

Total deviance (lower is better): raw_count 199,748, eb_ordinary_nb 199,104, eb_truncated_nb 195,821, poisson_mean_only 559,246, eb_calibrated_alpha 191,077

## Expected crashes by site type (used in Phase 5)

| site_type       |   sites |   mean_observed |   mean_mu |   alpha_ml |   alpha_used |
|:----------------|--------:|----------------:|----------:|-----------:|-------------:|
| freeway_segment |   14469 |          11.847 |    11.850 |      1.777 |        2.227 |
| interchange     |    6269 |          43.271 |    42.907 |      1.091 |        0.261 |
| intersection    |   14524 |           6.385 |     6.209 |      1.096 |        1.250 |
| street_segment  |   39345 |           3.153 |     3.153 |      1.005 |     1000.000 |

alpha_ml: maximum likelihood (fitted without zero-crash sites, so biased). alpha_used: calibrated on the split check.

## 3. Share of major crashes: binomial vs beta-binomial

| site_type       |   sites |   observed_major_share |   predicted_major_share |   m_prior_strength |   ll_binomial |   ll_betabinomial |   lr_statistic |   p_value |   source2_coef |
|:----------------|--------:|-----------------------:|------------------------:|-------------------:|--------------:|------------------:|---------------:|----------:|---------------:|
| interchange     |    6269 |                  0.393 |                   0.393 |              4.807 |   -150776.034 |       -129897.018 |      41758.030 |     0.000 |          2.522 |
| intersection    |   14524 |                  0.194 |                   0.194 |              1.321 |    -37260.800 |        -22252.111 |      30017.378 |     0.000 |          1.432 |
| freeway_segment |   14469 |                  0.391 |                   0.391 |              3.125 |    -90289.760 |        -75529.884 |      29519.751 |     0.000 |          1.955 |
| street_segment  |   39345 |                  0.205 |                   0.205 |              0.638 |    -60509.038 |        -34835.367 |      51347.342 |     0.000 |          0.588 |

m_prior_strength: the Beta prior is worth m crashes in Phase 5, p_post = (m * p_prior + k_major) / (m + k_total).