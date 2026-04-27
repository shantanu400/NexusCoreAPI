"""
AI Routes
==========

ENDPOINTS:
  POST /ai/chat → send prompt, get AI response
  GET /ai/models → list all available models
"""

import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.ai import AIPromptRequest, AIResponse, AvailableModelsResponse, ModelInfo
from app.services.ai_service import AIService
from app.core.exceptions import AppException
from app.core.config import get_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ai", tags=["AI"])
settings = get_settings()


# ─────────────────────────────────────────
# Supported Models Configuration
# ─────────────────────────────────────────

OPENAI_MODELS = [
    ModelInfo(
        name="gpt-4",
        display_name="GPT-4 (Most Powerful)",
        provider="openai",
        description="Most capable model, best for complex reasoning and coding",
        max_tokens=8192,
        input_cost_per_1k=0.03,
        output_cost_per_1k=0.06,
        is_available=True,
    ),
    ModelInfo(
        name="gpt-4-turbo",
        display_name="GPT-4 Turbo",
        provider="openai",
        description="Faster GPT-4 with larger context window",
        max_tokens=128000,
        input_cost_per_1k=0.01,
        output_cost_per_1k=0.03,
        is_available=True,
    ),
    ModelInfo(
        name="gpt-3.5-turbo",
        display_name="GPT-3.5 Turbo (Fast & Cheap)",
        provider="openai",
        description="Fast and affordable for most tasks",
        max_tokens=4096,
        input_cost_per_1k=0.0005,
        output_cost_per_1k=0.0015,
        is_available=True,
    ),
]

GEMINI_MODELS = [
    ModelInfo(
        name="gemini-2.5-pro",
        display_name="Gemini 2.5 Pro (Most Advanced)",
        provider="gemini",
        description="Latest and most capable Gemini model",
        max_tokens=1000000,
        input_cost_per_1k=1.25,
        output_cost_per_1k=5.0,
        is_available=True,
    ),
    ModelInfo(
        name="gemini-2.5-flash",
        display_name="Gemini 2.5 Flash (Balanced)",
        provider="gemini",
        description="Fast and efficient, good balance of quality and speed",
        max_tokens=1000000,
        input_cost_per_1k=0.075,
        output_cost_per_1k=0.3,
        is_available=True,
    ),
    ModelInfo(
        name="gemini-flash-latest",
        display_name="Gemini Flash (Latest)",
        provider="gemini",
        description="Always uses the latest version, recommended for production",
        max_tokens=1000000,
        input_cost_per_1k=0.075,
        output_cost_per_1k=0.3,
        is_available=True,
    ),
    ModelInfo(
        name="gemini-2.0-flash",
        display_name="Gemini 2.0 Flash (Stable)",
        provider="gemini",
        description="Previous generation, proven stable",
        max_tokens=1000000,
        input_cost_per_1k=0.075,
        output_cost_per_1k=0.3,
        is_available=True,
    ),
]


@router.get("/models", response_model=AvailableModelsResponse)
async def get_available_models():
    """
    Get all available AI models.
    
    Returns:
    - List of all supported models with details
    - Current active provider and model
    - Pricing information for each model
    
    No authentication required.
    """
    try:
        current_provider = settings.llm_provider.lower()
        current_model = (
            settings.gemini_model if current_provider == "gemini"
            else settings.llm_model
        )
        
        # Combine models based on current provider
        # Always show all available models, but current provider first
        if current_provider == "gemini":
            all_models = GEMINI_MODELS + OPENAI_MODELS
        else:
            all_models = OPENAI_MODELS + GEMINI_MODELS
        
        logger.info(f"Returning {len(all_models)} available models")
        
        return AvailableModelsResponse(
            current_provider=current_provider,
            current_model=current_model,
            models=all_models,
        )
    except Exception as e:
        logger.exception(f"Error fetching available models: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch available models")


@router.post("/chat", response_model=AIResponse)
async def chat_with_ai(
    request: AIPromptRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Chat with AI.

    - Must be authenticated
    - Prompt is validated by schema
    - Request/response stored in database
    - Token usage and cost tracked
    """
    try:
        service = AIService(db)
        result = await service.generate_response(
            user_id=current_user.id,
            request=request,
        )
        return result
    except AppException as e:
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        logger.exception(f"🔴 AI endpoint error: {str(e)}")
        raise HTTPException(status_code=500, detail="AI service unavailable")