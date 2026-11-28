from pathlib import Path
import sqlite3
import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

warnings.filterwarnings("ignore")

DB_PATH = "data/processed/amazon_revenue.db"
REPORT_DIR = Path("reports")
REPORT_DIR.mkdir(exist_ok=True)

HORIZON = 14
SEASONAL_PERIOD = 7
MOVING_WINDOW = 7
CENSORING_DAYS = 7


def moving_average_forecast(history, periods):
    values = list(history.astype(float))
    predictions = []

    for _ in range(periods):
        prediction = max(0.0, float(np.mean(values[-MOVING_WINDOW:])))
        predictions.append(prediction)
        values.append(prediction)

    return np.array(predictions)


def calculate_mape(actual, predicted):
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    # MAPE is undefined when actual demand is zero.
    mask = actual > 0

    if not mask.any():
        return np.nan, 0

    score = np.mean(
        np.abs((actual[mask] - predicted[mask]) / actual[mask])
    ) * 100

    return float(score), int(mask.sum())


def main():
    query = """
        SELECT
            d.full_date,
            p.category,
            SUM(f.qty) AS delivered_units
        FROM fact_order_lines f
        JOIN dim_date d
            ON f.date_key = d.date_key
        JOIN dim_product p
            ON f.product_key = p.product_key
        WHERE f.order_outcome = 'delivered'
          AND p.category IS NOT NULL
          AND TRIM(p.category) != ''
        GROUP BY d.full_date, p.category
        ORDER BY d.full_date
    """

    with sqlite3.connect(DB_PATH) as conn:
        data = pd.read_sql_query(query, conn)
        dataset_end = pd.read_sql_query(
            """
            SELECT MAX(d.full_date) AS dataset_end
            FROM fact_order_lines f
            JOIN dim_date d ON f.date_key = d.date_key
            """,
            conn
        ).iloc[0, 0]

    if data.empty:
        raise ValueError("No delivered category data found.")

    data["full_date"] = pd.to_datetime(data["full_date"])
    data["delivered_units"] = pd.to_numeric(
        data["delivered_units"], errors="coerce"
    ).fillna(0)

    dataset_end = pd.to_datetime(dataset_end)
    reliable_end = dataset_end - pd.Timedelta(days=CENSORING_DAYS)

    reliable_data = data[data["full_date"] <= reliable_end].copy()

    if reliable_data.empty:
        raise ValueError("No reliable historical data available.")

    category_totals = (
        reliable_data.groupby("category")["delivered_units"]
        .sum()
        .sort_values(ascending=False)
    )

    top_categories = category_totals.head(3).index.tolist()

    all_dates = pd.date_range(
        reliable_data["full_date"].min(),
        reliable_end,
        freq="D"
    )

    metrics = []
    future_forecasts = []

    print("\nFORECASTING DATA WINDOW")
    print(f"Dataset end: {dataset_end.date()}")
    print(f"Reliable training cutoff: {reliable_end.date()}")
    print(f"Excluded incomplete cohorts: {CENSORING_DAYS} days")
    print(
        f"Validation period: "
        f"{(reliable_end - pd.Timedelta(days=HORIZON - 1)).date()} "
        f"to {reliable_end.date()}"
    )

    print("\nTOP 3 CATEGORIES BY DELIVERED UNITS")
    print(category_totals.head(3).to_string())

    for category in top_categories:
        category_data = reliable_data[
            reliable_data["category"] == category
        ]

        series = (
            category_data.groupby("full_date")["delivered_units"]
            .sum()
            .reindex(all_dates, fill_value=0)
            .astype(float)
        )

        if len(series) < 42:
            print(f"Skipping {category}: insufficient history.")
            continue

        # Validate on the last 14 reliable days only.
        train = series.iloc[:-HORIZON]
        test = series.iloc[-HORIZON:]

        # Model 1: 7-day moving average.
        ma_test = moving_average_forecast(train, HORIZON)
        ma_mape, ma_valid_days = calculate_mape(test, ma_test)

        # Model 2: Holt-Winters with weekly seasonality.
        hw_validation_model = ExponentialSmoothing(
            train,
            trend="add",
            seasonal="add",
            seasonal_periods=SEASONAL_PERIOD,
            initialization_method="estimated"
        ).fit(optimized=True)

        hw_test = np.maximum(
            0,
            hw_validation_model.forecast(HORIZON).to_numpy()
        )

        hw_mape, hw_valid_days = calculate_mape(test, hw_test)

        metrics.extend([
            {
                "category": category,
                "model": "7-Day Moving Average",
                "MAPE_percent": ma_mape,
                "nonzero_test_days": ma_valid_days,
                "test_days": HORIZON,
                "training_end": train.index.max().date().isoformat(),
                "validation_start": test.index.min().date().isoformat(),
                "validation_end": test.index.max().date().isoformat()
            },
            {
                "category": category,
                "model": "Holt-Winters",
                "MAPE_percent": hw_mape,
                "nonzero_test_days": hw_valid_days,
                "test_days": HORIZON,
                "training_end": train.index.max().date().isoformat(),
                "validation_start": test.index.min().date().isoformat(),
                "validation_end": test.index.max().date().isoformat()
            }
        ])

        # Refit using all reliable history through June 22.
        # Forecast 7 bridge days plus the requested 14 future days.
        total_forecast_period = CENSORING_DAYS + HORIZON

        ma_extended = moving_average_forecast(
            series, total_forecast_period
        )

        hw_full_model = ExponentialSmoothing(
            series,
            trend="add",
            seasonal="add",
            seasonal_periods=SEASONAL_PERIOD,
            initialization_method="estimated"
        ).fit(optimized=True)

        hw_extended = np.maximum(
            0,
            hw_full_model.forecast(total_forecast_period).to_numpy()
        )

        # Discard the 7 bridge days and retain the following 14 days.
        ma_future = ma_extended[CENSORING_DAYS:]
        hw_future = hw_extended[CENSORING_DAYS:]

        forecast_dates = pd.date_range(
            reliable_end + pd.Timedelta(days=CENSORING_DAYS + 1),
            periods=HORIZON,
            freq="D"
        )

        for date, ma_value, hw_value in zip(
            forecast_dates, ma_future, hw_future
        ):
            future_forecasts.extend([
                {
                    "date": date.date().isoformat(),
                    "category": category,
                    "model": "7-Day Moving Average",
                    "forecast_units": round(float(ma_value), 2)
                },
                {
                    "date": date.date().isoformat(),
                    "category": category,
                    "model": "Holt-Winters",
                    "forecast_units": round(float(hw_value), 2)
                }
            ])

        print(f"\nCompleted: {category}")
        print(f"Moving Average MAPE: {ma_mape:.2f}%")
        print(f"Holt-Winters MAPE: {hw_mape:.2f}%")

    metrics_df = pd.DataFrame(metrics)
    forecasts_df = pd.DataFrame(future_forecasts)

    if metrics_df.empty or forecasts_df.empty:
        raise RuntimeError("Forecasting did not produce complete results.")

    metrics_df.to_csv(
        REPORT_DIR / "forecast_metrics.csv", index=False
    )
    forecasts_df.to_csv(
        REPORT_DIR / "forecast_14_days.csv", index=False
    )

    print("\nBEST MODEL BY CATEGORY")
    best = (
        metrics_df.sort_values("MAPE_percent")
        .groupby("category", as_index=False)
        .first()
    )
    print(best.to_string(index=False))

    print("\nFORECAST SUMMARY")
    print(
        forecasts_df.groupby(["category", "model"])["forecast_units"]
        .sum()
        .round(2)
        .to_string()
    )

    print("\nFORECAST PERIOD")
    print(f"{forecasts_df['date'].min()} to {forecasts_df['date'].max()}")

    print("\nFILES CREATED:")
    print("reports/forecast_metrics.csv")
    print("reports/forecast_14_days.csv")


if __name__ == "__main__":
    main()
