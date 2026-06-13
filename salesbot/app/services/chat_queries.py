"""
Sales-specific DB query functions for SalesBot chat pipeline.
All queries read from the sales_records table.
Returns typed dicts — no LLM involved.
"""

from collections import defaultdict
from pathlib import Path

import pandas as pd
from sqlalchemy import func, extract
from sqlalchemy.orm import Session

from app.models import SalesRecord

FORECAST_CSV  = Path(__file__).parent.parent.parent / "ml" / "forecasts" / "predictions.csv"
STRATEGY_CSV  = Path(__file__).parent.parent.parent / "ml" / "forecasts" / "strategy.csv"

_MONTH_NAMES = {
    "january": 1,  "february": 2,  "march": 3,    "april": 4,
    "may": 5,       "june": 6,      "july": 7,     "august": 8,
    "september": 9, "october": 10,  "november": 11, "december": 12,
    "jan": 1, "feb": 2, "mar": 3, "apr": 4,
    "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


def _apply_date_filter(query, date_str: str | None):
    if not date_str:
        return query
    d = date_str.lower().strip()
    if d.startswith("q") and len(d) >= 2 and d[1].isdigit():
        q = int(d[1])
        month_start = (q - 1) * 3 + 1
        month_end   = q * 3
        parts = d.split()
        year  = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None
        q_filter = query.filter(
            extract("month", SalesRecord.order_date) >= month_start,
            extract("month", SalesRecord.order_date) <= month_end,
        )
        if year:
            q_filter = q_filter.filter(extract("year", SalesRecord.order_date) == year)
        return q_filter
    parts = d.split()
    month_num = _MONTH_NAMES.get(parts[0])
    if month_num:
        year = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else None
        q = query.filter(extract("month", SalesRecord.order_date) == month_num)
        if year:
            q = q.filter(extract("year", SalesRecord.order_date) == year)
        return q
    if len(d) == 7 and d[4] == "-":
        try:
            year, month = int(d[:4]), int(d[5:])
            return query.filter(
                extract("year",  SalesRecord.order_date) == year,
                extract("month", SalesRecord.order_date) == month,
            )
        except ValueError:
            pass
    if d.isdigit() and len(d) == 4:
        return query.filter(extract("year", SalesRecord.order_date) == int(d))
    return query


def _base(db: Session, date_filter: str | None = None):
    q = db.query(SalesRecord)
    return _apply_date_filter(q, date_filter)


# ── 8 query functions ──────────────────────────────────────────────────────────

def query_sales_summary(db: Session, date_filter: str | None = None) -> dict:
    rows = _base(db, date_filter).all()
    if not rows:
        return {"status": "no_data", "message": "No sales data found.", "date_filter": date_filter}

    total_revenue = sum(r.sales    for r in rows)
    total_units   = sum(r.quantity for r in rows)
    n_orders      = len({r.order_id for r in rows if r.order_id})
    n_products    = len({r.product_name for r in rows})
    avg_order     = total_revenue / max(n_orders, 1)
    avg_profit    = sum(r.profit_ratio for r in rows) / len(rows)

    return {
        "total_revenue":    round(total_revenue, 2),
        "total_units_sold": int(total_units),
        "avg_order_value":  round(avg_order, 2),
        "order_count":      n_orders,
        "product_count":    n_products,
        "avg_profit_ratio": round(avg_profit, 4),
        "date_filter":      date_filter,
    }


def query_top_products_by_revenue(db: Session, date_filter: str | None = None, limit: int = 5) -> dict:
    rows = _base(db, date_filter).all()
    if not rows:
        return {"status": "no_data", "message": "No sales data found.", "date_filter": date_filter}

    rev: dict[str, float] = defaultdict(float)
    qty: dict[str, int]   = defaultdict(int)
    for r in rows:
        rev[r.product_name] += r.sales
        qty[r.product_name] += r.quantity

    sorted_rev = sorted(rev.items(), key=lambda x: x[1], reverse=True)[:limit]
    total = sum(v for _, v in sorted_rev)

    return {
        "products": [
            {
                "product_name":  name,
                "total_revenue": round(revenue, 2),
                "total_qty":     qty[name],
                "revenue_share": round(revenue / total * 100, 1) if total else 0,
            }
            for name, revenue in sorted_rev
        ],
        "ranked_by":   "revenue",
        "date_filter": date_filter,
    }


def query_top_products_by_volume(db: Session, date_filter: str | None = None, limit: int = 5) -> dict:
    rows = _base(db, date_filter).all()
    if not rows:
        return {"status": "no_data", "message": "No sales data found.", "date_filter": date_filter}

    qty: dict[str, int]   = defaultdict(int)
    rev: dict[str, float] = defaultdict(float)
    for r in rows:
        qty[r.product_name] += r.quantity
        rev[r.product_name] += r.sales

    sorted_qty = sorted(qty.items(), key=lambda x: x[1], reverse=True)[:limit]

    return {
        "products": [
            {
                "product_name":  name,
                "total_qty":     volume,
                "total_revenue": round(rev[name], 2),
            }
            for name, volume in sorted_qty
        ],
        "ranked_by":   "volume",
        "date_filter": date_filter,
    }


def query_revenue_trend(db: Session) -> dict:
    rows = db.query(SalesRecord).order_by(SalesRecord.order_date).all()
    if not rows:
        return {"status": "no_data", "message": "No sales data found."}

    monthly: dict[str, float] = defaultdict(float)
    for r in rows:
        key = r.order_date.strftime("%Y-%m")
        monthly[key] += r.sales

    months = sorted(monthly.keys())
    if len(months) < 2:
        return {
            "status": "insufficient_data",
            "message": "Need at least 2 months of data for trend.",
            "monthly": [{"month": m, "revenue": round(monthly[m], 2), "mom_change": None} for m in months],
        }

    result = []
    for i, m in enumerate(months):
        rev  = monthly[m]
        prev = monthly[months[i - 1]] if i > 0 else None
        mom  = round((rev - prev) / prev * 100, 1) if prev and prev > 0 else None
        result.append({"month": m, "revenue": round(rev, 2), "mom_change": mom})

    first, last = monthly[months[0]], monthly[months[-1]]
    overall = round((last - first) / first * 100, 1) if first > 0 else 0

    return {
        "monthly":         result,
        "trend_direction": "growing" if overall >= 0 else "declining",
        "overall_change":  overall,
        "first_month":     months[0],
        "last_month":      months[-1],
    }


def query_top_customers(db: Session, date_filter: str | None = None, limit: int = 5) -> dict:
    rows = _base(db, date_filter).all()
    if not rows:
        return {"status": "no_data", "message": "No sales data found.", "date_filter": date_filter}

    seg_rev:    dict[str, float] = defaultdict(float)
    seg_orders: dict[str, int]   = defaultdict(int)
    for r in rows:
        seg = r.customer_segment or "Unknown"
        seg_rev[seg]    += r.sales
        seg_orders[seg] += 1

    sorted_segs = sorted(seg_rev.items(), key=lambda x: x[1], reverse=True)[:limit]
    total = sum(v for _, v in sorted_segs)

    return {
        "segments": [
            {
                "segment":     seg,
                "total_spend": round(spend, 2),
                "orders":      seg_orders[seg],
                "share_pct":   round(spend / total * 100, 1) if total else 0,
            }
            for seg, spend in sorted_segs
        ],
        "date_filter": date_filter,
    }


def query_sales_velocity(db: Session) -> dict:
    rows = db.query(SalesRecord).order_by(SalesRecord.order_date).all()
    if not rows:
        return {"status": "no_data", "message": "No sales data found."}

    prod_qty:    dict[str, int]       = defaultdict(int)
    prod_months: dict[str, set]       = defaultdict(set)
    prod_rev:    dict[str, float]     = defaultdict(float)

    for r in rows:
        prod_qty[r.product_name]    += r.quantity
        prod_rev[r.product_name]    += r.sales
        prod_months[r.product_name].add(r.order_date.strftime("%Y-%m"))

    velocities = []
    for name, qty in prod_qty.items():
        months_active = max(len(prod_months[name]), 1)
        vel = round(qty / months_active, 2)
        velocities.append({
            "product_name":       name,
            "total_qty_sold":     qty,
            "months_active":      months_active,
            "velocity_per_month": vel,
            "total_revenue":      round(prod_rev[name], 2),
        })

    velocities.sort(key=lambda x: x["velocity_per_month"], reverse=True)
    median_v = velocities[len(velocities) // 2]["velocity_per_month"] if velocities else 0

    for v in velocities:
        v["label"] = "fast" if v["velocity_per_month"] >= median_v else "slow"

    return {
        "products":        velocities,
        "fast_movers":     [v for v in velocities if v["label"] == "fast"][:5],
        "slow_movers":     [v for v in velocities if v["label"] == "slow"][-5:],
        "median_velocity": round(median_v, 2),
    }


def query_seasonal_patterns(db: Session) -> dict:
    rows = db.query(SalesRecord).order_by(SalesRecord.order_date).all()
    if not rows:
        return {"status": "no_data", "message": "No sales data found."}

    quarterly: dict[str, float] = defaultdict(float)
    monthly:   dict[str, float] = defaultdict(float)

    for r in rows:
        m = r.order_date.month
        y = r.order_date.year
        quarterly[f"Q{(m - 1) // 3 + 1} {y}"] += r.sales
        monthly[r.order_date.strftime("%Y-%m")] += r.sales

    best_q  = max(quarterly, key=quarterly.get) if quarterly else None
    worst_q = min(quarterly, key=quarterly.get) if quarterly else None
    best_m  = max(monthly,   key=monthly.get)   if monthly   else None

    return {
        "quarterly":             [{"quarter": q, "revenue": round(v, 2)} for q, v in sorted(quarterly.items())],
        "monthly":               [{"month": m,   "revenue": round(v, 2)} for m, v in sorted(monthly.items())],
        "best_quarter":          best_q,
        "worst_quarter":         worst_q,
        "best_month":            best_m,
        "best_quarter_revenue":  round(quarterly[best_q],  2) if best_q  else 0,
        "worst_quarter_revenue": round(quarterly[worst_q], 2) if worst_q else 0,
    }


def query_strategy_suggestions(db: Session) -> dict:
    if not STRATEGY_CSV.exists():
        return {
            "status":  "no_model",
            "message": "No strategy file found. Upload data and train the model first.",
        }
    df = pd.read_csv(STRATEGY_CSV)
    records = df.head(10).to_dict(orient="records")
    return {"strategies": records, "total_products": len(df)}
