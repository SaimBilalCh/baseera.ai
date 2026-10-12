"""Shared async Groq LLM client for the fact verification pipeline.

Wraps the OpenAI-compatible Groq API (``https://api.groq.com/openai/v1``) so a
single, fast, free LLM provider is used everywhere. All calls use JSON Object
Mode (``response_format={"type": "json_object"}``) with a zero temperature so
results are deterministic; the model name is configured via ``GROQ_MODEL``.
"""
import json
from typing import Any, Dict, Optional

from openai import AsyncOpenAI

from app.core.config import settings


class LLMError(Exception):
    """Raised when the Groq API call fails (after bounded retries)."""
    def __init__(self, message: str, *, code: str = "llm_failed", status: Optional[int] = None):
        super().__init__(message)
        self.code = code
        self.status = status


# Lazily-created, shared OpenAI-compatible client. Creating one client per call
# adds connection-setup overhead; reusing one keeps connections warm.
_client: Optional[AsyncOpenAI] = None


async def get_client() -> AsyncOpenAI:
    """Return a lazily-created, shared Groq client (process-wide)."""
    global _client
    if _client is None:
        api_key = settings.GROQ_API_KEY.strip()
        if not api_key:
            raise LLMError("GROQ_API_KEY is not configured", code="missing_api_key")
        _client = AsyncOpenAI(
            api_key=api_key,
            base_url="https://api.groq.com/openai/v1",
            timeout=settings.FACT_CHECK_REQUEST_TIMEOUT,
            max_retries=2,
        )
    return _client


async def generate_json(
    prompt: str,
    response_schema: Dict[str, Any],
    *,
    system_prompt: Optional[str] = None,
    model: Optional[str] = None,
    temperature: float = 0.0,
    timeout_seconds: Optional[float] = None,
) -> Dict[str, Any]:
    """Call the Groq model in JSON Object Mode and return the parsed dict.

    Args:
        prompt: The full instructions + content. Must instruct the model to
            return JSON (all our callers already do).
        response_schema: A JSON-schema dict describing the expected object.
            Groq's plain JSON mode does not enforce it, but it is retained for
            documentation and for defensive post-processing by callers.
        model: Override ``settings.GROQ_MODEL`` for this call.
        temperature: Sampling temperature (default 0.0 for determinism).

    Raises :class:`LLMError` on invalid config or failure after retries.
    """
    client = await get_client()
    model_name = model or settings.GROQ_MODEL.strip()
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    last_error: Optional[Exception] = None
    for attempt in range(3):
        try:
            resp = await client.chat.completions.create(
                model=model_name,
                messages=messages,
                temperature=temperature,
                response_format={"type": "json_object"},
                max_tokens=settings.GROQ_MAX_OUTPUT_TOKENS,
                timeout=timeout_seconds,
            )
            content = (resp.choices[0].message.content or "").strip()
            if not content:
                raise LLMError("Groq returned an empty response", code="empty_response")
            parsed = _coerce_json(content)
            if not isinstance(parsed, dict):
                raise LLMError("Groq did not return a JSON object", code="invalid_json")
            return parsed
        except LLMError:
            raise
        except Exception as e:
            status = int(getattr(e, "status_code", None) or 0) or None
            retriable = status in (429, 500, 502, 503, 504) or status is None
            last_error = e
            if retriable and attempt < 2:
                await _backoff(attempt)
                continue
            raise LLMError(
                f"Groq API call failed: {e}", code="llm_failed", status=status
            ) from e

    raise LLMError(f"Groq API call failed: {last_error}", code="llm_failed")


def _coerce_json(text: str) -> Any:
    """Parse JSON from a model response, tolerating markdown fences/whitespace."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        first_nl = cleaned.find("\n")
        if first_nl != -1:
            cleaned = cleaned[first_nl + 1:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
    try:
        return json.loads(cleaned)
    except (json.JSONDecodeError, TypeError):
        raise LLMError("Groq returned malformed JSON", code="invalid_json")


async def _backoff(attempt: int) -> None:
    import asyncio
    await asyncio.sleep(2 ** attempt)
