"""Single AI Gateway boundary (Phase 1 provider configuration interface)."""

from dataclasses import dataclass

from app.core.config import Settings


@dataclass(frozen=True)
class AIGatewayStatus:
    """Non-secret configuration status reported to authenticated clients."""

    provider: str
    configured: bool
    fast_model: str
    reasoning_model: str


class AIGateway:
    """Centralized boundary for all future LLM and embedding operations."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def status(self) -> AIGatewayStatus:
        """Report whether an AI provider key is configured without exposing secrets."""
        configured = bool(self._settings.gemini_api_key.strip())
        return AIGatewayStatus(
            provider=self._settings.ai_provider,
            configured=configured,
            fast_model=self._settings.gemini_model_fast,
            reasoning_model=self._settings.gemini_model_reasoning,
        )
