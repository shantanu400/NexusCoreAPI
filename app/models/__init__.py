"""
Import all models here.

WHY?
Alembic needs to see all models to generate migrations.
If a model is not imported here, Alembic won't detect it.
"""

from app.models.user import User, UserRole
from app.models.ai_request import AIRequest
from app.models.llm_model import LLMModel

__all__ = ["User", "UserRole", "AIRequest", "LLMModel"]