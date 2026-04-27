"""
AI Request Model
=================

Stores every AI/LLM interaction.

WHY STORE AI HISTORY?
1. Audit trail → who asked what
2. Cost tracking → how much are we spending
3. Usage analytics → which features are popular
4. Debugging → why did AI give wrong answer
5. Fine-tuning → use history to improve prompts
6. Compliance → some industries require logging
"""

from sqlalchemy import (
    Column, Integer, String, Text, Float,
    ForeignKey, DateTime,
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.db.base import Base


class AIRequest(Base):
    __tablename__ = "ai_requests"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,  # fast lookup by user
    )
    prompt = Column(Text, nullable=False)
    response = Column(Text, nullable=True)  # null if failed
    model_used = Column(String(50), nullable=False)
    tokens_used = Column(Integer, nullable=True)
    cost = Column(Float, nullable=True)
    status = Column(
        String(20),
        default="pending",
        # pending → completed → failed
    )
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    # Relationship
    user = relationship("User", backref="ai_requests")