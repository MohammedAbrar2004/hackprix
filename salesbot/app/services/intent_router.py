"""Semantic intent router for SalesBot using sentence-transformers."""

import numpy as np

CONFIDENCE_THRESHOLD = 0.28

_INTENT_DESCRIPTIONS: dict[str, str] = {
    "SALES_SUMMARY":        "Sales summary total revenue overview how much did we sell overall performance income total sales",
    "TOP_PRODUCTS_REVENUE": "Top products best selling highest revenue most profitable product made most money which product earns most",
    "TOP_PRODUCTS_VOLUME":  "Most sold highest volume most units sold fastest moving popular products quantity sold",
    "REVENUE_TREND":        "Revenue trend sales over time monthly sales growth decline how is revenue changing trending",
    "TOP_CUSTOMERS":        "Top customers best buyers highest spending biggest spenders customer segment who buys most corporate consumer",
    "SALES_VELOCITY":       "Sales velocity fast moving slow moving dead stock which products are not selling sell rate stagnant",
    "SEASONAL_PATTERNS":    "Seasonal patterns best quarter peak season quarterly sales seasonality which time of year month",
    "STRATEGY_SUGGESTIONS": "Strategy suggestions what to promote recommendations marketing advice which products to push focus discount",
}

_model = None
_intent_names: list[str] = []
_intent_embeddings = None


def _get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def _build_index():
    global _intent_names, _intent_embeddings
    model = _get_model()
    _intent_names = list(_INTENT_DESCRIPTIONS.keys())
    embs = model.encode(list(_INTENT_DESCRIPTIONS.values()), normalize_embeddings=True)
    _intent_embeddings = np.array(embs)


def route(query: str) -> tuple[str, float]:
    global _intent_embeddings
    if _intent_embeddings is None:
        _build_index()
    model = _get_model()
    q_emb = model.encode([query], normalize_embeddings=True)[0]
    scores = _intent_embeddings @ q_emb
    best_idx   = int(np.argmax(scores))
    best_score = float(scores[best_idx])
    if best_score < CONFIDENCE_THRESHOLD:
        return "UNKNOWN", best_score
    return _intent_names[best_idx], best_score
