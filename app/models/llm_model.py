"""
LLM Model Configuration
=======================

Store available LLM models in database for:
- Dynamic model management (add/remove without code changes)
- Enable/disable models on the fly
- Track usage, costs, and deprecation
- A/B testing different models

ENTERPRISE BENEFITS:
- Admin can enable/disable models via API
- Deprecate models gracefully (set deprecated_at)
- Switch default model without deployment
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime
from app.db.base import Base


class LLMModel(Base):
    """
    Represents an available LLM model (OpenAI, Gemini, etc.)
    """
    __tablename__ = "llm_models"

    id = Column(Integer, primary_key=True, index=True)
    
    # Model identification
    name = Column(String(100), unique=True, nullable=False, index=True)  # "gpt-4", "gemini-flash-latest"
    display_name = Column(String(200), nullable=False)  # "GPT-4 (Most Powerful)"
    provider = Column(String(50), nullable=False, index=True)  # "openai", "gemini"
    description = Column(String(500), nullable=True)
    
    # Model capabilities
    max_tokens = Column(Integer, default=4096)
    
    # Pricing (per 1k tokens)
    input_cost_per_1k = Column(Float, default=0.0)
    output_cost_per_1k = Column(Float, default=0.0)
    
    # Status management
    is_available = Column(Boolean, default=True, index=True)
    is_default = Column(Boolean, default=False)  # Fallback model if user doesn't specify
    deprecated_at = Column(DateTime, nullable=True)  # Mark when model will be deprecated
    
    # Audit
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<LLMModel(name={self.name}, provider={self.provider})>"
