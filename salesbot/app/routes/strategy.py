from pathlib import Path

import pandas as pd
from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/strategy", tags=["strategy"])

STRATEGY_PATH = Path(__file__).parent.parent.parent / "ml" / "forecasts" / "strategy.csv"


@router.get("/promotions")
def get_promotions(
    recommendation: str = Query(None, description="Filter by: Promote, Maintain, Discount, Monitor"),
    limit: int = Query(50),
):
    if not STRATEGY_PATH.exists():
        raise HTTPException(
            status_code=404,
            detail="No strategy file. Trigger POST /forecast/train first."
        )
    df = pd.read_csv(STRATEGY_PATH)
    if recommendation:
        df = df[df["recommendation"].str.lower() == recommendation.lower()]
    df = df.head(limit)
    return {
        "products": df.to_dict(orient="records"),
        "total":    len(df),
    }


@router.get("/summary")
def get_strategy_summary():
    """Counts per recommendation label — for dashboard KPI cards."""
    if not STRATEGY_PATH.exists():
        raise HTTPException(status_code=404, detail="No strategy file found.")
    df = pd.read_csv(STRATEGY_PATH)
    counts = df["recommendation"].value_counts().to_dict()
    return {
        "total_products": len(df),
        "promote":   counts.get("Promote",  0),
        "maintain":  counts.get("Maintain", 0),
        "discount":  counts.get("Discount", 0),
        "monitor":   counts.get("Monitor",  0),
        "top_promote": df[df["recommendation"] == "Promote"].head(3)[["product_name", "promotion_score"]].to_dict(orient="records"),
    }
