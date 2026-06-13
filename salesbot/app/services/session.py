"""Chat session management for SalesBot."""

from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models import ChatSession, ChatMessage

HISTORY_LIMIT = 6
SESSION_TTL_HOURS = 24


def get_or_create_session(session_id: str | None, bot: str, db: Session) -> str:
    if session_id:
        session = db.query(ChatSession).filter_by(id=session_id, bot=bot).first()
        if session:
            return str(session.id)
    new_session = ChatSession(bot=bot)
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    return str(new_session.id)


def load_history(session_id: str, db: Session, limit: int = HISTORY_LIMIT) -> list[dict]:
    session = db.query(ChatSession).filter_by(id=session_id).first()
    if not session:
        return []
    cutoff = datetime.utcnow() - timedelta(hours=SESSION_TTL_HOURS)
    if session.last_active < cutoff:
        return []
    rows = (
        db.query(ChatMessage)
        .filter_by(session_id=session_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(limit)
        .all()
    )
    return [{"role": m.role, "content": m.content, "intent": m.intent} for m in reversed(rows)]


def get_last_intent(session_id: str, db: Session) -> str | None:
    row = (
        db.query(ChatMessage)
        .filter_by(session_id=session_id, role="assistant")
        .order_by(ChatMessage.created_at.desc())
        .first()
    )
    return row.intent if row else None


def save_turn(session_id: str, user_query: str, assistant_response: str, intent: str, db: Session) -> None:
    db.add(ChatMessage(session_id=session_id, role="user", content=user_query))
    db.add(ChatMessage(session_id=session_id, role="assistant", content=assistant_response, intent=intent))
    db.query(ChatSession).filter_by(id=session_id).update({"last_active": datetime.utcnow()})
    db.commit()
