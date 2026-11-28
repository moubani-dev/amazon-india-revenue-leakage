import sqlite3
from pathlib import Path

import pandas as pd
from scipy.stats import chi2_contingency, fisher_exact

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data/processed/amazon_revenue.db"
REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)

with sqlite3.connect(DB) as conn:
    df = pd.read_sql_query(
        """
        SELECT fulfilment, sales_channel, is_b2b, is_leakage
        FROM fact_order_lines
        """,
        conn,
    )

results = []

def add_result(name, table, method):
    if method == "Chi-square":
        statistic, p_value, dof, expected = chi2_contingency(table)
        effect = (statistic / table.to_numpy().sum()) ** 0.5
        expected_min = expected.min()
        odds_ratio = None
    else:
        odds_ratio, p_value = fisher_exact(table.to_numpy())
        statistic = None
        dof = None
        effect = None
        expected_min = None

    rates = table[1] / table.sum(axis=1) * 100

    results.append({
        "comparison": name,
        "method": method,
        "group_1": str(table.index[0]),
        "group_1_leakage_rate_pct": rates.iloc[0],
        "group_2": str(table.index[1]),
        "group_2_leakage_rate_pct": rates.iloc[1],
        "statistic": statistic,
        "degrees_of_freedom": dof,
        "p_value": p_value,
        "effect_size_cramers_v": effect,
        "odds_ratio_group1_vs_group2": odds_ratio,
        "minimum_expected_count": expected_min,
    })

add_result(
    "Fulfilment vs leakage",
    pd.crosstab(df.fulfilment, df.is_leakage),
    "Chi-square",
)

add_result(
    "B2B status vs leakage",
    pd.crosstab(df.is_b2b, df.is_leakage),
    "Chi-square",
)

add_result(
    "Sales channel vs leakage",
    pd.crosstab(df.sales_channel, df.is_leakage),
    "Fisher exact",
)

# Holm-Bonferroni correction for the three comparisons
ordered = sorted(range(len(results)), key=lambda i: results[i]["p_value"])
adjusted = [0.0] * len(results)
running_max = 0.0
m = len(results)

for rank, index in enumerate(ordered):
    candidate = (m - rank) * results[index]["p_value"]
    running_max = max(running_max, candidate)
    adjusted[index] = min(running_max, 1.0)

for i, result in enumerate(results):
    result["holm_adjusted_p_value"] = adjusted[i]
    result["significant_after_holm_005"] = adjusted[i] < 0.05

output = pd.DataFrame(results)
output.to_csv(REPORTS / "hypothesis_test_results.csv", index=False)

lines = [
    "# Hypothesis Testing — Revenue Leakage",
    "",
    "## Objective",
    "Test whether leakage incidence is associated with fulfilment method, "
    "B2B status, and sales channel.",
    "",
    "## Hypotheses",
    "For each comparison:",
    "- H0: Leakage incidence is independent of the grouping variable.",
    "- H1: Leakage incidence is associated with the grouping variable.",
    "",
    "## Results",
    "",
    output.to_string(index=False),
    "",
    "## Interpretation",
]

for r in results:
    conclusion = (
        "Statistically significant after Holm correction."
        if r["significant_after_holm_005"]
        else "Not statistically significant after Holm correction."
    )
    lines.append(
        f"- **{r['comparison']}**: {conclusion} "
        f"Observed leakage rates were "
        f"{r['group_1_leakage_rate_pct']:.3f}% for "
        f"{r['group_1']} and "
        f"{r['group_2_leakage_rate_pct']:.3f}% for "
        f"{r['group_2']}."
    )

lines += [
    "",
    "## Methodology and limitations",
    "- Chi-square tests were used for fulfilment and B2B comparisons.",
    "- Fisher's exact test was used for the highly imbalanced sales-channel table.",
    "- Holm-Bonferroni correction controls the family-wise error rate "
    "across the three comparisons.",
    "- Statistical significance indicates association, not causation.",
    "- The analysis uses order-line records. Multiple lines may belong to "
    "the same order, so the independence assumption may be imperfect.",
    "- The Non-Amazon channel has very few records; its result is exploratory.",
    "- Leakage is a project-defined flag and potential exposure proxy, "
    "not independently verified financial loss.",
    "- Order outcome was excluded because it directly contributes to "
    "the leakage definition.",
    "",
    "Significance threshold: 0.05.",
]

(REPORTS / "hypothesis_testing_report.md").write_text(
    "\n".join(lines), encoding="utf-8"
)

print(output.to_string(index=False))
print("\nSaved:")
print("reports/hypothesis_test_results.csv")
print("reports/hypothesis_testing_report.md")
