# Hypothesis Testing — Revenue Leakage

## Objective
Test whether leakage incidence is associated with fulfilment method, B2B status, and sales channel.

## Hypotheses
For each comparison:
- H0: Leakage incidence is independent of the grouping variable.
- H1: Leakage incidence is associated with the grouping variable.

## Results

              comparison       method   group_1  group_1_leakage_rate_pct    group_2  group_2_leakage_rate_pct  statistic  degrees_of_freedom      p_value  effect_size_cramers_v  odds_ratio_group1_vs_group2  minimum_expected_count  holm_adjusted_p_value  significant_after_holm_005
   Fulfilment vs leakage   Chi-square    Amazon                  6.278152   Merchant                  5.384831  38.454607                 1.0 5.604214e-10               0.017268                          NaN             2359.013732           1.681264e-09                        True
   B2B status vs leakage   Chi-square         0                  6.018049          1                  4.247991   4.492870                 1.0 3.403648e-02               0.005902                          NaN               52.313083           3.403648e-02                        True
Sales channel vs leakage Fisher exact Amazon.in                  6.011099 Non-Amazon                  0.806452        NaN                 NaN 7.274987e-03                    NaN                     0.127121                     NaN           1.454997e-02                        True

## Interpretation
- **Fulfilment vs leakage**: Statistically significant after Holm correction. Observed leakage rates were 6.278% for Amazon and 5.385% for Merchant.
- **B2B status vs leakage**: Statistically significant after Holm correction. Observed leakage rates were 6.018% for 0 and 4.248% for 1.
- **Sales channel vs leakage**: Statistically significant after Holm correction. Observed leakage rates were 6.011% for Amazon.in and 0.806% for Non-Amazon.

## Methodology and limitations
- Chi-square tests were used for fulfilment and B2B comparisons.
- Fisher's exact test was used for the highly imbalanced sales-channel table.
- Holm-Bonferroni correction controls the family-wise error rate across the three comparisons.
- Statistical significance indicates association, not causation.
- The analysis uses order-line records. Multiple lines may belong to the same order, so the independence assumption may be imperfect.
- The Non-Amazon channel has very few records; its result is exploratory.
- Leakage is a project-defined flag and potential exposure proxy, not independently verified financial loss.
- Order outcome was excluded because it directly contributes to the leakage definition.

Significance threshold: 0.05.