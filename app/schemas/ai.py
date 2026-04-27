"""
AI Schemas
===========

Request/response contracts for AI endpoints.
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class AIPromptRequest(BaseModel):
    """What client sends to chat with AI."""
    prompt: str = Field(min_length=1, max_length=5000)
    model: Optional[str] = None
    max_tokens: Optional[int] = Field(default=1000, ge=50, le=4000, description="Tokens limit (50-4000). Default 1000 for complete responses")
    temperature: Optional[float] = Field(default=0.7, ge=0.0, le=2.0)


class AIResponse(BaseModel):
    """What API returns after AI generates response."""
    id: int
    prompt: str
    response: Optional[str]
    model_used: str
    tokens_used: Optional[int]
    cost: Optional[float]
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class ModelInfo(BaseModel):
    """Information about a single LLM model."""
    name: str = Field(description="Model identifier (e.g., gpt-4, gemini-flash-latest)")
    display_name: str = Field(description="Human-readable name")
    provider: str = Field(description="Provider: openai or gemini")
    description: str = Field(description="Brief description of the model")
    max_tokens: int = Field(description="Maximum tokens supported")
    input_cost_per_1k: float = Field(description="Cost per 1k input tokens in USD")
    output_cost_per_1k: float = Field(description="Cost per 1k output tokens in USD")
    is_available: bool = Field(default=True, description="Whether model is available for use")


class AvailableModelsResponse(BaseModel):
    """Response containing all available models."""
    current_provider: str = Field(description="Currently active LLM provider")
    current_model: str = Field(description="Currently selected default model")
    models: List[ModelInfo] = Field(description="List of all available models")
    
    class Config:
        schema_extra = {
            "example": {
                "current_provider": "gemini",
                "current_model": "gemini-flash-latest",
                "models": [
                    {
                        "name": "gemini-flash-latest",
                        "display_name": "Gemini Flash (Latest)",
                        "provider": "gemini",
                        "description": "Fast and efficient for general tasks",
                        "max_tokens": 1000000,
                        "input_cost_per_1k": 0.075,
                        "output_cost_per_1k": 0.3,
                        "is_available": True
                    }
                ]
            }
        }