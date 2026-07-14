"""
Multi-LLM orchestration layer.

Open-source analog of "Bixby LLM (Gauss2 + Gemini) with fallback logic and circuit
breakers": routes each task type to a priority-ordered chain of models, tracks
per-model health with a circuit breaker, and falls back automatically.
"""
import time
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

import httpx

from app.config import settings

logger = logging.getLogger("llm_router")


class TaskType(str, Enum):
    CHAT = "chat"
    REASONING = "reasoning"       # timing / planning nodes
    TOOL_ROUTING = "tool_routing"  # deciding which tool to call
    VISION = "vision"              # slot for Qwen2-VL / LLaVA


class CircuitState(str, Enum):
    CLOSED = "closed"      # healthy, calls flow normally
    OPEN = "open"           # tripped, calls are skipped until cooldown
    HALF_OPEN = "half_open"  # cooldown elapsed, allow one trial call


@dataclass
class CircuitBreaker:
    failure_threshold: int
    cooldown_seconds: int
    failure_count: int = 0
    state: CircuitState = CircuitState.CLOSED
    opened_at: Optional[float] = None

    def record_success(self):
        self.failure_count = 0
        self.state = CircuitState.CLOSED
        self.opened_at = None

    def record_failure(self):
        self.failure_count += 1
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN
            self.opened_at = time.time()
            logger.warning("Circuit opened after %d failures", self.failure_count)

    def allow_request(self) -> bool:
        if self.state == CircuitState.CLOSED:
            return True
        if self.state == CircuitState.OPEN:
            if self.opened_at and (time.time() - self.opened_at) >= self.cooldown_seconds:
                self.state = CircuitState.HALF_OPEN
                return True
            return False
        # HALF_OPEN: allow a single trial call
        return True


@dataclass
class ModelEndpoint:
    name: str
    provider: str  # "ollama" | "cloud" | "mock"
    priority: int
    breaker: CircuitBreaker = field(default_factory=lambda: CircuitBreaker(
        settings.cb_failure_threshold, settings.cb_cooldown_seconds
    ))


class LLMRouter:
    """
    Routes generation requests to the healthiest available model for a given
    task type, in priority order, with automatic fallback.
    """

    def __init__(self):
        # Same chain reused across task types for this prototype; in production
        # you'd give VISION its own chain pointing at Qwen2-VL / LLaVA first.
        self.chains: dict[TaskType, list[ModelEndpoint]] = {
            task: [
                ModelEndpoint(name=settings.ollama_model, provider="ollama", priority=0),
            ] + ([
                ModelEndpoint(name=settings.cloud_model, provider="cloud", priority=1),
            ] if settings.cloud_fallback_enabled else []) + [
                ModelEndpoint(name="mock-responder", provider="mock", priority=2),
            ]
            for task in TaskType
        }

    async def generate(self, prompt: str, task_type: TaskType = TaskType.CHAT,
                        system: Optional[str] = None) -> dict:
        chain = sorted(self.chains[task_type], key=lambda m: m.priority)
        last_error = None

        for endpoint in chain:
            if not endpoint.breaker.allow_request():
                logger.info("Skipping %s (circuit open)", endpoint.name)
                continue
            try:
                text = await self._call(endpoint, prompt, system)
                endpoint.breaker.record_success()
                return {"text": text, "model": endpoint.name, "provider": endpoint.provider}
            except Exception as exc:  # noqa: BLE001 - deliberately broad for fallback
                logger.warning("Model %s failed: %s", endpoint.name, exc)
                endpoint.breaker.record_failure()
                last_error = exc
                continue

        raise RuntimeError(f"All models in chain exhausted. Last error: {last_error}")

    async def _call(self, endpoint: ModelEndpoint, prompt: str, system: Optional[str]) -> str:
        if endpoint.provider == "ollama":
            return await self._call_ollama(endpoint.name, prompt, system)
        if endpoint.provider == "cloud":
            return await self._call_cloud(endpoint.name, prompt, system)
        # mock fallback keeps the graph runnable with zero infra
        return self._mock_response(prompt)

    async def _call_ollama(self, model: str, prompt: str, system: Optional[str]) -> str:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                f"{settings.ollama_base_url}/api/generate",
                json={
                    "model": model,
                    "prompt": prompt,
                    "system": system or "",
                    "stream": False,
                },
            )
            resp.raise_for_status()
            return resp.json().get("response", "").strip()

    async def _call_cloud(self, model: str, prompt: str, system: Optional[str]) -> str:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                f"{settings.cloud_base_url}/chat/completions",
                headers={"Authorization": f"Bearer {settings.cloud_api_key}"},
                json={"model": model, "messages": messages},
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()

    def _mock_response(self, prompt: str) -> str:
        return (
            "[mock-responder] No live model reachable — returning a deterministic "
            f"placeholder so the graph can complete. Prompt was: {prompt[:120]}..."
        )


router = LLMRouter()
