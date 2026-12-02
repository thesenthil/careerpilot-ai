"""Unified AI Gateway with Gemini SDK, OpenAI/Ollama adapters, and offline test mock."""

import asyncio
import json
import re
import time
import uuid
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from google import genai
from google.genai import types as genai_types
from google.genai.errors import APIError as GenAIAPIError
from pydantic import BaseModel, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.rate_limiter import AIRateLimiter
from app.ai.schemas import AIGenerationResult, AITier, AIUsageMetrics
from app.core.config import Settings
from app.core.exceptions import (
    ForbiddenError,
    RateLimitError,
    ServiceUnavailableError,
)
from app.core.telemetry import get_logger, get_trace_id
from app.modules.auth.repository import AuthRepository

_logger = get_logger("careerpilot.ai.gateway")
_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)
_SECRET_RE = re.compile(
    r"(AIza[0-9A-Za-z_-]{16,}|sk-[0-9A-Za-z_-]{16,}|gh[pousr]_[0-9A-Za-z_]{16,}"
    r"|github_pat_[0-9A-Za-z_]{16,}|j0_[0-9A-Za-z_-]{12,}|key=[0-9A-Za-z_-]{10,}"
    r"|Bearer\s+[A-Za-z0-9._-]{20,})"
)


def redact_secrets(text: str) -> str:
    """Scrub accidental API key tokens before logging or surfacing upstream messages."""
    return _SECRET_RE.sub("[REDACTED_KEY]", text)


@dataclass(frozen=True)
class AIGatewayStatus:
    """Non-secret configuration status reported to authenticated clients."""

    provider: str
    configured: bool
    fast_model: str
    reasoning_model: str


@dataclass(frozen=True)
class ProviderRawResponse:
    """Raw structured text + token telemetry returned by an LLMProvider."""

    text: str
    model: str
    provider: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class ProviderTransientError(Exception):
    """Retryable upstream timeout or temporary unavailability."""


class ProviderQuotaError(Exception):
    """Upstream 429 / quota exhaustion error."""


class LLMProvider(Protocol):
    """Adapter contract implemented by Gemini, OpenAI/Ollama, and Fake test providers."""

    is_external: bool

    async def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema: type[BaseModel],
        tier: AITier,
        timeout_seconds: float,
    ) -> ProviderRawResponse: ...


def strip_json_fences(raw_text: str) -> str:
    """Remove optional markdown code fences around JSON output."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = _FENCE_RE.sub("", cleaned).strip()
    return cleaned


class GeminiProvider:
    """Official Google GenAI SDK adapter (free-tier-first Gemini 3.5 Flash-Lite / 3.8 Flash)."""

    is_external = True

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        if not settings.gemini_api_key.strip():
            raise ServiceUnavailableError(
                "GEMINI_API_KEY is not configured. Configure it in backend/.env "
                "or switch AI_PROVIDER=local for Ollama."
            )
        self._client = genai.Client(
            api_key=settings.gemini_api_key.strip(),
            http_options=genai_types.HttpOptions(
                retry_options=genai_types.HttpRetryOptions(attempts=1)
            ),
        )

    def _resolve_model(self, tier: AITier) -> str:
        if tier == "fast":
            return self._settings.gemini_model_fast
        return self._settings.gemini_model_reasoning

    def list_generate_models(self) -> list[str]:
        """List model IDs accessible via the configured key that support generateContent."""
        models: list[str] = []
        for m in self._client.models.list():
            name = str(getattr(m, "name", "") or "").removeprefix("models/")
            actions = [str(a) for a in (getattr(m, "supported_actions", None) or [])]
            if name and (not actions or "generateContent" in actions):
                models.append(name)
        return sorted(set(models))

    async def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema: type[BaseModel],
        tier: AITier,
        timeout_seconds: float,
    ) -> ProviderRawResponse:
        model_name = self._resolve_model(tier)

        def _sync_call() -> Any:
            return self._client.models.generate_content(
                model=model_name,
                contents=user_prompt,
                config=genai_types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.2,
                    response_mime_type="application/json",
                    response_schema=schema,
                ),
            )

        try:
            response = await asyncio.wait_for(
                asyncio.to_thread(_sync_call), timeout=timeout_seconds
            )
        except TimeoutError as exc:
            raise ProviderTransientError("Gemini request timed out.") from exc
        except GenAIAPIError as exc:
            code = getattr(exc, "code", None)
            msg = redact_secrets(str(exc))
            msg_upper = msg.upper()
            if code == 429 or "RESOURCE_EXHAUSTED" in msg_upper or "quota" in msg.lower():
                raise ProviderQuotaError(
                    "Gemini free-tier quota or rate limit exceeded. Please wait and retry."
                ) from exc
            if (
                code in (401, 403)
                or "API_KEY_INVALID" in msg_upper
                or "api key not valid" in msg.lower()
            ):
                raise ServiceUnavailableError(
                    "Gemini API key is invalid or unauthorized. "
                    "Verify GEMINI_API_KEY in backend/.env."
                ) from exc
            if code == 404 or "NOT_FOUND" in msg_upper or (
                code == 400 and "model" in msg.lower()
            ):
                raise ServiceUnavailableError(
                    f"Configured Gemini model '{model_name}' is invalid or unsupported ({code})."
                ) from exc
            if code in (500, 502, 503, 504):
                raise ProviderTransientError(f"Gemini upstream temporary error ({code}).") from exc
            raise ServiceUnavailableError(f"Gemini API rejected request: {msg[:180]}") from exc
        except ValueError as exc:
            raise ServiceUnavailableError(
                f"Gemini request schema invalid: {redact_secrets(str(exc))[:180]}"
            ) from exc
        except Exception as exc:
            raise ProviderTransientError(f"Gemini transport failure: {type(exc).__name__}") from exc

        usage_meta = getattr(response, "usage_metadata", None)
        prompt_tok = int(getattr(usage_meta, "prompt_token_count", 0) or 0)
        comp_tok = int(getattr(usage_meta, "candidates_token_count", 0) or 0)
        total_tok = int(getattr(usage_meta, "total_token_count", prompt_tok + comp_tok) or 0)

        return ProviderRawResponse(
            text=str(getattr(response, "text", "") or ""),
            model=model_name,
            provider="gemini",
            prompt_tokens=prompt_tok,
            completion_tokens=comp_tok,
            total_tokens=total_tok,
        )


class OpenAICompatibleProvider:
    """OpenAI & local Ollama OpenAI-compatible JSON adapter."""

    def __init__(self, settings: Settings, *, is_local: bool) -> None:
        self._settings = settings
        self.is_external = not is_local
        self._is_local = is_local
        if not is_local and not settings.openai_api_key.strip():
            raise ServiceUnavailableError("OPENAI_API_KEY is not configured.")

    async def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema: type[BaseModel],
        tier: AITier,
        timeout_seconds: float,
    ) -> ProviderRawResponse:
        if self._is_local:
            base_url = self._settings.local_llm_base_url.rstrip("/")
            api_key = "ollama"
            model_name = self._settings.local_llm_model
            provider_label = "local"
        else:
            base_url = self._settings.openai_base_url.rstrip("/")
            api_key = self._settings.openai_api_key.strip()
            model_name = (
                self._settings.openai_model_fast
                if tier == "fast"
                else self._settings.openai_model_reasoning
            )
            provider_label = "openai"

        schema_json = json.dumps(schema.model_json_schema())
        payload = {
            "model": model_name,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "system",
                    "content": (
                        f"{system_prompt}\nReturn valid JSON matching schema:\n{schema_json}"
                    ),
                },
                {"role": "user", "content": user_prompt},
            ],
        }
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

        try:
            async with httpx.AsyncClient(timeout=timeout_seconds) as client:
                resp = await client.post(
                    f"{base_url}/chat/completions", json=payload, headers=headers
                )
        except httpx.TimeoutException as exc:
            raise ProviderTransientError("LLM request timed out.") from exc
        except httpx.HTTPError as exc:
            raise ProviderTransientError(f"LLM endpoint unreachable: {type(exc).__name__}") from exc

        if resp.status_code == 429:
            raise ProviderQuotaError("Upstream AI rate limit or quota exceeded.")
        if resp.status_code >= 500:
            raise ProviderTransientError(f"Upstream AI server error ({resp.status_code}).")
        if resp.status_code >= 400:
            raise ServiceUnavailableError(f"AI provider error ({resp.status_code}).")

        body = resp.json()
        text = str(body["choices"][0]["message"]["content"])
        usage = body.get("usage", {})
        return ProviderRawResponse(
            text=text,
            model=model_name,
            provider=provider_label,
            prompt_tokens=int(usage.get("prompt_tokens", 0) or 0),
            completion_tokens=int(usage.get("completion_tokens", 0) or 0),
            total_tokens=int(usage.get("total_tokens", 0) or 0),
        )


class AIGateway:
    """Single boundary for AI configuration, consent checks, rate limiting, retries, and usage."""

    def __init__(
        self,
        settings: Settings,
        *,
        provider: LLMProvider | None = None,
        rate_limiter: AIRateLimiter | None = None,
    ) -> None:
        self._settings = settings
        self._injected_provider = provider
        self._rate_limiter = rate_limiter or AIRateLimiter(
            redis_url=settings.redis_url,
            max_per_minute=settings.ai_rate_limit_per_minute,
        )

    def status(self) -> AIGatewayStatus:
        """Report non-secret AI configuration state."""
        prov = self._settings.ai_provider
        if prov == "gemini":
            configured = bool(self._settings.gemini_api_key.strip())
            fast, reasoning = (
                self._settings.gemini_model_fast,
                self._settings.gemini_model_reasoning,
            )
        elif prov == "openai":
            configured = bool(self._settings.openai_api_key.strip())
            fast, reasoning = (
                self._settings.openai_model_fast,
                self._settings.openai_model_reasoning,
            )
        else:
            configured = bool(self._settings.local_llm_base_url.strip())
            fast = reasoning = self._settings.local_llm_model

        return AIGatewayStatus(
            provider=prov,
            configured=configured,
            fast_model=fast,
            reasoning_model=reasoning,
        )

    def _build_provider(self) -> LLMProvider:
        if self._injected_provider is not None:
            return self._injected_provider
        if self._settings.ai_provider == "gemini":
            return GeminiProvider(self._settings)
        if self._settings.ai_provider == "openai":
            return OpenAICompatibleProvider(self._settings, is_local=False)
        return OpenAICompatibleProvider(self._settings, is_local=True)

    async def _ensure_user_consent(self, *, session: AsyncSession, user_id: uuid.UUID) -> None:
        consents = await AuthRepository(session).list_consents(user_id)
        consent_map = {c.consent_type: c.granted for c in consents}
        if not consent_map.get("ai_processing", False):
            raise ForbiddenError(
                "External AI processing consent is disabled in Settings & Privacy. "
                "Enable 'ai_processing' consent to send resume data to AI services."
            )

    async def _finalize_result[T: BaseModel](
        self,
        *,
        session: AsyncSession,
        user_id: uuid.UUID,
        action: str,
        raw: ProviderRawResponse,
        parsed: T,
        started: float,
        fallback_from_tier: str | None = None,
    ) -> AIGenerationResult[T]:
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        usage = AIUsageMetrics(
            provider=raw.provider,
            model=raw.model,
            prompt_tokens=raw.prompt_tokens,
            completion_tokens=raw.completion_tokens,
            total_tokens=raw.total_tokens,
            latency_ms=latency_ms,
        )
        meta: dict[str, object] = {
            "provider": usage.provider,
            "model": usage.model,
            "prompt_tokens": usage.prompt_tokens,
            "completion_tokens": usage.completion_tokens,
            "total_tokens": usage.total_tokens,
            "latency_ms": usage.latency_ms,
        }
        if fallback_from_tier:
            meta["fallback_from_tier"] = fallback_from_tier
        await AuthRepository(session).record_audit(
            user_id=user_id,
            trace_id=get_trace_id(),
            action=f"ai.{action}",
            resource_type="ai_gateway",
            metadata_json=meta,
        )
        _logger.info(
            "ai.call.completed",
            action=action,
            provider=usage.provider,
            model=usage.model,
            fallback_from_tier=fallback_from_tier,
            total_tokens=usage.total_tokens,
            latency_ms=usage.latency_ms,
        )
        return AIGenerationResult(data=parsed, usage=usage)

    async def generate_structured[T: BaseModel](
        self,
        *,
        session: AsyncSession,
        user_id: uuid.UUID,
        action: str,
        system_prompt: str,
        user_prompt: str,
        response_schema: type[T],
        tier: AITier = "fast",
    ) -> AIGenerationResult[T]:
        """Run a stateless, schema-validated AI request with consent, rate limits, and retries."""
        provider = self._build_provider()
        if provider.is_external:
            await self._ensure_user_consent(session=session, user_id=user_id)

        await self._rate_limiter.check_and_consume(user_id)

        distinct_fast = self._settings.gemini_model_reasoning != self._settings.gemini_model_fast
        attempts = 1 if (tier == "reasoning" and distinct_fast) else max(
            1, self._settings.ai_max_retries + 1
        )
        last_error: Exception | None = None
        started = time.perf_counter()

        for attempt in range(attempts):
            try:
                raw = await provider.generate_json(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    schema=response_schema,
                    tier=tier,
                    timeout_seconds=self._settings.ai_timeout_seconds,
                )
                parsed = response_schema.model_validate_json(strip_json_fences(raw.text))
                return await self._finalize_result(
                    session=session,
                    user_id=user_id,
                    action=action,
                    raw=raw,
                    parsed=parsed,
                    started=started,
                )
            except ProviderQuotaError as exc:
                raise RateLimitError(str(exc)) from exc
            except (ValidationError, ValueError, ProviderTransientError) as exc:
                last_error = exc
                if attempt + 1 < attempts:
                    await asyncio.sleep(0.3 * (attempt + 1))

        if tier == "reasoning" and isinstance(last_error, ProviderTransientError):
            try:
                fallback_raw = await provider.generate_json(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    schema=response_schema,
                    tier="fast",
                    timeout_seconds=self._settings.ai_timeout_seconds,
                )
                parsed = response_schema.model_validate_json(strip_json_fences(fallback_raw.text))
                return await self._finalize_result(
                    session=session,
                    user_id=user_id,
                    action=action,
                    raw=fallback_raw,
                    parsed=parsed,
                    started=started,
                    fallback_from_tier="reasoning",
                )
            except ProviderQuotaError as exc:
                raise RateLimitError(str(exc)) from exc
            except (ValidationError, ValueError, ProviderTransientError) as fallback_exc:
                last_error = fallback_exc

        raise ServiceUnavailableError(
            f"AI request failed after {attempts} attempts: {type(last_error).__name__}."
        ) from last_error
