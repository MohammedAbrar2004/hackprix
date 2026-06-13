"""
ORM models for SalesBot.

SalesRecord  — owned by SalesBot; created via create_all() on startup.
ChatSession / ChatMessage — shared tables owned by FinBot; redeclared here
  read-only (no create_all for these).
"""

import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Float, DateTime, Text,
    ForeignKey, Integer, Index,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base


class SalesRecord(Base):
    __tablename__ = "sales_records"

    id                = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id          = Column(String, index=True)
    order_date        = Column(DateTime, index=True)
    product_name      = Column(String, index=True)
    category_name     = Column(String)
    customer_segment  = Column(String)   # Consumer / Corporate / Home Office
    market            = Column(String)
    order_region      = Column(String)
    quantity          = Column(Integer)
    sales             = Column(Float)    # revenue for this line item
    profit_ratio      = Column(Float)
    benefit_per_order = Column(Float)
    order_status      = Column(String)
    shipping_mode     = Column(String)
    uploaded_at       = Column(DateTime, default=datetime.utcnow)


# ── Shared tables (redeclared read-only — SalesBot never calls create_all on these) ──

class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id          = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    bot         = Column(String(20), nullable=False)
    created_at  = Column(DateTime, default=datetime.utcnow)
    last_active = Column(DateTime, default=datetime.utcnow)
    messages    = relationship(
        "ChatMessage", back_populates="session", cascade="all, delete-orphan"
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id         = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(
        UUID(as_uuid=True),
        ForeignKey("chat_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    role       = Column(String(10), nullable=False)
    content    = Column(Text, nullable=False)
    intent     = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)
    session    = relationship("ChatSession", back_populates="messages")
