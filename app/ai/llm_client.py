"""
LLM (Large Language Model) Client
====================================

WHAT THIS DOES:
  Connects to OpenAI OR Google Gemini API
  to generate AI responses.

  Switch provider via .env:
    LLM_PROVIDER=openai   → uses OpenAI (gpt-3.5-turbo, gpt-4, etc.)
    LLM_PROVIDER=gemini   → uses Google Gemini (gemini-flash-latest, etc.)

INDUSTRY PRACTICES:
  1. ALWAYS set timeout on API calls
  2. Handle rate limits from provider
  3. Track token usage (Tokens = money)
  4. Store request/response history
  5. Use retry for transient failures
"""

import logging
from typing import Optional

import openai
from google import genai
from google.genai import types as genai_types

from app.core.config import get_settings
from app.core.exceptions import ExternalServiceException

settings = get_settings()
logger = logging.getLogger(__name__)


class LLMClient:
    """
    Unified LLM client supporting OpenAI and Google Gemini.

    Provider is selected via LLM_PROVIDER in .env:
      LLM_PROVIDER=openai  → OpenAI API
      LLM_PROVIDER=gemini  → Google Gemini API (default: gemini-flash-latest)
    """

    def __init__(self, provider: str = None):
        # If no provider specified, use from settings (backward compatible)
        self.provider = (provider or get_settings().llm_provider).lower()

        if self.provider == "gemini":
            # New google-genai SDK - supports native async
            # Using v1beta API (default) with latest gemini-2.5-flash model
            self.gemini_client = genai.Client(api_key=settings.gemini_api_key)
            self.default_model = settings.gemini_model
            logger.info(f"LLM provider: Gemini | model: {self.default_model}")
        elif self.provider == "openai":
            self.openai_client = openai.AsyncOpenAI(
                api_key=settings.openai_api_key,
                timeout=30.0,
            )
            self.default_model = settings.llm_model
            logger.info(f"LLM provider: OpenAI | model: {self.default_model}")
        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")

    async def chat_completion(
        self,
        prompt: str,
        model: Optional[str] = None,
        max_tokens: int = 1000,
        temperature: float = 0.7,
        system_prompt: str = "You are a helpful assistant.",
    ) -> dict:
        """
        Send prompt to LLM and get response.
        Automatically routes to OpenAI or Gemini based on LLM_PROVIDER.

        RETURNS:
          {
            "content": "AI response text",
            "tokens_used": 150,
            "cost": 0.0023
          }
        """
        model = model or self.default_model

        logger.info(
            f"LLM request: provider={self.provider}, model={model}, "
            f"prompt_length={len(prompt)}, max_tokens={max_tokens}"
        )

        if self.provider == "gemini":
            return await self._gemini_completion(
                prompt=prompt,
                model=model,
                max_tokens=max_tokens,
                temperature=temperature,
                system_prompt=system_prompt,
            )
        else:
            return await self._openai_completion(
                prompt=prompt,
                model=model,
                max_tokens=max_tokens,
                temperature=temperature,
                system_prompt=system_prompt,
            )

    # ─────────────────────────────────────────
    # OpenAI Implementation
    # ─────────────────────────────────────────

    async def _openai_completion(
        self,
        prompt: str,
        model: str,
        max_tokens: int,
        temperature: float,
        system_prompt: str,
    ) -> dict:
        try:
            response = await self.openai_client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=max_tokens,
                temperature=temperature,
            )

            content = response.choices[0].message.content
            tokens_used = response.usage.total_tokens
            cost = self._estimate_cost(model, tokens_used)

            logger.info(f"OpenAI response: tokens={tokens_used}, cost=${cost:.4f}")
            return {"content": content, "tokens_used": tokens_used, "cost": cost}

        except openai.RateLimitError:
            logger.warning("OpenAI rate limit exceeded")
            raise ExternalServiceException(
                service="OpenAI",
                detail="Rate limit exceeded. Try again later.",
            )
        except openai.APITimeoutError:
            logger.error("OpenAI request timed out")
            raise ExternalServiceException(service="OpenAI", detail="Request timed out.")
        except openai.APIConnectionError:
            logger.error("Cannot connect to OpenAI")
            raise ExternalServiceException(service="OpenAI", detail="Connection failed.")
        except Exception as e:
            logger.error(f"OpenAI unexpected error: {str(e)}")
            raise ExternalServiceException(service="OpenAI", detail="Unexpected error.")

    # ─────────────────────────────────────────
    # Google Gemini Implementation
    # ─────────────────────────────────────────

    async def _gemini_completion(
        self,
        prompt: str,
        model: str,
        max_tokens: int,
        temperature: float,
        system_prompt: str,
    ) -> dict:
        try:
            # Enhance system prompt to guide complete responses
            enhanced_system_prompt = f"""{system_prompt} IMPORTANT: Provide complete, coherent answers. Conclude your thoughts properly with complete sentences. Never cut off mid-thought."""
            
            # Native async call with new google-genai SDK
            response = await self.gemini_client.aio.models.generate_content(
                model=model,
                contents=prompt,
                config=genai_types.GenerateContentConfig(
                    system_instruction=enhanced_system_prompt,
                    max_output_tokens=max_tokens,
                    temperature=temperature,
                ),
            )

            content = response.text
            tokens_used = getattr(response.usage_metadata, "total_token_count", 0)
            cost = self._estimate_cost(model, tokens_used)

            # Validate response
            if not content or not content.strip():
                logger.warning(
                    f"Gemini returned empty response: model={model}, "
                    f"max_tokens={max_tokens}, tokens_used={tokens_used}"
                )
                raise ExternalServiceException(
                    service="Gemini",
                    detail="Model returned empty response. Try increasing max_tokens (minimum 50) or retry.",
                )

            logger.info(f"Gemini response: tokens={tokens_used}, cost=${cost:.4f}")
            return {"content": content, "tokens_used": tokens_used, "cost": cost}

        except Exception as e:
            error_str = str(e)
            # Log full traceback for debugging
            logger.exception(f"🔴 Gemini API error: {error_str}")
            if "429" in error_str or "quota" in error_str.lower() or "RESOURCE_EXHAUSTED" in error_str:
                logger.warning(f"Gemini rate limit/quota exceeded: {error_str}")
                raise ExternalServiceException(
                    service="Gemini",
                    detail="Rate limit exceeded. Please try again later.",
                )
            elif "503" in error_str or "UNAVAILABLE" in error_str:
                logger.warning(f"Gemini service unavailable: {error_str}")
                raise ExternalServiceException(
                    service="Gemini",
                    detail="Service temporarily unavailable. Please try again later.",
                )
            elif "API_KEY_INVALID" in error_str or ("invalid" in error_str.lower() and "key" in error_str.lower()):
                logger.error(f"Gemini invalid API key: {error_str}")
                raise ExternalServiceException(service="Gemini", detail="Invalid API key.")
            else:
                logger.error(f"Gemini unexpected error: {error_str}")
                raise ExternalServiceException(service="Gemini", detail="Unexpected error.")

    # ─────────────────────────────────────────
    # Cost Estimation
    # ─────────────────────────────────────────

    def _estimate_cost(self, model: str, tokens: int) -> float:
        """Rough cost estimation per 10k tokens."""
        rates_per_10k_tokens = {
            # OpenAI
            "gpt-4": 0.03,
            "gpt-4-turbo": 0.01,
            "gpt-3.5-turbo": 0.0015,
            # Google Gemini
            "gemini-flash-latest": 0.001,
            "gemini-1.5-flash": 0.000075,
            "gemini-1.5-pro": 0.0035,
            "gemini-pro": 0.0005,
        }
        rate = rates_per_10k_tokens.get(model, 0.001)
        return (tokens / 10000) * rate
