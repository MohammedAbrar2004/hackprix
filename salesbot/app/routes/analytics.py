from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.chat_queries import (
    query_sales_summary,
    query_top_products_by_revenue,
    query_top_products_by_volume,
    query_revenue_trend,
    query_top_customers,
    query_sales_velocity,
    query_seasonal_patterns,
)

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/kpis")
def get_kpis(date_filter: str = Query(None), db: Session = Depends(get_db)):
    return query_sales_summary(db, date_filter)


@router.get("/revenue-trend")
def get_revenue_trend(db: Session = Depends(get_db)):
    return query_revenue_trend(db)


@router.get("/top-products")
def get_top_products(
    by: str = Query("revenue", description="'revenue' or 'volume'"),
    limit: int = Query(10),
    date_filter: str = Query(None),
    db: Session = Depends(get_db),
):
    if by == "volume":
        return query_top_products_by_volume(db, date_filter, limit)
    return query_top_products_by_revenue(db, date_filter, limit)


@router.get("/top-customers")
def get_top_customers(
    limit: int = Query(5),
    date_filter: str = Query(None),
    db: Session = Depends(get_db),
):
    return query_top_customers(db, date_filter, limit)


@router.get("/velocity")
def get_velocity(db: Session = Depends(get_db)):
    return query_sales_velocity(db)


@router.get("/seasonal")
def get_seasonal(db: Session = Depends(get_db)):
    return query_seasonal_patterns(db)
