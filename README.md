# Amazon India — Revenue Leakage & Profitability Command Center

An end-to-end business analytics project that investigates potential revenue leakage, inventory efficiency, marketplace pricing differences and operational risk in Amazon India sales data using **Python, SQL, Machine Learning and Streamlit**.

## Project Overview

Revenue leakage can arise from cancellations, returns, delivery exceptions, inventory inefficiencies and pricing differences.

This project builds an analytics command center to help identify potential leakage patterns, understand operational performance and support data-driven business decisions.

### Objectives

- Audit and clean raw sales data.
- Design a structured analytical database.
- Identify potential revenue leakage and its contributing outcomes.
- Analyse product, geography and inventory performance.
- Compare marketplace pricing.
- Develop a predictive risk model.
- Forecast short-term delivered-unit trends.
- Test selected business hypotheses statistically.
- Present insights through an interactive Streamlit dashboard.

## Technology Stack

| Area | Tools |
|---|---|
| Programming | Python |
| Data analysis | Pandas, NumPy |
| Database | SQLite |
| Query language | SQL |
| Visualisation | Plotly |
| Dashboard | Streamlit |
| Machine Learning | Scikit-learn |
| Forecasting | Statsmodels |
| Statistical testing | SciPy |
| Data formats | CSV, Parquet |

## Project Structure

```text
amazon-india-revenue-leakage/
│
├── app/
│   └── streamlit_app.py
│
├── data/
│   ├── raw/
│   └── processed/
│
├── docs/
│   ├── executive_summary.pdf
│   ├── project_presentation.pptx
│   ├── cleaning_decisions.md
│   ├── inventory_analysis_methodology.md
│   └── pricing_analysis_methodology.md
│
├── reports/
│   ├── forecast_metrics.csv
│   ├── forecast_14_days.csv
│   ├── hypothesis_test_results.csv
│   └── hypothesis_testing_report.md
│
├── sql/
│   └── queries.sql
│
├── src/
│   ├── forecast.py
│   └── run_hypothesis_tests.py
│
├── requirements.txt
└── README.md
```

*The structure above highlights key project files; additional supporting files may also be present.*

## Key Findings

### 1. Data Cleaning

- 128,975 original records.
- 6 exact duplicate records removed.
- 128,969 records retained after cleaning.
- Data quality checks and cleaning decisions documented.

### 2. Potential Revenue Leakage

<escape>₹</escape>51.17 lakh in estimated potential leakage exposure across 7,746 flagged order lines.

The analysis identifies:
- Cancelled orders with positive recorded quantity.
- Returns and rejections.
- Delivery exceptions.

**Important:** This is a potential exposure measure based on recorded order amounts and outcome classifications. It does not establish confirmed cash loss, refund amounts or unrecovered revenue.

### 3. Inventory Analysis

- 9,165 SKUs analysed.
- 242,037 recorded stock units.
- 4,616 dead-stock candidates identified using positive stock and zero recorded delivered units.
- ABC classification based on delivered revenue.
- Historical stock-cover estimates calculated.

### 4. Marketplace Pricing Analysis

- 1,330 SKU-size combinations examined.
- 1,293 SKUs had at least two valid marketplace prices.
- 80 SKUs showed a price spread above 10%.
- Maximum observed price spread: approximately 47.20%.

The marketplace comparison is a separate reference analysis and is not a direct reconciliation against individual Amazon order lines.

### 5. Predictive Risk Analysis

A Logistic Regression model was developed to estimate order-line risk.

| Metric | Result |
|---|---:|
| ROC-AUC | 0.9100 |
| Precision | 98.79% |
| Recall | 79.41% |
| Accuracy | 94.08% |

The model identifies patterns associated with historical leakage classifications. Its predictions should be treated as risk indicators, not proof of future financial loss.

### 6. Demand Forecasting

Two forecasting approaches were compared:

- 7-day recursive moving average.
- Additive Holt-Winters with weekly seasonality.

The moving-average model achieved the lower validation MAPE for all three analysed categories:

| Category | Moving Average MAPE |
|---|---:|
| Set | 12.27% |
| Kurta | 10.36% |
| Western Dress | 52.51% |

Western Dress forecasts have substantially higher validation error and should be interpreted with caution.

### 7. Statistical Hypothesis Testing

Three business hypotheses were tested using appropriate statistical methods, with Holm correction for multiple comparisons.

The analysis found statistically significant associations for:
- Fulfilment type and leakage classification.
- B2B status and leakage classification.
- Sales channel and leakage classification.

These findings indicate associations, not causal relationships. The non-Amazon sales-channel group was small, so that comparison is exploratory.

## Interactive Dashboard

The Streamlit dashboard contains six analytical sections:

1. **Overview** — Business performance and key indicators.
2. **Leakage Explorer** — Leakage patterns and outcome analysis.
3. **Geography** — Geographic performance analysis.
4. **Product & Inventory** — Product performance, ABC analysis and stock insights.
5. **Pricing Parity** — Marketplace pricing comparisons.
6. **Risk Predictor** — Predictive risk analysis and model insights.

## Installation and Execution

### Prerequisites

- Python 3.10 or later.
- pip.
- Git.

### 1. Clone the repository

```bash
git clone https://github.com/moubani-dev/amazon-india-revenue-leakage.git
cd amazon-india-revenue-leakage
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on macOS or Linux:

```bash
source .venv/bin/activate
```

On Windows:

```bash
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the dashboard

```bash
streamlit run app/streamlit_app.py
```

Open the local URL displayed in your terminal.

**Data note:** The dashboard and analytical scripts depend on the project's processed data and database files. Ensure the required data files are available in their expected locations before running the application. Raw datasets may not be included in every repository distribution.

## Important Limitations

- The analysis is based on historical datasets, not live Amazon operational data.
- Potential leakage exposure is not equivalent to confirmed financial loss.
- Marketplace price comparisons are not direct order-level margin calculations.
- Inventory stock-cover estimates use historical delivered demand, not live demand forecasts.
- Predictive model performance reflects the evaluated historical holdout dataset and may change on new data.
- Statistical significance does not establish causation.
- Forecast accuracy varies considerably by product category.

## Business Recommendations

1. Investigate cancelled orders with positive recorded quantities.
2. Review return and rejection patterns across fulfilment types.
3. Prioritise inventory reviews for products with low historical demand.
4. Investigate SKUs with unusually high marketplace price differences.
5. Use predictive risk scores to prioritise operational reviews.
6. Monitor forecasting error before using predictions for inventory decisions.

## Project Deliverables

- Interactive Streamlit analytics dashboard.
- Data cleaning and quality audit.
- SQLite analytical database and SQL queries.
- Inventory and pricing analysis.
- Predictive risk model.
- Short-term forecasting analysis.
- Statistical hypothesis testing.
- Executive summary PDF.
- Project presentation.

## Author

**Moubani Das**

GitHub: [@moubani-dev](https://github.com/moubani-dev)

Repository: [Amazon India — Revenue Leakage & Profitability Command Center](https://github.com/moubani-dev/amazon-india-revenue-leakage)

---

*This project was developed as an end-to-end business analytics case study, combining data engineering, descriptive analytics, predictive modelling and business intelligence.*