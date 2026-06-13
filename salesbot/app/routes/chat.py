from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.session import get_or_create_session, get_last_intent, save_turn
from app.services import intent_router as ir
from app.services.nlp import parse_query
from app.services import chat_queries as cq
from app.services import response_templates as rt

router = APIRouter(tags=["chat"])

_INTENT_KEYWORDS: list[tuple[str, list[str]]] = [
    ("SALES_SUMMARY",        ["sales summary", "revenue overview", "total revenue", "how much did we sell", "overall sales", "total sales", "sales overview"]),
    ("TOP_PRODUCTS_REVENUE", ["top products", "best selling", "highest revenue", "most profitable", "most money", "which product made", "earn most"]),
    ("TOP_PRODUCTS_VOLUME",  ["most sold", "highest volume", "most units", "popular products", "units sold"]),
    ("REVENUE_TREND",        ["revenue trend", "sales trend", "monthly sales", "sales over time", "sales growth", "revenue growing", "trend"]),
    ("TOP_CUSTOMERS",        ["top customers", "customer segment", "biggest buyers", "highest spending", "who spends most", "which segment"]),
    ("SALES_VELOCITY",       ["sales velocity", "slow moving", "fast moving", "dead stock", "not selling", "velocity"]),
    ("SEASONAL_PATTERNS",    ["seasonal", "best quarter", "peak season", "quarterly sales", "seasonality", "which quarter"]),
    ("STRATEGY_SUGGESTIONS", ["strategy", "what to promote", "recommendations", "marketing advice", "what should we focus", "which products to push", "promote"]),
]


def _detect_intent(query: str, last_intent: str | None, parsed=None) -> tuple[str, str | None]:
    if parsed is None:
        parsed = parse_query(query)

    if last_intent and parsed.is_followup:
        date_filter = parsed.dates[0] if parsed.dates else None
        return last_intent, date_filter

    try:
        intent, confidence = ir.route(query)
        date_filter = parsed.dates[0] if parsed.dates else None
        if intent != "UNKNOWN":
            return intent, date_filter
    except Exception:
        pass

    q = query.lower()
    date_filter = parsed.dates[0] if parsed.dates else None
    for intent, phrases in _INTENT_KEYWORDS:
        if any(phrase in q for phrase in phrases):
            return intent, date_filter

    return "UNKNOWN", date_filter


def _route_and_fetch(query: str, db: Session, last_intent: str | None) -> tuple[str, dict]:
    parsed = parse_query(query)
    intent, date_filter = _detect_intent(query, last_intent, parsed)

    if intent == "SALES_SUMMARY":        return intent, cq.query_sales_summary(db, date_filter)
    if intent == "TOP_PRODUCTS_REVENUE": return intent, cq.query_top_products_by_revenue(db, date_filter)
    if intent == "TOP_PRODUCTS_VOLUME":  return intent, cq.query_top_products_by_volume(db, date_filter)
    if intent == "REVENUE_TREND":        return intent, cq.query_revenue_trend(db)
    if intent == "TOP_CUSTOMERS":        return intent, cq.query_top_customers(db, date_filter)
    if intent == "SALES_VELOCITY":       return intent, cq.query_sales_velocity(db)
    if intent == "SEASONAL_PATTERNS":    return intent, cq.query_seasonal_patterns(db)
    if intent == "STRATEGY_SUGGESTIONS": return intent, cq.query_strategy_suggestions(db)
    return "UNKNOWN", {}


def _render(intent: str, data: dict) -> str:
    if intent == "SALES_SUMMARY":        return rt.render_sales_summary(data)
    if intent == "TOP_PRODUCTS_REVENUE": return rt.render_top_products_revenue(data)
    if intent == "TOP_PRODUCTS_VOLUME":  return rt.render_top_products_volume(data)
    if intent == "REVENUE_TREND":        return rt.render_revenue_trend(data)
    if intent == "TOP_CUSTOMERS":        return rt.render_top_customers(data)
    if intent == "SALES_VELOCITY":       return rt.render_sales_velocity(data)
    if intent == "SEASONAL_PATTERNS":    return rt.render_seasonal_patterns(data)
    if intent == "STRATEGY_SUGGESTIONS": return rt.render_strategy_suggestions(data)
    return rt.render_unknown()


@router.post("/chat")
async def chat(request: Request, db: Session = Depends(get_db)):
    query_text    = request.query_params.get("query", "")
    session_id_in = None

    if "application/json" in request.headers.get("content-type", ""):
        try:
            body          = await request.json()
            query_text    = body.get("query", query_text)
            session_id_in = body.get("session_id")
        except Exception:
            pass

    if not query_text.strip():
        return {"response": "Please provide a query.", "session_id": None}

    session_id  = get_or_create_session(session_id_in, "salesbot", db)
    last_intent = get_last_intent(session_id, db)
    intent, data = _route_and_fetch(query_text, db, last_intent)
    response     = _render(intent, data)
    save_turn(session_id, query_text, response, intent, db)

    return {"response": response, "session_id": session_id}
