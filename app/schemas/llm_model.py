"""
LLM Model Schemas
=================

Pydantic schemas for LLM model validation and serialization.
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class LLMModelBase(BaseModel):
    """Base schema for LLM model."""
    name: str
    display_name: str
    provider: str  # "openai", "gemini"
    description: Optional[str] = None
    max_tokens: int = Field(default=4096, ge=1)
    input_cost_per_1k: float = Field(default=0.0, ge=0)
    output_cost_per_1k: float = Field(default=0.0, ge=0)
    is_available: bool = True
    is_default: bool = False
    deprecated_at: Optional[datetime] = None


class LLMModelCreate(LLMModelBase):
    """Schema for creating a new LLM model."""
    pass


class LLMModelUpdate(BaseModel):
    """Schema for updating an LLM model."""
    display_name: Optional[str] = None
    description: Optional[str] = None
    max_tokens: Optional[int] = None
    is_available: Optional[bool] = None
    is_default: Optional[bool] = None
    deprecated_at: Optional[datetime] = None


class LLMModelResponse(LLMModelBase):
    """Schema for LLM model response."""
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
