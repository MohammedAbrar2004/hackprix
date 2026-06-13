import subprocess
import sys
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query
import pandas as pd

router = APIRouter(prefix="/forecast", tags=["forecast"])

MODEL_PATH    = Path(__file__).parent.parent.parent / "ml" / "models"    / "lgbm_demand.pkl"
FORECAST_PATH = Path(__file__).parent.parent.parent / "ml" / "forecasts" / "predictions.csv"
DATA_DIR      = Path(__file__).parent.parent.parent / "ml" / "data"

_training_status = {"running": False, "last_trained": None, "error": None}


def _run_training():
    _training_status["running"] = True
    _training_status["error"]   = None
    try:
        # Find the most recently uploaded CSV in ml/data/
        csvs = sorted(DATA_DIR.glob("*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not csvs:
            _training_status["error"] = "No CSV found in ml/data/. Upload a dataset first."
            return

        data_path = str(csvs[0])
        root = Path(__file__).parent.parent.parent

        # Train
        subprocess.run(
            [sys.executable, str(root / "ml" / "train.py"),
             "--data", data_path, "--output", str(MODEL_PATH)],
            check=True, capture_output=True, text=True,
        )

        # Predict
        subprocess.run(
            [sys.executable, str(root / "ml" / "predict.py"),
             "--model", str(MODEL_PATH), "--data", data_path,
             "--horizon", "90", "--output", str(FORECAST_PATH)],
            check=True, capture_output=True, text=True,
        )

        # Score strategy
        subprocess.run(
            [sys.executable, "-c",
             "import sys; sys.path.insert(0, '.'); from ml.strategy_scorer import score; score()"],
            check=True, capture_output=True, text=True, cwd=str(root),
        )

        from datetime import datetime
        _training_status["last_trained"] = str(datetime.utcnow())
    except subprocess.CalledProcessError as e:
        _training_status["error"] = e.stderr or str(e)
    finally:
        _training_status["running"] = False


@router.post("/train")
def trigger_training(background_tasks: BackgroundTasks):
    if _training_status["running"]:
        return {"status": "already_running", "message": "Training is already in progress."}
    background_tasks.add_task(_run_training)
    return {"status": "started", "message": "Training started in background. Check /forecast/status."}


@router.get("/status")
def get_status():
    return {
        "model_exists":  MODEL_PATH.exists(),
        "forecast_exists": FORECAST_PATH.exists(),
        "training_running": _training_status["running"],
        "last_trained":  _training_status["last_trained"],
        "error":         _training_status["error"],
    }


@router.get("/demand")
def get_demand(product: str = Query(None), limit: int = Query(20)):
    if not FORECAST_PATH.exists():
        raise HTTPException(
            status_code=404,
            detail="No forecast found. Trigger POST /forecast/train first."
        )
    df = pd.read_csv(FORECAST_PATH)
    if product:
        df = df[df["product_name"].str.lower().str.contains(product.lower(), na=False)]
    df = df.head(limit * (df["product_name"].nunique() or 1))
    return df.to_dict(orient="records")


@router.get("/summary")
def get_forecast_summary():
    """Per-product 90-day totals — for dashboard charts."""
    if not FORECAST_PATH.exists():
        raise HTTPException(status_code=404, detail="No forecast found.")
    df = pd.read_csv(FORECAST_PATH)
    summary = (
        df.groupby("product_name")
        .agg(
            total_predicted_qty     =("predicted_qty",     "sum"),
            total_predicted_revenue =("predicted_revenue", "sum"),
            avg_profit_ratio        =("avg_profit_ratio",  "mean"),
        )
        .reset_index()
        .sort_values("total_predicted_revenue", ascending=False)
    )
    return summary.round(2).to_dict(orient="records")
