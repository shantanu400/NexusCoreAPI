"""
AI Service
===========
Service: NexusCoreAPI - Handles LLM Integration and AI Requests

Business logic for AI/LLM features.

FLOW:
1. Get model info from database (includes provider)
2. Create DB record (status: pending)
3. Call LLM with correct provider (dynamic)
4. If success → update record (status: completed)
5. If failure → update record (status: failed)
6. Return result

WHY DYNAMIC PROVIDER SELECTION?
- User can select any model (OpenAI, Gemini, etc.)
- System automatically uses correct provider for that model
- No hardcoded provider restrictions
- Enterprise-friendly: easy to add new providers/models
"""

import logging
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.llm_client import LLMClient
from app.models.ai_request import AIRequest
from app.schemas.ai import AIPromptRequest
from app.core.exceptions import ValidationException, NotFoundException
from app.repositories.llm_model_repository import LLMModelRepository
from app.core.config import get_settings

logger = logging.getLogger(__name__)


class AIService:

    def __init__(self, db: AsyncSession):
        self.db = db
        self.model_repo = LLMModelRepository(db)
        self.settings = get_settings()

    async def generate_response(
        self,
        user_id: int,
        request: AIPromptRequest,
    ) -> AIRequest:
        """Generate AI response and store in database."""

        # ✅ VALIDATE: Get model from database (includes provider)
        if request.model:
            db_model = await self.model_repo.get_by_name(request.model)
            if not db_model:
                logger.warning(f"Model not found in database: {request.model}")
                raise ValidationException(f"Model '{request.model}' not available")
            
            if not db_model.is_available:
                logger.warning(f"Model is disabled: {request.model}")
                raise ValidationException(f"Model '{request.model}' is currently unavailable")
            
            model_to_use = request.model
            provider = db_model.provider  # ← Dynamic provider from model!
        else:
            # Use default model from database
            db_model = await self.model_repo.get_default()
            if not db_model:
                logger.error("No default model configured in database")
                raise ValidationException("No default model available")
            
            model_to_use = db_model.name
            provider = db_model.provider
        
        logger.info(f"Selected model: {model_to_use} (provider: {provider})")

        # Step 1: Create record (pending)
        ai_record = AIRequest(
            user_id=user_id,
            prompt=request.prompt,
            model_used=model_to_use,
            status="pending",
        )
        self.db.add(ai_record)
        await self.db.commit()
        await self.db.refresh(ai_record)

        # Step 2: Create LLM client with DYNAMIC provider
        # User selects "gpt-4" → automatically use OpenAI
        # User selects "gemini-flash" → automatically use Gemini
        llm = self._get_llm_client_for_provider(provider)

        # Step 3: Call LLM
        try:
            result = await llm.chat_completion(
                prompt=request.prompt,
                model=model_to_use,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
            )

            # Step 4: Update record (completed)
            ai_record.response = result["content"]
            ai_record.tokens_used = result.get("tokens_used")
            ai_record.cost = result.get("cost")
            ai_record.status = "completed"

            await self.db.commit()
            await self.db.refresh(ai_record)

            logger.info(
                f"AI response generated: user={user_id}, model={model_to_use}, "
                f"provider={provider}, tokens={ai_record.tokens_used}"
            )

        except Exception as e:
            # Step 5: Update record (failed)
            ai_record.status = "failed"
            await self.db.commit()

            logger.error(
                f"AI generation failed: user={user_id}, model={model_to_use}, "
                f"provider={provider}, error={str(e)}"
            )
            raise

        return ai_record

    def _get_llm_client_for_provider(self, provider: str) -> LLMClient:
        """
        Get LLM client for specific provider.
        
        ENTERPRISE PATTERN:
        - Supports multiple providers
        - Easy to add new providers
        - Dynamic client creation based on model selection
        """
        # Create temporary settings override for this request
        provider_lower = provider.lower()
        
        # Validate provider
        if provider_lower not in ["openai", "gemini"]:
            logger.error(f"Unsupported provider: {provider}")
            raise ValidationException(f"Provider '{provider}' is not supported")
        
        logger.info(f"Creating LLM client for provider: {provider_lower}")
        
        # LLMClient will be initialized with the correct provider
        # (We rely on LLMClient to read the right API key from settings)
        llm = LLMClient(provider=provider_lower)
        return llm