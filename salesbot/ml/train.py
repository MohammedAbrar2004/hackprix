"""
SalesBot ML Training CLI

Usage:
    python ml/train.py --data ml/data/sales.csv --output ml/models/lgbm_demand.pkl

Trains a LightGBM regressor on daily aggregated sales data per product.
Saves model + label encoders to a single pickle file.
"""

import argparse
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import mean_absolute_error, mean_squared_error

# Allow running from salesbot/ root
sys.path.insert(0, str(Path(__file__).parent.parent))

from ml.features import (
    load_and_clean,
    build_feature_matrix,
    get_feature_columns,
    get_label_encoders,
    GROUP_COL,
    TARGET_COL,
    DATE_COL,
)


def train(data_path: str, output_path: str) -> None:
    print(f"[train] Loading data from {data_path}")
    raw = load_and_clean(data_path)
    print(f"[train] {len(raw):,} rows loaded, {raw[GROUP_COL].nunique()} products")

    print("[train] Building feature matrix...")
    df = build_feature_matrix(raw, fit=True)

    feature_cols = get_feature_columns()
    # Only keep feature cols that actually exist in df
    feature_cols = [c for c in feature_cols if c in df.columns]

    df_model = df.dropna(subset=feature_cols + [TARGET_COL]).copy()
    print(f"[train] Training rows after dropping NaNs: {len(df_model):,}")

    X = df_model[feature_cols].values
    y = df_model[TARGET_COL].values
    groups = df_model[GROUP_COL].values

    # Time-aware split: hold out last 20% of each product's data
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    train_idx, val_idx = next(splitter.split(X, y, groups=groups))

    X_train, X_val = X[train_idx], X[val_idx]
    y_train, y_val = y[train_idx], y[val_idx]

    print(f"[train] Train: {len(X_train):,} | Val: {len(X_val):,}")

    params = {
        "objective":        "regression",
        "metric":           "mae",
        "n_estimators":     500,
        "learning_rate":    0.05,
        "num_leaves":       63,
        "min_child_samples": 20,
        "subsample":        0.8,
        "colsample_bytree": 0.8,
        "reg_alpha":        0.1,
        "reg_lambda":       0.1,
        "random_state":     42,
        "n_jobs":           -1,
        "verbose":          -1,
    }

    model = lgb.LGBMRegressor(**params)
    model.fit(
        X_train, y_train,
        eval_set=[(X_val, y_val)],
        callbacks=[lgb.early_stopping(50, verbose=False), lgb.log_evaluation(100)],
    )

    preds = model.predict(X_val)
    preds = np.clip(preds, 0, None)
    mae   = mean_absolute_error(y_val, preds)
    rmse  = mean_squared_error(y_val, preds) ** 0.5
    print(f"[train] Validation MAE={mae:.3f}  RMSE={rmse:.3f}")

    # Save model + encoders + feature list + product avg price lookup
    avg_price = (
        raw.groupby(GROUP_COL)
        .apply(lambda g: (g["sales"] / g["quantity"].replace(0, np.nan)).mean())
        .fillna(0)
        .to_dict()
    )
    avg_profit = raw.groupby(GROUP_COL)["profit_ratio"].mean().to_dict()

    artifact = {
        "model":           model,
        "feature_cols":    feature_cols,
        "label_encoders":  get_label_encoders(),
        "avg_price":       avg_price,
        "avg_profit":      avg_profit,
        "products":        list(raw[GROUP_COL].unique()),
        "last_known_date": str(df_model[DATE_COL].max().date()),
        "val_mae":         round(mae, 4),
        "val_rmse":        round(rmse, 4),
    }

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "wb") as f:
        pickle.dump(artifact, f)

    print(f"[train] Model saved to {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data",   required=True, help="Path to sales CSV")
    parser.add_argument("--output", default="ml/models/lgbm_demand.pkl")
    args = parser.parse_args()
    train(args.data, args.output)
