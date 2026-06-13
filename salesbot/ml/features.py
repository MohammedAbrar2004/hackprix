"""
Feature engineering for SalesBot demand forecasting.

Input: pandas DataFrame with columns matching sales_records table.
Output: feature matrix ready for LightGBM training/inference.
"""

import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder


# Column name mapping from CSV headers to internal names
CSV_COLUMN_MAP = {
    "Type":                         "type",
    "Order Item Quantity":          "quantity",
    "Sales":                        "sales",
    "Order Item Profit Ratio":      "profit_ratio",
    "Benefit per order":            "benefit_per_order",
    "Category Name":                "category_name",
    "Customer Segment":             "customer_segment",
    "Market":                       "market",
    "Order Region":                 "order_region",
    "Order Status":                 "order_status",
    "Shipping Mode":                "shipping_mode",
    "Product Name":                 "product_name",
    "order date (DateOrders)":      "order_date",
    "Order Id":                     "order_id",
    "Customer City":                "customer_city",
    "Order City":                   "order_city",
    "Order Country":                "order_country",
    "Department Name":              "department_name",
}

TARGET_COL = "quantity"
DATE_COL   = "order_date"
GROUP_COL  = "product_name"

LAG_DAYS     = [7, 14, 30, 60, 90]
ROLLING_DAYS = [7, 30]


def load_and_clean(path: str) -> pd.DataFrame:
    """Load CSV, rename columns, parse dates, drop rows with missing target."""
    for enc in ("utf-8", "latin-1", "cp1252"):
        try:
            df = pd.read_csv(path, encoding=enc, low_memory=False)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ValueError(f"Could not decode {path} — try saving it as UTF-8.")

    # Keep only columns we care about
    rename = {k: v for k, v in CSV_COLUMN_MAP.items() if k in df.columns}
    df = df.rename(columns=rename)

    needed = {"order_date", "product_name", "quantity", "sales", "profit_ratio"}
    missing = needed - set(df.columns)
    if missing:
        raise ValueError(f"CSV is missing required columns: {missing}")

    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    df = df.dropna(subset=["order_date", "quantity"])
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(0).astype(int)
    df["sales"]    = pd.to_numeric(df["sales"],    errors="coerce").fillna(0.0)
    df["profit_ratio"] = pd.to_numeric(df["profit_ratio"], errors="coerce").fillna(0.0)

    for col in ["category_name", "customer_segment", "market", "order_region",
                "order_status", "shipping_mode"]:
        if col not in df.columns:
            df[col] = "Unknown"
        else:
            df[col] = df[col].fillna("Unknown")

    df = df.sort_values("order_date").reset_index(drop=True)
    return df


def aggregate_daily(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate to one row per (product_name, date) — summing quantity and sales,
    averaging profit_ratio. Adds dominant category/segment/market per product.
    """
    agg = (
        df.groupby([GROUP_COL, pd.Grouper(key=DATE_COL, freq="D")])
        .agg(
            quantity=("quantity", "sum"),
            sales=("sales", "sum"),
            profit_ratio=("profit_ratio", "mean"),
        )
        .reset_index()
    )

    # Dominant categorical values per product
    for col in ["category_name", "customer_segment", "market", "order_region"]:
        if col in df.columns:
            dominant = (
                df.groupby(GROUP_COL)[col]
                .agg(lambda x: x.mode().iloc[0] if len(x) > 0 else "Unknown")
                .reset_index()
                .rename(columns={col: col})
            )
            agg = agg.merge(dominant, on=GROUP_COL, how="left")

    return agg.sort_values([GROUP_COL, DATE_COL]).reset_index(drop=True)


def add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["day_of_week"]  = df[DATE_COL].dt.dayofweek
    df["day_of_month"] = df[DATE_COL].dt.day
    df["week_of_year"] = df[DATE_COL].dt.isocalendar().week.astype(int)
    df["month"]        = df[DATE_COL].dt.month
    df["quarter"]      = df[DATE_COL].dt.quarter
    df["year"]         = df[DATE_COL].dt.year
    df["is_weekend"]   = (df["day_of_week"] >= 5).astype(int)
    return df


def add_lag_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for lag in LAG_DAYS:
        df[f"qty_lag_{lag}"] = (
            df.groupby(GROUP_COL)["quantity"]
            .shift(lag)
        )
        df[f"sales_lag_{lag}"] = (
            df.groupby(GROUP_COL)["sales"]
            .shift(lag)
        )
    return df


def add_rolling_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for window in ROLLING_DAYS:
        df[f"qty_roll_mean_{window}"] = (
            df.groupby(GROUP_COL)["quantity"]
            .transform(lambda x: x.shift(1).rolling(window, min_periods=1).mean())
        )
        df[f"qty_roll_std_{window}"] = (
            df.groupby(GROUP_COL)["quantity"]
            .transform(lambda x: x.shift(1).rolling(window, min_periods=1).std().fillna(0))
        )
        df[f"sales_roll_mean_{window}"] = (
            df.groupby(GROUP_COL)["sales"]
            .transform(lambda x: x.shift(1).rolling(window, min_periods=1).mean())
        )
    return df


_label_encoders: dict[str, LabelEncoder] = {}


def encode_categoricals(df: pd.DataFrame, fit: bool = True) -> pd.DataFrame:
    df = df.copy()
    cat_cols = ["product_name", "category_name", "customer_segment", "market", "order_region"]
    for col in cat_cols:
        if col not in df.columns:
            continue
        if fit:
            le = LabelEncoder()
            df[f"{col}_enc"] = le.fit_transform(df[col].astype(str))
            _label_encoders[col] = le
        else:
            le = _label_encoders.get(col)
            if le is None:
                df[f"{col}_enc"] = 0
                continue
            known = set(le.classes_)
            df[col] = df[col].astype(str).apply(lambda x: x if x in known else le.classes_[0])
            df[f"{col}_enc"] = le.transform(df[col])
    return df


def get_feature_columns() -> list[str]:
    time_cols    = ["day_of_week", "day_of_month", "week_of_year", "month", "quarter", "year", "is_weekend"]
    lag_cols     = [f"qty_lag_{d}" for d in LAG_DAYS] + [f"sales_lag_{d}" for d in LAG_DAYS]
    rolling_cols = (
        [f"qty_roll_mean_{w}" for w in ROLLING_DAYS]
        + [f"qty_roll_std_{w}" for w in ROLLING_DAYS]
        + [f"sales_roll_mean_{w}" for w in ROLLING_DAYS]
    )
    enc_cols     = ["product_name_enc", "category_name_enc", "customer_segment_enc",
                    "market_enc", "order_region_enc"]
    value_cols   = ["profit_ratio"]
    return time_cols + lag_cols + rolling_cols + enc_cols + value_cols


def build_feature_matrix(df: pd.DataFrame, fit: bool = True) -> pd.DataFrame:
    """Full pipeline: aggregate → time → lag → rolling → encode → return."""
    df = aggregate_daily(df)
    df = add_time_features(df)
    df = add_lag_features(df)
    df = add_rolling_features(df)
    df = encode_categoricals(df, fit=fit)
    return df


def get_label_encoders() -> dict[str, LabelEncoder]:
    return _label_encoders
