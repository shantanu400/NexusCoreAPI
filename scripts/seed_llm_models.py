#!/usr/bin/env python3
"""
Seed LLM Models into Database
==============================

WHY THIS SCRIPT?
  - Populates DB with available LLM models on first deploy.
  - Safe to re-run: skips already existing models.
  - One-time setup, not triggered on every app start.

WHERE TO KEEP SEED SCRIPTS?
  - scripts/ is the industry standard for one-off operational scripts.
  - alembic/ is for schema migrations.
  - tests/ is for test code.
  - app/ is only for application code.

RUN AFTER MIGRATIONS:
    cd /path/to/project
    python scripts/seed_llm_models.py
"""

import asyncio
import sys
from pathlib import Path
from sqlalchemy import select

# Add project root to path so app imports work
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.db.session import AsyncSessionLocal
from app.models.llm_model import LLMModel


# ─────────────────────────────────────────
# Model Definitions (single source of truth)
# ─────────────────────────────────────────
# Add/remove models here → re-run script → DB updated.
# No code change elsewhere needed.

MODELS_TO_SEED = [
    # ── OpenAI ──────────────────────────
    dict(name="gpt-4",         display_name="GPT-4 (Most Powerful)",      provider="openai", description="Most capable, best for complex reasoning", max_tokens=8192,   input_cost_per_1k=0.03,   output_cost_per_1k=0.06,   is_available=True,  is_default=False),
    dict(name="gpt-4-turbo",   display_name="GPT-4 Turbo",                provider="openai", description="Faster GPT-4 with larger context window",  max_tokens=128000, input_cost_per_1k=0.01,   output_cost_per_1k=0.03,   is_available=True,  is_default=False),
    dict(name="gpt-3.5-turbo", display_name="GPT-3.5 Turbo (Fast)",       provider="openai", description="Fast and affordable for most tasks",        max_tokens=4096,   input_cost_per_1k=0.0005, output_cost_per_1k=0.0015, is_available=True,  is_default=False),

    # ── Gemini ──────────────────────────
    dict(name="gemini-2.5-pro",      display_name="Gemini 2.5 Pro (Most Advanced)", provider="gemini", description="Latest and most capable Gemini model",           max_tokens=1000000, input_cost_per_1k=1.25,  output_cost_per_1k=5.0, is_available=True,  is_default=False),
    dict(name="gemini-2.5-flash",    display_name="Gemini 2.5 Flash (Balanced)",    provider="gemini", description="Fast, good balance of quality and speed",         max_tokens=1000000, input_cost_per_1k=0.075, output_cost_per_1k=0.3, is_available=True,  is_default=False),
    dict(name="gemini-flash-latest", display_name="Gemini Flash (Latest)",          provider="gemini", description="Always latest version, recommended for production",max_tokens=1000000, input_cost_per_1k=0.075, output_cost_per_1k=0.3, is_available=True,  is_default=True),
    dict(name="gemini-2.0-flash",    display_name="Gemini 2.0 Flash (Stable)",      provider="gemini", description="Previous generation, proven stable",              max_tokens=1000000, input_cost_per_1k=0.075, output_cost_per_1k=0.3, is_available=True,  is_default=False),
]


async def seed_models():
    """Seed database with LLM models. Safe to re-run."""
    async with AsyncSessionLocal() as db:
        try:
            print("🌱 Seeding LLM models into database...")

            for model_data in MODELS_TO_SEED:
                # Check if model already exists
                result = await db.execute(
                    select(LLMModel).where(LLMModel.name == model_data["name"])
                )
                if result.scalar_one_or_none():
                    print(f"  ⏭️  {model_data['name']} already exists, skipping...")
                    continue

                db.add(LLMModel(**model_data))
                print(f"  ✅ Added: {model_data['name']} ({model_data['provider']})")

            await db.commit()
            print("\n✨ Seeding complete!")

        except Exception as e:
            await db.rollback()
            print(f"\n❌ Error: {e}")
            raise


if __name__ == "__main__":
    asyncio.run(seed_models())
