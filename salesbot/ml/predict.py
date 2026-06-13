"""
SalesBot 90-day demand forecasting CLI

Usage:
    python ml/predict.py --model ml/models/lgbm_demand.pkl \
                         --data  ml/data/sales.csv \
                         --horizon 90 \
                         --output ml/forecasts/predictions.csv

Generates per-product daily quantity and revenue predictions for the next N days.
Uses recursive forecasting: each day's prediction feeds into the next day's lag features.
"""

import argparse
import pickle
import sys
from pathlib import Path
from datetime import timedelta

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))

from ml.features import (
    load_and_clean,
    aggregate_daily,
    add_time_features,
    encode_categoricals,
    get_feature_columns,
    GROUP_COL,
    DATE_COL,
    LAG_DAYS,
    ROLLING_DAYS,
)


def _build_future_row(product: str, future_date: pd.Timestamp,
                      history: pd.DataFrame, meta: dict, encoders: dict) -> dict:
    """Build a single feature row for one product on one future date."""
    row = {
        "product_name":      product,
        DATE_COL:            future_date,
        "day_of_week":       future_date.dayofweek,
        "day_of_month":      future_date.day,
        "week_of_year":      future_date.isocalendar()[1],
        "month":             future_date.month,
        "quarter":           (future_date.month - 1) // 3 + 1,
        "year":              future_date.year,
        "is_weekend":        int(future_date.dayofweek >= 5),
        "profit_ratio":      meta.get("avg_profit", {}).get(product, 0.0),
    }

    # Categorical encodings
    for col, le in encoders.items():
        val = product if col == "product_name" else meta.get(f"dominant_{col}", {}).get(product, le.classes_[0])
        val = val if val in set(le.classes_) else le.classes_[0]
        row[f"{col}_enc"] = int(le.transform([val])[0])

    # Lag features from rolling history
    prod_hist = history[history[GROUP_COL] == product].sort_values(DATE_COL)

    for lag in LAG_DAYS:
        lag_date = future_date - timedelta(days=lag)
        past = prod_hist[prod_hist[DATE_COL] <= lag_date]
        if len(past) > 0:
            row[f"qty_lag_{lag}"]   = float(past.iloc[-1]["quantity"])
            row[f"sales_lag_{lag}"] = float(past.iloc[-1]["sales"])
        else:
            row[f"qty_lag_{lag}"]   = 0.0
            row[f"sales_lag_{lag}"] = 0.0

    for window in ROLLING_DAYS:
        cutoff = future_date - timedelta(days=1)
        past_w = prod_hist[prod_hist[DATE_COL] <= cutoff].tail(window)
        if len(past_w) > 0:
            row[f"qty_roll_mean_{window}"]  = float(past_w["quantity"].mean())
            row[f"qty_roll_std_{window}"]   = float(past_w["quantity"].std(ddof=0) if len(past_w) > 1 else 0)
            row[f"sales_roll_mean_{window}"] = float(past_w["sales"].mean())
        else:
            row[f"qty_roll_mean_{window}"]   = 0.0
            row[f"qty_roll_std_{window}"]    = 0.0
            row[f"sales_roll_mean_{window}"]  = 0.0

    return row


def predict(model_path: str, data_path: str, horizon: int, output_path: str) -> None:
    print(f"[predict] Loading model from {model_path}")
    with open(model_path, "rb") as f:
        artifact = pickle.load(f)

    model        = artifact["model"]
    feature_cols = artifact["feature_cols"]
    encoders     = artifact["label_encoders"]
    avg_price    = artifact["avg_price"]
    avg_profit   = artifact["avg_profit"]
    products     = artifact["products"]
    last_date    = pd.Timestamp(artifact["last_known_date"])

    print(f"[predict] Loading historical data from {data_path}")
    raw = load_and_clean(data_path)
    history = aggregate_daily(raw)

    # Build dominant categorical lookups per product
    meta = {"avg_profit": avg_profit}
    for col in ["category_name", "customer_segment", "market", "order_region"]:
        if col in raw.columns:
            meta[f"dominant_{col}"] = (
                raw.groupby(GROUP_COL)[col]
                .agg(lambda x: x.mode().iloc[0] if len(x) > 0 else "Unknown")
                .to_dict()
            )

    forecast_start = last_date + timedelta(days=1)
    future_dates   = [forecast_start + timedelta(days=i) for i in range(horizon)]

    print(f"[predict] Forecasting {horizon} days × {len(products)} products...")
    records = []

    for product in products:
        rolling_history = history[history[GROUP_COL] == product].copy()

        for future_date in future_dates:
            row = _build_future_row(product, future_date, rolling_history, meta, encoders)
            feat_vec = np.array([[row.get(c, 0.0) for c in feature_cols]])
            pred_qty = float(np.clip(model.predict(feat_vec)[0], 0, None))

            unit_price = avg_price.get(product, 0.0)
            pred_revenue = pred_qty * unit_price

            records.append({
                "product_name":      product,
                "date":              future_date.date(),
                "predicted_qty":     round(pred_qty, 2),
                "predicted_revenue": round(pred_revenue, 2),
                "unit_price":        round(unit_price, 2),
                "avg_profit_ratio":  round(avg_profit.get(product, 0.0), 4),
            })

            # Append prediction to rolling history so next lag uses it
            new_row = pd.DataFrame([{
                GROUP_COL:   product,
                DATE_COL:    future_date,
                "quantity":  pred_qty,
                "sales":     pred_revenue,
            }])
            rolling_history = pd.concat([rolling_history, new_row], ignore_index=True)

    out_df = pd.DataFrame(records)
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    out_df.to_csv(output_path, index=False)
    print(f"[predict] {len(out_df):,} rows written to {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model",   default="ml/models/lgbm_demand.pkl")
    parser.add_argument("--data",    required=True, help="Path to original sales CSV (for history)")
    parser.add_argument("--horizon", type=int, default=90)
    parser.add_argument("--output",  default="ml/forecasts/predictions.csv")
    args = parser.parse_args()
    predict(args.model, args.data, args.horizon, args.output)
