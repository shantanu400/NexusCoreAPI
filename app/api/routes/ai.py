"""
AI Routes
==========
Endpoint: NexusCoreAPI - AI/LLM Chat and Model Management

ENDPOINTS:
  POST /ai/chat    → send prompt, get AI response (uses NexusCoreAPI LLM Service)
  GET  /ai/models  → list all available models from database (dynamic provider selection)
"""

import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.ai import AIPromptRequest, AIResponse, AvailableModelsResponse, ModelInfo
from app.services.ai_service import AIService
from app.repositories.llm_model_repository import LLMModelRepository
from app.core.exceptions import AppException

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ai", tags=["AI"])


@router.get("/models", response_model=AvailableModelsResponse)
async def get_available_models(db: AsyncSession = Depends(get_db)):
    """
    Get all available AI models from the database.
    Only returns models where is_available=True.
    """
    try:
        repo = LLMModelRepository(db)
        db_models = await repo.get_all()
        default_model = await repo.get_default()

        models = [
            ModelInfo(
                name=m.name,
                display_name=m.display_name,
                provider=m.provider,
                description=m.description or "",
                max_tokens=m.max_tokens,
                input_cost_per_1k=m.input_cost_per_1k,
                output_cost_per_1k=m.output_cost_per_1k,
                is_available=m.is_available,
            )
            for m in db_models
        ]

        current_model = default_model.name if default_model else (models[0].name if models else "")
        current_provider = default_model.provider if default_model else (models[0].provider if models else "")

        logger.info(f"Returning {len(models)} available models from database")

        return AvailableModelsResponse(
            current_provider=current_provider,
            current_model=current_model,
            models=models,
        )
    except Exception as e:
        logger.exception(f"Error fetching available models: {e}")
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
        logger.exception(f"AI endpoint error: {e}")
        raise HTTPException(status_code=500, detail="AI service unavailable")