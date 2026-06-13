"""
Strategy Scorer — ranks products for marketing promotion priority.

Inputs:
  - predictions.csv  (from predict.py)
  - historical sales data (for current velocity baseline)

Scoring formula per product:
  score = w1 * demand_growth_norm
        + w2 * profit_ratio_norm
        - w3 * current_velocity_norm   (already fast = less need to push)

Outputs a ranked list with recommendation labels:
  Promote   — high score, moderate velocity (untapped potential)
  Maintain  — already strong, keep focus
  Discount  — low growth forecast + low profit (need to clear stock)
  Monitor   — low score, low data confidence
"""

from pathlib import Path
import numpy as np
import pandas as pd


WEIGHTS = {"demand_growth": 0.45, "profit_ratio": 0.35, "inverse_velocity": 0.20}

FORECAST_FILE  = Path(__file__).parent / "forecasts" / "predictions.csv"
STRATEGY_FILE  = Path(__file__).parent / "forecasts" / "strategy.csv"


def _normalize(series: pd.Series) -> pd.Series:
    mn, mx = series.min(), series.max()
    if mx == mn:
        return pd.Series(0.5, index=series.index)
    return (series - mn) / (mx - mn)


def score(forecast_path: str | None = None, strategy_output: str | None = None) -> pd.DataFrame:
    forecast_path   = forecast_path   or str(FORECAST_FILE)
    strategy_output = strategy_output or str(STRATEGY_FILE)

    if not Path(forecast_path).exists():
        raise FileNotFoundError(f"Forecast file not found: {forecast_path}. Run predict.py first.")

    preds = pd.read_csv(forecast_path, parse_dates=["date"])

    # Per-product 90-day aggregates
    summary = (
        preds.groupby("product_name")
        .agg(
            total_predicted_qty     =("predicted_qty",     "sum"),
            total_predicted_revenue =("predicted_revenue", "sum"),
            avg_profit_ratio        =("avg_profit_ratio",  "mean"),
            unit_price              =("unit_price",        "mean"),
        )
        .reset_index()
    )

    # Demand growth: compare first-half vs second-half of forecast window
    mid = preds["date"].median()
    first_half  = preds[preds["date"] <= mid].groupby("product_name")["predicted_qty"].mean()
    second_half = preds[preds["date"] >  mid].groupby("product_name")["predicted_qty"].mean()
    growth = ((second_half - first_half) / first_half.replace(0, np.nan)).fillna(0)
    summary["demand_growth"] = summary["product_name"].map(growth).fillna(0)

    # Current velocity: avg daily qty in last 30 days of forecast (proxy for current pace)
    last_30 = preds.sort_values("date").groupby("product_name").tail(30)
    velocity = last_30.groupby("product_name")["predicted_qty"].mean()
    summary["current_velocity"] = summary["product_name"].map(velocity).fillna(0)

    # Normalize
    summary["growth_norm"]    = _normalize(summary["demand_growth"].clip(lower=0))
    summary["profit_norm"]    = _normalize(summary["avg_profit_ratio"].clip(lower=0))
    summary["inv_vel_norm"]   = 1 - _normalize(summary["current_velocity"])  # invert

    # Composite score
    summary["promotion_score"] = (
        WEIGHTS["demand_growth"]    * summary["growth_norm"]
        + WEIGHTS["profit_ratio"]   * summary["profit_norm"]
        + WEIGHTS["inverse_velocity"] * summary["inv_vel_norm"]
    ).round(4)

    # Recommendation label
    def _label(row):
        score = row["promotion_score"]
        vel   = row["current_velocity"]
        growth = row["demand_growth"]
        profit = row["avg_profit_ratio"]

        if vel > summary["current_velocity"].quantile(0.75) and growth >= 0:
            return "Maintain"
        if score >= 0.65:
            return "Promote"
        if growth < -0.1 and profit < summary["avg_profit_ratio"].median():
            return "Discount"
        return "Monitor"

    summary["recommendation"] = summary.apply(_label, axis=1)

    summary = summary.sort_values("promotion_score", ascending=False).reset_index(drop=True)
    summary["rank"] = summary.index + 1

    # Round for readability
    for col in ["total_predicted_qty", "total_predicted_revenue", "avg_profit_ratio",
                "unit_price", "demand_growth", "current_velocity", "promotion_score"]:
        summary[col] = summary[col].round(2)

    out_cols = [
        "rank", "product_name", "recommendation", "promotion_score",
        "total_predicted_qty", "total_predicted_revenue",
        "avg_profit_ratio", "unit_price", "demand_growth", "current_velocity",
    ]
    result = summary[out_cols]
    result.to_csv(strategy_output, index=False)
    print(f"[strategy] {len(result)} products scored -> {strategy_output}")
    return result


if __name__ == "__main__":
    result = score()
    print(result.head(10).to_string(index=False))
