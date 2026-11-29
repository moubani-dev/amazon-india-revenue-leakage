# Amazon India — Revenue Leakage & Profitability Command Center

**An end-to-end business analytics and intelligence solution for identifying potential revenue leakage, evaluating inventory efficiency, analysing marketplace pricing, and assessing operational risk.**

<p align="center">
  <a href="https://amazon-india-revenue-leakage-f5mvn6famvzk3eiw8tgurz.streamlit.app/">
    <img src="https://img.shields.io/badge/Explore-Live%20Dashboard-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Live Dashboard"/>
  </a>
  <a href="https://github.com/moubani-dev/amazon-india-revenue-leakage">
    <img src="https://img.shields.io/badge/GitHub-Repository-181717?style=for-the-badge&logo=github" alt="GitHub Repository"/>
  </a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/SQL-SQLite-003B57?logo=sqlite&logoColor=white" />
  <img src="https://img.shields.io/badge/Machine%20Learning-Scikit--learn-F7931E?logo=scikitlearn&logoColor=white" />
  <img src="https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B?logo=streamlit&logoColor=white" />
  <img src="https://img.shields.io/badge/Visualization-Plotly-3F4F75?logo=plotly&logoColor=white" />
</p>

---

## 1. Project Overview

Revenue leakage is a critical business challenge that can emerge from order cancellations, returns, delivery exceptions, inefficient inventory allocation, and marketplace pricing inconsistencies.

The **Amazon India Revenue Leakage & Profitability Command Center** is an end-to-end analytics project designed to investigate these operational and commercial patterns using historical sales data.

The solution combines data engineering, SQL analytics, statistical analysis, machine learning, forecasting, and interactive business intelligence into a unified analytical workflow.

The objective is to transform raw transactional data into actionable insights that can support operational reviews, inventory decisions, pricing investigations, and risk prioritisation.

### Business Objectives

- Perform data cleaning, validation, and quality auditing.
- Design a structured analytical database using SQLite.
- Identify and quantify potential revenue leakage exposure.
- Analyse sales, product, and geographic performance.
- Evaluate inventory efficiency and identify dead-stock candidates.
- Investigate marketplace pricing differences.
- Develop a machine learning model for historical order-risk classification.
- Forecast short-term delivered-unit trends.
- Validate selected business hypotheses using statistical tests.
- Communicate findings through an interactive Streamlit dashboard.

## 2. Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| Data Manipulation | Pandas, NumPy |
| Database | SQLite |
| Query Language | SQL |
| Data Visualisation | Plotly |
| Dashboard Development | Streamlit |
| Machine Learning | Scikit-learn |
| Time-Series Forecasting | Statsmodels |
| Statistical Analysis | SciPy |
| Data Storage | CSV, Parquet |
| Version Control | Git, GitHub |

## 3. Project Architecture

The project follows a structured analytical workflow:

```text
                RAW SALES DATA
                      |
                      v
             DATA QUALITY AUDIT
                      |
                      v
                DATA CLEANING
                      |
                      v
             PROCESSED DATASETS
                      |
                      v
              SQLITE DATABASE
                      |
          +-----------+-----------+
          |           |           |
          v           v           v
       SQL          Python      Statistical
     Analytics     Analytics     Testing
          |           |           |
          +-----------+-----------+
                      |
                      v
             ADVANCED ANALYTICS
                      |
          +-----------+-----------+
          |           |           |
          v           v           v
       Machine    Forecasting   Inventory &
       Learning                 Pricing Analysis
          |           |           |
          +-----------+-----------+
                      |
                      v
              STREAMLIT DASHBOARD
                      |
                      v
              BUSINESS INSIGHTS
```

## 4. Repository Structure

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

*The structure highlights the primary project components. Additional supporting files and model artifacts may also be present.*

## 5. Key Analytical Findings

### 5.1 Data Cleaning & Quality Assessment

The initial dataset contained 128,975 records.

| Data Quality Metric | Result |
|---|---:|
| Original Records | 128,975 |
| Exact Duplicates Removed | 6 |
| Final Records | 128,969 |

Data validation and cleaning decisions were documented to improve consistency and analytical reliability.

### 5.2 Potential Revenue Leakage Analysis

<details>
<summary><strong>Key result: ₹51.17 lakh in estimated potential leakage exposure</strong></summary>

The analysis identified **7,746 flagged order lines**, representing approximately ₹51.17 lakh in potential exposure based on recorded order amounts and outcome classifications.

The analysis covered:

- Cancelled orders with positive recorded quantities.
- Returns and rejections.
- Delivery exceptions.

The objective was to identify transactions requiring further operational investigation and quantify their associated recorded value.

**Financial interpretation:** This figure represents potential leakage exposure, not confirmed financial loss. The dataset does not independently establish payment settlement, refund amounts, or unrecovered revenue.

</details>

### 5.3 Inventory Efficiency Analysis

| Inventory Metric | Result |
|---|---:|
| SKUs Analysed | 9,165 |
| Recorded Stock Units | 242,037 |
| Dead-Stock Candidates | 4,616 |

The inventory analysis includes:

- Revenue-based ABC classification.
- Historical stock-cover estimation.
- Identification of products with positive stock and zero recorded delivered units.
- Product-level inventory performance assessment.

Dead-stock candidates are indicators for further investigation, not confirmed obsolete inventory.

### 5.4 Marketplace Pricing Analysis

| Pricing Metric | Result |
|---|---:|
| SKU-Size Combinations Examined | 1,330 |
| SKUs with at Least Two Valid Prices | 1,293 |
| SKUs with Price Spread Above 10% | 80 |
| Maximum Observed Price Spread | 47.20% |

The pricing analysis examines marketplace price differences across available reference data.

It helps identify products with significant observed price variation and potential pricing inconsistencies.

**Scope limitation:** Marketplace reference prices are analysed separately and are not directly reconciled against individual Amazon order lines. The analysis should not be interpreted as verified order-level margin or current marketplace pricing.

### 5.5 Predictive Risk Analysis

A Logistic Regression classification pipeline was developed using Scikit-learn to evaluate historical order-line risk.

**Model evaluation results:**

| Evaluation Metric | Result |
|---|---:|
| ROC-AUC | **0.9100** |
| Precision | **98.79%** |
| Recall | **79.41%** |
| Accuracy | **94.08%** |

The model evaluates patterns associated with historical leakage classifications and helps prioritise potentially high-risk records for operational review.

Its outputs are risk indicators based on historical data, not proof of future financial loss or causal relationships.

### 5.6 Short-Term Forecasting

Two forecasting approaches were evaluated:

1. Seven-day recursive moving average.
2. Additive Holt-Winters model with weekly seasonality.

The models were compared using a chronological validation period.

| Product Category | Moving Average MAPE |
|---|---:|
| Set | 12.27% |
| Kurta | 10.36% |
| Western Dress | 52.51% |

The moving-average approach achieved the lower validation MAPE across all three analysed categories.

The results indicate stronger short-term forecasting performance for Set and Kurta, while Western Dress has substantially higher prediction error and requires cautious interpretation.

### 5.7 Statistical Hypothesis Testing

Three business hypotheses were evaluated using appropriate statistical tests, followed by Holm correction for multiple comparisons.

| Business Dimension | Statistical Method | Result |
|---|---|---|
| Fulfilment Type | Chi-square test | Significant association |
| B2B Status | Chi-square test | Significant association |
| Sales Channel | Fisher's exact test | Significant association |

The analysis identified statistically significant associations between the selected business dimensions and historical leakage classification.

**Interpretation:** Statistical significance does not establish causation. The non-Amazon sales-channel group was small, making that comparison exploratory. Potential dependence between order lines is also a limitation.

## 6. Interactive Business Intelligence Dashboard

The project includes a six-section Streamlit dashboard that brings the analytical outputs together in a single interface.

<p align="center">
  <a href="https://amazon-india-revenue-leakage-f5mvn6famvzk3eiw8tgurz.streamlit.app/">
    <img src="https://img.shields.io/badge/OPEN%20INTERACTIVE%20DASHBOARD-Launch%20Streamlit%20App-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Launch Streamlit Dashboard"/>
  </a>
</p>

| Dashboard Section | Analytical Focus |
|---|---|
| **Overview** | Business performance, key metrics, and high-level indicators |
| **Leakage Explorer** | Potential leakage exposure and order-outcome analysis |
| **Geography** | Geographic sales and performance patterns |
| **Product & Inventory** | Product performance, ABC classification, and stock insights |
| **Pricing Parity** | Marketplace pricing comparisons and price spreads |
| **Risk Predictor** | Historical risk classification and model evaluation |

The dashboard is designed to make complex analytical findings accessible through interactive visualisations and business-focused insights.

## 7. Installation & Execution

### Prerequisites

- Python 3.10 or later.
- pip package manager.
- Git.

### Step 1 — Clone the Repository

```bash
git clone https://github.com/moubani-dev/amazon-india-revenue-leakage.git

cd amazon-india-revenue-leakage
```

### Step 2 — Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the environment:

**macOS / Linux**

```bash
source .venv/bin/activate
```

**Windows**

```bash
.venv\Scripts\activate
```

### Step 3 — Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4 — Launch the Dashboard

```bash
streamlit run app/streamlit_app.py
```

Open the local URL displayed in your terminal to access the dashboard.

**Data availability:** The application and analytical scripts require the relevant processed datasets, database tables, and model artifacts at their expected paths. Raw datasets and certain supporting artifacts may not be included in every repository distribution. Ensure the required files are available before running the application locally.

## 8. Business Recommendations

Based on the analytical findings, the following actions are recommended for further investigation:

1. **Review cancellation exposure:** Investigate cancelled orders with positive recorded quantities to validate transaction outcomes.
2. **Monitor fulfilment performance:** Examine leakage classification patterns across fulfilment types and prioritise operational reviews.
3. **Improve inventory allocation:** Investigate products with low historical demand and positive recorded stock.
4. **Review pricing inconsistencies:** Prioritise SKUs with unusually high marketplace price spreads.
5. **Introduce risk-based prioritisation:** Use model-generated risk scores to help focus operational investigation.
6. **Monitor forecast reliability:** Evaluate forecasting errors by product category before using estimates in inventory planning.

These recommendations are intended to support investigation and decision-making rather than replace financial reconciliation or operational verification.

## 9. Project Deliverables

| Deliverable | Description |
|---|---|
| Interactive Dashboard | Six-section Streamlit analytics application |
| Data Quality Audit | Data validation and cleaning documentation |
| Analytical Database | SQLite database and structured SQL queries |
| Leakage Analysis | Potential exposure and outcome-level investigation |
| Inventory Analysis | ABC classification and historical stock-cover assessment |
| Pricing Analysis | Marketplace price-spread comparison |
| Predictive Analytics | Logistic Regression risk classification model |
| Forecasting | Short-term delivered-unit forecasts and validation metrics |
| Statistical Analysis | Hypothesis tests and multiple-testing correction |
| Executive Summary | PDF report |
| Project Presentation | PowerPoint presentation |

## 10. Analytical Limitations & Assumptions

To ensure responsible interpretation of the findings, the following limitations should be considered:

- The analysis uses historical datasets and does not represent live Amazon operational data.
- Potential leakage exposure is not equivalent to confirmed financial loss.
- Payment settlement, refund amounts, and unrecovered revenue cannot be independently verified from the available data.
- Marketplace price comparisons are not direct order-level margin calculations.
- Inventory stock-cover estimates are based on historical delivered demand rather than live demand forecasts.
- Predictive model performance reflects the evaluated historical holdout dataset and may differ on new data.
- Statistical associations do not establish causal relationships.
- The non-Amazon sales-channel sample is small and should be interpreted cautiously.
- Forecast performance varies significantly across product categories.

## 11. Author & Project Information

**Moubani Das**

Aspiring Data Analyst | Electronics & Telecommunication Engineering Student

- GitHub: [@moubani-dev](https://github.com/moubani-dev)
- Project Repository: [Amazon India — Revenue Leakage & Profitability Command Center](https://github.com/moubani-dev/amazon-india-revenue-leakage)
- Live Application: [Explore the Streamlit Dashboard](https://amazon-india-revenue-leakage-f5mvn6famvzk3eiw8tgurz.streamlit.app/)

---

<p align="center">
  <strong>Turning Transactional Data into Business Intelligence.</strong>
  <br/>
  <sub>An end-to-end business analytics case study combining data engineering, SQL, statistical analysis, predictive modelling, forecasting, and interactive business intelligence.</sub>
</p>
