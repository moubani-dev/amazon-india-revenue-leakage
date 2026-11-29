
from pathlib import Path
import sqlite3

import joblib
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from sklearn.metrics import (
    roc_auc_score,
    precision_score,
    recall_score,
    accuracy_score,
    confusion_matrix
)

# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "processed"
DB_PATH = DATA_DIR / "amazon_revenue.db"
ORDERS_PATH = DATA_DIR / "orders_clean.parquet"
INVENTORY_PATH = DATA_DIR / "inventory_clean.parquet"
MODEL_PATH = ROOT / "models" / "risk_model.joblib"


st.set_page_config(
    page_title="Amazon India | Revenue Command Center",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.write("DEBUG ROOT:", str(ROOT))
st.write("DEBUG MODEL PATH:", str(MODEL_PATH))
st.write("DEBUG MODEL EXISTS:", MODEL_PATH.exists())
st.write("DEBUG MODELS DIR:", list((ROOT / "models").glob("*")) if (ROOT / "models").exists() else "Directory missing")

st.markdown("""
<style>
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }

    div[data-testid="stMetric"] {
        background-color: #262730;
        border: 1px solid #41444c;
        padding: 18px;
        border-radius: 12px;
    }

    div[data-testid="stMetricLabel"] p {
        color: #c9cbd1 !important;
    }

    div[data-testid="stMetricValue"] {
        color: #ffffff !important;
    }

    h1, h2, h3 {
        color: #f5f5f5;
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------
# DATA LOADING
# ---------------------------------------------------------

@st.cache_data
def load_orders():
    df = pd.read_parquet(ORDERS_PATH)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    df["qty"] = pd.to_numeric(df["qty"], errors="coerce")
    df["leaked_value"] = pd.to_numeric(
        df["leaked_value"], errors="coerce"
    ).fillna(0)

    df["b2b"] = (
        df["b2b"].astype("string").str.lower()
        .map({"true": True, "false": False, "1": True, "0": False})
        .fillna(False).astype(bool)
    )

    df["has_promo"] = (
        df["has_promo"].astype("string").str.lower()
        .map({"true": True, "false": False, "1": True, "0": False})
        .fillna(False).astype(bool)
    )

    return df


@st.cache_data
def load_inventory():
    return pd.read_parquet(INVENTORY_PATH)


@st.cache_data
def load_pricing():
    pricing_path = DATA_DIR / "marketplace_price_reference.csv"
    return pd.read_csv(pricing_path)


@st.cache_resource
def load_model(model_path: str, modified_time: float):
    path = Path(model_path)

    if not path.is_file():
        return None

    try:
        return joblib.load(path)
    except Exception as error:
        st.warning(
            f"Risk model could not be loaded: {error}. "
            "Other dashboard pages remain available."
        )
        return None


df = load_orders()
inventory = load_inventory()
pricing = load_pricing()
risk_model = load_model(
    str(MODEL_PATH),
    MODEL_PATH.stat().st_mtime if MODEL_PATH.exists() else 0.0
)


# ---------------------------------------------------------
# SIDEBAR AND FILTERS
# ---------------------------------------------------------

st.sidebar.title("📊 Revenue Command Center")
st.sidebar.caption("Amazon India | Revenue Leakage & Profitability")

page = st.sidebar.radio(
    "Navigate",
    [
        "Overview",
        "Leakage Explorer",
        "Geography",
        "Product & Inventory",
        "Pricing Parity",
        "Risk Predictor"
    ]
)

st.sidebar.divider()
st.sidebar.subheader("Global Filters")

min_date = df["date"].min().date()
max_date = df["date"].max().date()

date_range = st.sidebar.date_input(
    "Order date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = min_date, max_date

categories = sorted(df["category"].dropna().unique().tolist())
states = sorted(df["ship_state"].dropna().unique().tolist())
fulfilments = sorted(df["fulfilment"].dropna().unique().tolist())

selected_categories = st.sidebar.multiselect(
    "Category", categories, default=categories
)

selected_states = st.sidebar.multiselect(
    "State", states, default=states
)

selected_fulfilments = st.sidebar.multiselect(
    "Fulfilment", fulfilments, default=fulfilments
)

b2b_filter = st.sidebar.selectbox(
    "Customer type",
    ["All", "B2B", "B2C"]
)

filtered = df[
    df["date"].dt.date.between(start_date, end_date)
    & df["category"].isin(selected_categories)
    & df["ship_state"].isin(selected_states)
    & df["fulfilment"].isin(selected_fulfilments)
].copy()

if b2b_filter == "B2B":
    filtered = filtered[filtered["b2b"]]
elif b2b_filter == "B2C":
    filtered = filtered[~filtered["b2b"]]


# ---------------------------------------------------------
# SHARED HELPERS
# ---------------------------------------------------------

def money(value):
    return f"₹{value:,.0f}"


def show_empty(message="No records available for these filters."):
    st.info(message)


def download_csv(data, filename):
    st.download_button(
        "⬇️ Download CSV",
        data=data.to_csv(index=False).encode("utf-8"),
        file_name=filename,
        mime="text/csv"
    )


def revenue_data(data):
    return data.loc[
        data["order_outcome"].eq("delivered")
        & data["amount"].notna()
    ]


# ---------------------------------------------------------
# PAGE 1 — OVERVIEW
# ---------------------------------------------------------

if page == "Overview":

    st.title("Amazon India Revenue Overview")
    st.caption("Revenue performance, sales activity and potential leakage")

    delivered = revenue_data(filtered)

    gross_revenue = delivered["amount"].sum()
    order_count = filtered["order_id"].nunique()
    aov = (
        gross_revenue / delivered["order_id"].nunique()
        if delivered["order_id"].nunique() else 0
    )
    leakage_value = filtered["leaked_value"].sum()
    leakage_rate = (
        filtered["is_leakage"].astype(bool).mean() * 100
        if len(filtered) else 0
    )
    units = filtered["qty"].sum()

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Delivered Revenue", money(gross_revenue))
    c2.metric("Total Orders", f"{order_count:,}")
    c3.metric("Potential Leakage", money(leakage_value))
    c4.metric("Leakage Rate", f"{leakage_rate:.2f}%")

    c5, c6 = st.columns(2)
    c5.metric("Average Order Value", money(aov))
    c6.metric("Recorded Units", f"{units:,.0f}")

    st.divider()

    st.subheader("Daily Delivered Revenue")

    daily = (
        delivered.groupby("date", as_index=False)["amount"]
        .sum()
        .sort_values("date")
    )

    if not daily.empty:
        daily["7_day_average"] = (
            daily["amount"].rolling(7, min_periods=1).mean()
        )

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=daily["date"],
            y=daily["amount"],
            name="Daily Revenue",
            mode="lines"
        ))
        fig.add_trace(go.Scatter(
            x=daily["date"],
            y=daily["7_day_average"],
            name="7-day Average",
            mode="lines"
        ))
        fig.update_layout(
            height=400,
            template="plotly_white",
            yaxis_title="Revenue (₹)",
            xaxis_title="Date"
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        show_empty()

    left, right = st.columns(2)

    with left:
        st.subheader("Order Outcome Distribution")
        outcome = filtered["order_outcome"].value_counts().reset_index()
        outcome.columns = ["Outcome", "Orders"]

        if not outcome.empty:
            fig = px.pie(
                outcome,
                names="Outcome",
                values="Orders",
                hole=0.45
            )
            st.plotly_chart(fig, use_container_width=True)

    with right:
        st.subheader("Revenue by Category")
        category_revenue = (
            delivered.groupby("category")["amount"]
            .sum().sort_values(ascending=False)
            .head(10).reset_index()
        )

        if not category_revenue.empty:
            fig = px.bar(
                category_revenue,
                x="category",
                y="amount",
                labels={"amount": "Revenue (₹)", "category": "Category"}
            )
            st.plotly_chart(fig, use_container_width=True)

    download_csv(filtered, "filtered_orders.csv")


# ---------------------------------------------------------
# PAGE 2 — LEAKAGE EXPLORER
# ---------------------------------------------------------

elif page == "Leakage Explorer":

    st.title("Revenue Leakage Explorer")
    st.caption("Explore potentially exposed order value and outcomes")

    leakage = filtered[filtered["is_leakage"].astype(bool)].copy()

    c1, c2, c3 = st.columns(3)
    c1.metric("Flagged Order Lines", f"{len(leakage):,}")
    c2.metric(
        "Potential Exposure",
        money(leakage["leaked_value"].sum())
    )
    c3.metric(
        "Share of Filtered Lines",
        f"{len(leakage) / len(filtered) * 100:.2f}%"
        if len(filtered) else "0%"
    )

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("Potential Exposure by Category")
        cat = (
            leakage.groupby("category")["leaked_value"]
            .sum().sort_values(ascending=False)
            .reset_index()
        )

        if not cat.empty:
            fig = px.bar(
                cat,
                x="category",
                y="leaked_value",
                labels={
                    "category": "Category",
                    "leaked_value": "Potential Exposure (₹)"
                }
            )
            st.plotly_chart(fig, use_container_width=True)

    with right:
        st.subheader("Leakage by Order Outcome")
        out = (
            leakage.groupby("order_outcome")["leaked_value"]
            .sum().reset_index()
        )

        if not out.empty:
            fig = px.bar(
                out,
                x="order_outcome",
                y="leaked_value",
                labels={
                    "order_outcome": "Outcome",
                    "leaked_value": "Potential Exposure (₹)"
                }
            )
            st.plotly_chart(fig, use_container_width=True)

    st.subheader("Leakage by Fulfilment")
    fulfil = (
        leakage.groupby("fulfilment")
        .agg(
            flagged_lines=("order_id", "size"),
            potential_exposure=("leaked_value", "sum")
        ).reset_index()
    )

    if not fulfil.empty:
        fig = px.bar(
            fulfil,
            x="fulfilment",
            y="potential_exposure",
            text="flagged_lines",
            labels={"potential_exposure": "Potential Exposure (₹)"}
        )
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Flagged Order Lines")
    display_cols = [
        "order_id", "date", "category", "sku", "ship_state",
        "fulfilment", "order_outcome", "amount", "leaked_value"
    ]
    st.dataframe(
        leakage[display_cols].sort_values(
            "leaked_value", ascending=False
        ),
        use_container_width=True,
        hide_index=True
    )

    download_csv(leakage, "leakage_details.csv")

    st.caption(
        "Potential exposure is a diagnostic estimate, not confirmed "
        "refunds, cash loss or realised savings."
    )


# ---------------------------------------------------------
# PAGE 3 — GEOGRAPHY
# ---------------------------------------------------------

elif page == "Geography":

    st.title("Geographical Performance")
    st.caption("State-level revenue, order volume and potential exposure")

    delivered = revenue_data(filtered)

    state_revenue = (
        delivered.groupby("ship_state")["amount"]
        .sum().sort_values(ascending=False).reset_index()
    )

    state_leakage = (
        filtered.groupby("ship_state")
        .agg(
            order_lines=("order_id", "size"),
            potential_exposure=("leaked_value", "sum"),
            leakage_rate=("is_leakage", "mean")
        ).reset_index()
    )

    state_leakage["leakage_rate"] *= 100

    left, right = st.columns(2)

    with left:
        st.subheader("Top 15 States by Delivered Revenue")
        if not state_revenue.empty:
            fig = px.bar(
                state_revenue.head(15),
                x="ship_state",
                y="amount",
                labels={
                    "ship_state": "State",
                    "amount": "Revenue (₹)"
                }
            )
            st.plotly_chart(fig, use_container_width=True)

    with right:
        st.subheader("Top 15 States by Potential Exposure")
        if not state_leakage.empty:
            top = state_leakage.nlargest(15, "potential_exposure")
            fig = px.bar(
                top,
                x="ship_state",
                y="potential_exposure",
                labels={
                    "ship_state": "State",
                    "potential_exposure": "Exposure (₹)"
                }
            )
            st.plotly_chart(fig, use_container_width=True)

    st.subheader("State Performance Table")
    st.dataframe(
        state_leakage.sort_values(
            "potential_exposure", ascending=False
        ),
        use_container_width=True,
        hide_index=True
    )

    download_csv(state_leakage, "state_performance.csv")


# ---------------------------------------------------------
# PAGE 4 — PRODUCT & INVENTORY
# ---------------------------------------------------------

elif page == "Product & Inventory":

    st.title("Product & Inventory Analytics")
    st.caption("Stock availability, sales demand and inventory risk")

    inv = inventory.copy()

    inv["stock_units"] = pd.to_numeric(
        inv["stock_units"], errors="coerce"
    ).fillna(0)

    inv["sku_key"] = (
        inv["sku_key"].astype("string").str.strip().str.upper()
    )

    sales = filtered.copy()
    sales["sku_key"] = (
        sales["sku"].astype("string").str.strip().str.upper()
    )

    delivered_sales = sales[
        sales["order_outcome"].eq("delivered")
    ]

    demand = (
        delivered_sales.groupby("sku_key")
        .agg(
            delivered_units=("qty", "sum"),
            delivered_lines=("order_id", "size")
        ).reset_index()
    )

    product = inv.merge(demand, on="sku_key", how="left")
    product[["delivered_units", "delivered_lines"]] = (
        product[["delivered_units", "delivered_lines"]].fillna(0)
    )

    days = max(
        (end_date - start_date).days + 1, 1
    )

    product["avg_daily_demand"] = (
        product["delivered_units"] / days
    )

    product["days_cover"] = np.where(
        product["avg_daily_demand"] > 0,
        product["stock_units"] / product["avg_daily_demand"],
        np.nan
    )

    product["stock_risk"] = np.select(
        [
            product["avg_daily_demand"].eq(0),
            product["days_cover"].lt(7),
            product["days_cover"].lt(14),
            product["days_cover"].lt(30)
        ],
        [
            "No recorded demand",
            "Critical",
            "High",
            "Medium"
        ],
        default="Low"
    )

    c1, c2, c3 = st.columns(3)
    c1.metric("Inventory SKUs", f"{len(product):,}")
    c2.metric("Recorded Stock Units", f"{product['stock_units'].sum():,.0f}")
    c3.metric(
        "Critical Stock SKUs",
        f"{(product['stock_risk'] == 'Critical').sum():,}"
    )

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("Inventory Risk Distribution")
        risk_counts = (
            product["stock_risk"].value_counts().reset_index()
        )
        risk_counts.columns = ["Risk", "SKUs"]

        fig = px.pie(
            risk_counts,
            names="Risk",
            values="SKUs",
            hole=0.4
        )
        st.plotly_chart(fig, use_container_width=True)

    with right:
        st.subheader("Stock Units by Category")
        stock_category = (
            product.groupby("category")["stock_units"]
            .sum().reset_index()
        )

        fig = px.bar(
            stock_category,
            x="category",
            y="stock_units",
            labels={"stock_units": "Stock Units"}
        )
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Inventory Risk Details")

    risk_filter = st.multiselect(
        "Filter stock risk",
        product["stock_risk"].unique().tolist(),
        default=product["stock_risk"].unique().tolist()
    )

    risk_view = product[
        product["stock_risk"].isin(risk_filter)
    ].copy()

    st.dataframe(
        risk_view.sort_values(
            "days_cover", na_position="first"
        ),
        use_container_width=True,
        hide_index=True
    )

    download_csv(risk_view, "inventory_risk.csv")

    st.caption(
        "Stock risk is estimated using the selected date range and "
        "recorded stock. No snapshot date is available; this is not "
        "a live inventory feed. No recorded demand does not prove dead stock."
    )


# ---------------------------------------------------------
# PAGE 5 — PRICING PARITY
# ---------------------------------------------------------

elif page == "Pricing Parity":

    st.title("Marketplace Pricing Parity")
    st.caption("Historical marketplace listing-price comparison")

    price = pricing.copy()
    price["listed_price"] = pd.to_numeric(
        price["listed_price"], errors="coerce"
    )

    price = price.dropna(subset=["listed_price"])

    if price.empty:
        show_empty("No valid marketplace price records were found.")
    else:
        pivot = price.pivot_table(
            index="sku",
            columns="marketplace",
            values="listed_price",
            aggfunc="first"
        )

        pivot["lowest_price"] = pivot.min(axis=1)
        pivot["highest_price"] = pivot.max(axis=1)

        pivot["price_spread_pct"] = np.where(
            pivot["lowest_price"] > 0,
            (
                (pivot["highest_price"] - pivot["lowest_price"])
                / pivot["lowest_price"]
            ) * 100,
            np.nan
        )

        comparable = pivot.dropna(
            subset=["lowest_price", "highest_price"]
        )

        high_spread = comparable[
            comparable["price_spread_pct"] > 10
        ]

        c1, c2, c3 = st.columns(3)
        c1.metric("Comparable SKUs", f"{len(comparable):,}")
        c2.metric("SKUs with >10% Spread", f"{len(high_spread):,}")
        c3.metric(
            "Average Price Spread",
            f"{comparable['price_spread_pct'].mean():.2f}%"
        )

        st.divider()

        st.subheader("Top 15 SKUs by Marketplace Price Spread")

        top_spread = comparable.nlargest(
            15, "price_spread_pct"
        ).reset_index()

        fig = px.bar(
            top_spread,
            x="sku",
            y="price_spread_pct",
            labels={
                "sku": "SKU",
                "price_spread_pct": "Price Spread (%)"
            }
        )
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Marketplace Price Comparison")

        marketplace_cols = [
            col for col in pivot.columns
            if col not in [
                "lowest_price", "highest_price", "price_spread_pct"
            ]
        ]

        marketplace_summary = (
            price.groupby("marketplace")["listed_price"]
            .agg(["count", "mean", "median"])
            .reset_index()
        )

        fig = px.bar(
            marketplace_summary,
            x="marketplace",
            y="median",
            labels={
                "marketplace": "Marketplace",
                "median": "Median Listed Price (₹)"
            }
        )
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("High Price-Spread SKUs")
        st.dataframe(
            high_spread.reset_index().sort_values(
                "price_spread_pct", ascending=False
            ),
            use_container_width=True,
            hide_index=True
        )

        download_csv(
            high_spread.reset_index(),
            "marketplace_price_spread.csv"
        )

    st.caption(
        "Reference data is from May 2022. SKU-level marketplace comparisons "
        "are historical and are not live price monitoring. Price spread "
        "does not establish actual profit or margin."
    )



# ---------------------------------------------------------
# PAGE 6 — RISK PREDICTOR
# ---------------------------------------------------------

elif page == "Risk Predictor":

    st.title("Cancellation & Return Risk Predictor")
    st.caption(
        "Historical order risk scoring using Logistic Regression"
    )

    if risk_model is None:
        st.error(
            "Risk model not found. Expected file: "
            "models/risk_model.joblib"
        )

    else:
        st.info(
            "This page evaluates historical order risk on the original "
            "chronological holdout test period. This is a retrospective "
            "analysis, not a live pre-dispatch prediction service."
        )

        # -------------------------------------------------
        # 1. RECREATE THE ORIGINAL MODEL POPULATION
        # -------------------------------------------------

        eligible_outcomes = [
            "delivered",
            "cancelled_positive_qty",
            "return_or_rejection"
        ]

        model_population = df[
            df["order_outcome"].isin(eligible_outcomes)
        ].copy()

        model_population["date"] = pd.to_datetime(
            model_population["date"],
            errors="coerce"
        )

        model_population = model_population.dropna(
            subset=["date"]
        )

        unique_dates = sorted(
            model_population["date"].unique()
        )

        if len(unique_dates) < 2:
            st.error(
                "Not enough unique dates to recreate the "
                "chronological training and test split."
            )

        else:

            # -------------------------------------------------
            # 2. RECREATE THE CHRONOLOGICAL 80/20 SPLIT
            # -------------------------------------------------

            cutoff_date = unique_dates[
                int(len(unique_dates) * 0.8)
            ]

            test_data = model_population[
                model_population["date"] >= cutoff_date
            ].copy()

            # Apply the existing dashboard filters.
            risk_data = test_data.loc[
                test_data.index.intersection(filtered.index)
            ].copy()

            # Recreate the original target definition.
            risk_data["target"] = risk_data[
                "order_outcome"
            ].isin([
                "cancelled_positive_qty",
                "return_or_rejection"
            ]).astype(int)

            # -------------------------------------------------
            # 3. FEATURE ENGINEERING
            # -------------------------------------------------

            risk_data["order_month"] = (
                risk_data["date"].dt.month
            )

            model_features = [
                "order_month",
                "fulfilment",
                "sales_channel",
                "ship_service_level",
                "category",
                "size",
                "ship_state",
                "region",
                "order_weekday",
                "has_promo",
                "b2b"
            ]

            missing_features = [
                col for col in model_features
                if col not in risk_data.columns
            ]

            if missing_features:
                st.error(
                    f"Missing model features: {missing_features}"
                )

            elif risk_data.empty:
                st.warning(
                    "No holdout test records match the current "
                    "dashboard filters. Please adjust the filters."
                )

            else:

                # -------------------------------------------------
                # 4. GENERATE RISK PREDICTIONS
                # -------------------------------------------------

                X_risk = risk_data[
                    model_features
                ].copy()

                try:

                    risk_data["risk_probability"] = (
                        risk_model.predict_proba(X_risk)[:, 1]
                    )


                    # -------------------------------------------------
                    # MODEL EVALUATION — HOLDOUT TEST SET
                    # -------------------------------------------------

                    y_true = risk_data["target"]
                    y_pred = (
                        risk_data["risk_probability"] >= 0.5
                    ).astype(int)

                    roc_auc = (
                        roc_auc_score(
                            y_true,
                            risk_data["risk_probability"]
                        )
                        if y_true.nunique() == 2
                        else np.nan
                    )

                    precision = precision_score(
                        y_true,
                        y_pred,
                        zero_division=0
                    )

                    recall = recall_score(
                        y_true,
                        y_pred,
                        zero_division=0
                    )

                    accuracy = accuracy_score(
                        y_true,
                        y_pred
                    )

                    st.divider()
                    st.subheader("Model Evaluation — Holdout Test Set")

                    m1, m2, m3, m4 = st.columns(4)

                    m1.metric(
                        "ROC-AUC",
                        f"{roc_auc:.4f}" if not np.isnan(roc_auc) else "N/A"
                    )

                    m2.metric(
                        "Precision",
                        f"{precision * 100:.2f}%"
                    )

                    m3.metric(
                        "Recall",
                        f"{recall * 100:.2f}%"
                    )

                    m4.metric(
                        "Accuracy",
                        f"{accuracy * 100:.2f}%"
                    )

                    # Confusion Matrix
                    st.subheader("Confusion Matrix")

                    cm = confusion_matrix(
                        y_true,
                        y_pred,
                        labels=[0, 1]
                    )

                    cm_data = pd.DataFrame(
                        cm,
                        index=["Actual: Delivered", "Actual: Risk Outcome"],
                        columns=["Predicted: Delivered", "Predicted: Risk Outcome"]
                    )

                    fig_cm = px.imshow(
                        cm_data,
                        text_auto=True,
                        aspect="auto",
                        color_continuous_scale="Blues",
                        labels={
                            "x": "Predicted Class",
                            "y": "Actual Class",
                            "color": "Records"
                        },
                        title="Holdout Test Confusion Matrix"
                    )

                    st.plotly_chart(
                        fig_cm,
                        use_container_width=True
                    )


                    # -------------------------------------------------
                    # FEATURE IMPORTANCE — LOGISTIC REGRESSION
                    # -------------------------------------------------

                    st.divider()
                    st.subheader("Feature Importance")
                    st.caption(
                        "Logistic Regression coefficients show how "
                        "each encoded feature influences predicted "
                        "cancellation and return risk."
                    )

                    # Extract feature names from the fitted preprocessor.
                    preprocessor = risk_model.named_steps["preprocessor"]
                    logistic_model = risk_model.named_steps["model"]

                    feature_names = (
                        preprocessor.get_feature_names_out()
                    )

                    coefficients = logistic_model.coef_[0]

                    # Build feature-importance dataframe.
                    feature_importance = pd.DataFrame({
                        "feature": feature_names,
                        "coefficient": coefficients
                    })

                    feature_importance["importance"] = (
                        feature_importance["coefficient"].abs()
                    )

                    feature_importance["effect"] = np.where(
                        feature_importance["coefficient"] > 0,
                        "Increases Risk",
                        "Decreases Risk"
                    )

                    # Clean preprocessing prefixes for display.
                    feature_importance["feature"] = (
                        feature_importance["feature"]
                        .str.replace(
                            r"^[^_]+__",
                            "",
                            regex=True
                        )
                        .str.replace("_", " ", regex=False)
                    )

                    # Display the 15 most influential features.
                    top_features = (
                        feature_importance
                        .nlargest(15, "importance")
                        .sort_values("coefficient")
                    )

                    fig_importance = px.bar(
                        top_features,
                        x="coefficient",
                        y="feature",
                        orientation="h",
                        color="effect",
                        color_discrete_map={
                            "Increases Risk": "#E76F51",
                            "Decreases Risk": "#2A9D8F"
                        },
                        title="Top 15 Features Influencing Risk"
                    )

                    fig_importance.update_layout(
                        template="plotly_white",
                        xaxis_title="Logistic Regression Coefficient",
                        yaxis_title="Feature",
                        legend_title="Effect on Predicted Risk"
                    )

                    st.plotly_chart(
                        fig_importance,
                        use_container_width=True
                    )

                    st.caption(
                        "Positive coefficients increase the predicted "
                        "odds of a cancellation or return outcome; "
                        "negative coefficients decrease them. "
                        "Coefficient magnitude indicates influence "
                        "within this fitted model, not causation."
                    )



                    risk_data = risk_data.sort_values(
                        "risk_probability",
                        ascending=False
                    )

                    # -------------------------------------------------
                    # 5. IDENTIFY THE HIGHEST-RISK 10%
                    # -------------------------------------------------

                    top_count = max(
                        1,
                        int(np.ceil(len(risk_data) * 0.10))
                    )

                    top_risk = risk_data.head(
                        top_count
                    ).copy()

                    # Retrospective potential exposure.
                    actual_exposure = top_risk.loc[
                        top_risk["is_leakage"].astype(bool),
                        "leaked_value"
                    ].sum()

                    test_start = (
                        test_data["date"].min().date()
                    )

                    test_end = (
                        test_data["date"].max().date()
                    )

                    # -------------------------------------------------
                    # 6. DISPLAY TEST PERIOD INFORMATION
                    # -------------------------------------------------

                    st.caption(
                        f"Original holdout test period: "
                        f"{test_start} to {test_end} | "
                        f"Model cutoff date: {cutoff_date.date()}"
                    )

                    # -------------------------------------------------
                    # 7. KEY PERFORMANCE INDICATORS
                    # -------------------------------------------------

                    c1, c2, c3 = st.columns(3)

                    c1.metric(
                        "Test Orders Scored",
                        f"{len(risk_data):,}"
                    )

                    c2.metric(
                        "Top 10% High-Risk Orders",
                        f"{top_count:,}"
                    )

                    c3.metric(
                        "Average Top-Decile Risk",
                        f"{top_risk['risk_probability'].mean() * 100:.2f}%"
                    )

                    st.metric(
                        "Historical Potential Exposure in Top 10%",
                        money(actual_exposure)
                    )

                    st.divider()

                    # -------------------------------------------------
                    # 8. RISK PROBABILITY DISTRIBUTION
                    # -------------------------------------------------

                    st.subheader(
                        "Risk Probability Distribution — Test Set"
                    )

                    fig = px.histogram(
                        risk_data,
                        x="risk_probability",
                        nbins=40,
                        labels={
                            "risk_probability":
                            "Predicted Risk Probability"
                        },
                        title="Distribution of Predicted Risk Scores"
                    )

                    fig.update_layout(
                        template="plotly_white",
                        xaxis_title="Predicted Risk Probability",
                        yaxis_title="Number of Orders"
                    )

                    st.plotly_chart(
                        fig,
                        use_container_width=True
                    )

                    # -------------------------------------------------
                    # 9. HIGHEST-RISK ORDERS
                    # -------------------------------------------------

                    st.subheader(
                        "Highest-Risk Orders — Test Set"
                    )

                    display_columns = [
                        "order_id",
                        "date",
                        "category",
                        "ship_state",
                        "fulfilment",
                        "risk_probability",
                        "order_outcome",
                        "leaked_value"
                    ]

                    st.dataframe(
                        top_risk[display_columns],
                        use_container_width=True,
                        hide_index=True
                    )

                    # -------------------------------------------------
                    # 10. DOWNLOAD HIGH-RISK ORDERS
                    # -------------------------------------------------

                    download_csv(
                        top_risk,
                        "highest_risk_test_orders.csv"
                    )

                    # -------------------------------------------------
                    # 11. INTERPRETATION AND DISCLAIMER
                    # -------------------------------------------------

                    st.caption(
                        "Predictions are generated only for records "
                        "in the chronological holdout test period. "
                        "Historical potential exposure is not confirmed "
                        "cash loss, recoverable revenue or realised "
                        "savings. Results reflect the current "
                        "dashboard filters."
                    )

                except Exception as error:

                    st.error(
                        f"Risk prediction failed: {error}"
                    )

                    st.info(
                        "Check that the saved model uses the same "
                        "feature names, data types and preprocessing "
                        "pipeline as the dashboard."
                    )


# ---------------------------------------------------------
# FOOTER
# ---------------------------------------------------------

st.divider()
st.caption(
    "Amazon India Revenue Leakage & Profitability Command Center | "
    "NYCTA Project 02 | Analytical data based on historical records"
)
