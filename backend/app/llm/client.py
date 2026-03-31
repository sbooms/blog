import asyncio
import time

import structlog
from google import generativeai as genai

from app.common.exceptions import ExternalServiceError
from app.config import settings

logger = structlog.get_logger(__name__)

INPUT_PRICE_PER_TOKEN = 0.15 / 1_000_000
OUTPUT_PRICE_PER_TOKEN = 0.60 / 1_000_000


class GeminiClient:
    def __init__(self):
        self._model = None

    def _ensure_model(self):
        if self._model is None:
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self._model = genai.GenerativeModel(
                model_name="gemini-2.5-flash",
                generation_config=genai.GenerationConfig(
                    temperature=0.7,
                    max_output_tokens=4096,
                ),
            )

    async def generate(self, prompt: str, prompt_name: str = "unknown") -> tuple[str, dict]:
        self._ensure_model()
        last_error = None
        retry_count = 0

        for attempt in range(2):
            start = time.monotonic()
            try:
                response = await asyncio.to_thread(self._model.generate_content, prompt)
                duration_ms = int((time.monotonic() - start) * 1000)

                text = response.text or ""
                usage = getattr(response, "usage_metadata", None)
                input_tokens = getattr(usage, "prompt_token_count", 0) if usage else 0
                output_tokens = getattr(usage, "candidates_token_count", 0) if usage else 0
                total_tokens = input_tokens + output_tokens
                cost = (input_tokens * INPUT_PRICE_PER_TOKEN) + (output_tokens * OUTPUT_PRICE_PER_TOKEN)

                metadata = {
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "total_tokens": total_tokens,
                    "estimated_cost_usd": round(cost, 6),
                    "duration_ms": duration_ms,
                    "retry_count": retry_count,
                }

                await logger.ainfo(
                    "llm_api_call",
                    prompt_name=prompt_name,
                    success=True,
                    **metadata,
                )
                return text, metadata

            except Exception as e:
                duration_ms = int((time.monotonic() - start) * 1000)
                last_error = e
                error_str = str(e)

                if attempt == 0 and ("429" in error_str or "5" == error_str[:1]):
                    delay = 5 if "429" in error_str else 2
                    retry_count = 1
                    await logger.awarning("llm_retry", prompt_name=prompt_name, error=error_str, delay=delay)
                    await asyncio.sleep(delay)
                    continue

                await logger.aerror("llm_api_call", prompt_name=prompt_name, success=False, error=error_str, duration_ms=duration_ms)
                break

        raise ExternalServiceError(f"LLM API error: {last_error}", code="EXT_003")


gemini_client = GeminiClient()
