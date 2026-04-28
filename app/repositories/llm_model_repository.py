"""
LLM Model Repository
====================

Data access layer for LLM models.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.llm_model import LLMModel


class LLMModelRepository:
    """Repository for LLM model data access."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_all(self) -> list[LLMModel]:
        """Get all available models."""
        result = await self.db.execute(
            select(LLMModel).where(LLMModel.is_available == True)
        )
        return result.scalars().all()

    async def get_by_name(self, name: str) -> LLMModel:
        """Get model by name."""
        result = await self.db.execute(
            select(LLMModel).where(LLMModel.name == name)
        )
        return result.scalar_one_or_none()

    async def get_by_provider(self, provider: str) -> list[LLMModel]:
        """Get all models from a specific provider."""
        result = await self.db.execute(
            select(LLMModel).where(
                (LLMModel.provider == provider) & 
                (LLMModel.is_available == True)
            )
        )
        return result.scalars().all()

    async def get_default(self) -> LLMModel:
        """Get default model (fallback if user doesn't specify)."""
        result = await self.db.execute(
            select(LLMModel).where(
                (LLMModel.is_default == True) & 
                (LLMModel.is_available == True)
            )
        )
        return result.scalar_one_or_none()

    async def get_by_id(self, model_id: int) -> LLMModel:
        """Get model by ID."""
        return await self.db.get(LLMModel, model_id)

    async def create(self, model: LLMModel) -> LLMModel:
        """Create new model."""
        self.db.add(model)
        await self.db.commit()
        await self.db.refresh(model)
        return model

    async def update(self, model_id: int, data: dict) -> LLMModel:
        """Update model."""
        model = await self.get_by_id(model_id)
        if not model:
            return None
        
        for key, value in data.items():
            if value is not None:
                setattr(model, key, value)
        
        await self.db.commit()
        await self.db.refresh(model)
        return model

    async def delete(self, model_id: int) -> bool:
        """Delete model."""
        model = await self.get_by_id(model_id)
        if not model:
            return False
        
        await self.db.delete(model)
        await self.db.commit()
        return True
