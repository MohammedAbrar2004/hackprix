"""
CSV ingestion service — parses the uploaded sales dataset and bulk-inserts
into the sales_records table.
"""

import uuid
from datetime import datetime
from io import BytesIO

import pandas as pd
from sqlalchemy.orm import Session

from app.models import SalesRecord
from ml.features import CSV_COLUMN_MAP


def ingest_csv(file_bytes: bytes, db: Session) -> dict:
    """
    Parse CSV bytes, map columns, bulk-insert into sales_records.
    Returns {"rows_inserted": N, "products": K, "date_range": [...]}
    """
    for enc in ("utf-8", "latin-1", "cp1252"):
        try:
            df = pd.read_csv(BytesIO(file_bytes), encoding=enc, low_memory=False)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ValueError("Could not decode CSV — try saving it as UTF-8.")

    # Rename columns using the shared map
    rename = {k: v for k, v in CSV_COLUMN_MAP.items() if k in df.columns}
    df = df.rename(columns=rename)

    # Required columns check
    needed = {"order_date", "product_name", "quantity", "sales"}
    missing = needed - set(df.columns)
    if missing:
        raise ValueError(f"CSV missing required columns: {missing}")

    # Parse & clean
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    df = df.dropna(subset=["order_date", "product_name"])
    df["quantity"]          = pd.to_numeric(df.get("quantity"),          errors="coerce").fillna(0).astype(int)
    df["sales"]             = pd.to_numeric(df.get("sales"),             errors="coerce").fillna(0.0)
    df["profit_ratio"]      = pd.to_numeric(df.get("profit_ratio"),      errors="coerce").fillna(0.0)
    df["benefit_per_order"] = pd.to_numeric(df.get("benefit_per_order"), errors="coerce").fillna(0.0)

    for col in ["category_name", "customer_segment", "market", "order_region",
                "order_status", "shipping_mode", "order_id"]:
        if col not in df.columns:
            df[col] = None
        else:
            df[col] = df[col].where(pd.notna(df[col]), None)

    uploaded_at = datetime.utcnow()
    records = []
    for _, row in df.iterrows():
        records.append(SalesRecord(
            id                = uuid.uuid4(),
            order_id          = str(row.get("order_id") or ""),
            order_date        = row["order_date"].to_pydatetime(),
            product_name      = str(row["product_name"]),
            category_name     = row.get("category_name"),
            customer_segment  = row.get("customer_segment"),
            market            = row.get("market"),
            order_region      = row.get("order_region"),
            quantity          = int(row["quantity"]),
            sales             = float(row["sales"]),
            profit_ratio      = float(row["profit_ratio"]),
            benefit_per_order = float(row["benefit_per_order"]),
            order_status      = row.get("order_status"),
            shipping_mode     = row.get("shipping_mode"),
            uploaded_at       = uploaded_at,
        ))

    # Bulk insert in chunks of 500
    chunk_size = 500
    for i in range(0, len(records), chunk_size):
        db.bulk_save_objects(records[i:i + chunk_size])
    db.commit()

    date_range = [
        str(df["order_date"].min().date()),
        str(df["order_date"].max().date()),
    ]

    return {
        "rows_inserted": len(records),
        "products":      int(df["product_name"].nunique()),
        "date_range":    date_range,
    }
