# Numeric parity with R corrplot 0.95

Each row runs the same call in both languages and compares the returned `corrPos` table: variable names in plot order, cell coordinates, correlation values, and p-values where present.

| example           |   cells_R |   cells_Python | names     | coords    |   max_abs_diff | verdict   |
|:------------------|----------:|---------------:|:----------|:----------|---------------:|:----------|
| 01_circle         |       121 |            121 | identical | identical |    7.77156e-16 | MATCH     |
| 02_square         |       121 |            121 | identical | identical |    7.77156e-16 | MATCH     |
| 03_ellipse        |       121 |            121 | identical | identical |    7.77156e-16 | MATCH     |
| 04_number         |       121 |            121 | identical | identical |    7.77156e-16 | MATCH     |
| 05_shade          |       121 |            121 | identical | identical |    7.77156e-16 | MATCH     |
| 06_color          |       121 |            121 | identical | identical |    7.77156e-16 | MATCH     |
| 07_pie            |       121 |            121 | identical | identical |    7.77156e-16 | MATCH     |
| 08_upper_td       |        66 |             66 | identical | identical |    7.77156e-16 | MATCH     |
| 09_lower          |        66 |             66 | identical | identical |    7.77156e-16 | MATCH     |
| 10_hclust_rect    |       121 |            121 | identical | identical |    7.77156e-16 | MATCH     |
| 11_aoe            |       121 |            121 | identical | identical |    7.77156e-16 | MATCH     |
| 12_fpc            |       121 |            121 | identical | identical |    7.77156e-16 | MATCH     |
| 13_coef           |       121 |            121 | identical | identical |    7.77156e-16 | MATCH     |
| 14_insig_blank    |       121 |            121 | identical | identical |    7.77156e-16 | MATCH     |
| 15_insig_pch      |       121 |            121 | identical | identical |    7.77156e-16 | MATCH     |
| 16_label_sig      |       121 |            121 | identical | identical |    7.77156e-16 | MATCH     |
| 17_mixed          |       121 |            121 | identical | identical |    7.77156e-16 | MATCH     |
| 18_ci_rect        |       121 |            121 | identical | identical |    7.77156e-16 | MATCH     |
| 19_general_matrix |        36 |             36 | identical | identical |    4.996e-16   | MATCH     |
| 20_na_label       |       117 |            117 | identical | identical |    7.77156e-16 | MATCH     |
| 21_srt_percent    |       121 |            121 | identical | identical |    7.77156e-16 | MATCH     |
| 22_legend_bottom  |        55 |             55 | identical | identical |    7.77156e-16 | MATCH     |
| 23_col2_palette   |       121 |            121 | identical | identical |    7.77156e-16 | MATCH     |
| 24_corrrect       |       121 |            121 | identical | identical |    7.77156e-16 | MATCH     |
