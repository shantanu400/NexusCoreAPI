"""
AI Service
===========

Business logic for AI/LLM features.

FLOW:
1. Create DB record (status: pending)
2. Call LLM
3. If success → update record (status: completed)
4. If failure → update record (status: failed)
5. Return result

WHY CREATE RECORD FIRST?
- Even if LLM fails, we have a record of the attempt
- Useful for debugging and retry logic
- Cost tracking even for failed requests
"""

import logging
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.llm_client import LLMClient
from app.models.ai_request import AIRequest
from app.schemas.ai import AIPromptRequest

logger = logging.getLogger(__name__)


class AIService:

    def __init__(self, db: AsyncSession):
        self.db = db
        self.llm = LLMClient()

    async def generate_response(
        self,
        user_id: int,
        request: AIPromptRequest,
    ) -> AIRequest:
        """Generate AI response and store in database."""

        # Step 1: Create record (pending)
        ai_record = AIRequest(
            user_id=user_id,
            prompt=request.prompt,
            model_used=request.model or self.llm.default_model,
            status="pending",
        )
        self.db.add(ai_record)
        await self.db.commit()
        await self.db.refresh(ai_record)

        # Step 2: Call LLM
        try:
            result = await self.llm.chat_completion(
                prompt=request.prompt,
                model=request.model,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
            )

            # Step 3: Update record (completed)
            ai_record.response = result["content"]
            ai_record.tokens_used = result.get("tokens_used")
            ai_record.cost = result.get("cost")
            ai_record.status = "completed"

            await self.db.commit()
            await self.db.refresh(ai_record)

            logger.info(
                f"AI response generated: user={user_id}, "
                f"tokens={ai_record.tokens_used}"
            )

        except Exception as e:
            # Step 4: Update record (failed)
            ai_record.status = "failed"
            await self.db.commit()

            logger.error(
                f"AI generation failed: user={user_id}, error={str(e)}"
            )
            raise

        return ai_record