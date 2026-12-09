"""LLM and embedding providers. Keys never appear in logs or error messages."""

import json
import logging
import time
from collections.abc import Callable
from typing import Protocol

from .config import Settings

log = logging.getLogger("pilot.llm")


class LLMError(Exception):
    """All providers failed."""


class LimitError(Exception):
    """The app's own daily AI quota is used up."""


class LLM(Protocol):
    def generate(self, system: str, user: str) -> dict: ...


class Provider(Protocol):
    name: str

    def complete(self, system: str, user: str) -> str: ...


class GeminiProvider:
    name = "gemini"

    def __init__(self, settings: Settings):
        from google import genai
        from google.genai import types

        self._types = types
        self._model = settings.gemini_model
        self._client = genai.Client(
            api_key=settings.gemini_api_key.get_secret_value(),
            http_options=types.HttpOptions(
                timeout=int(settings.llm_timeout_seconds * 1000),
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
        )

    def complete(self, system: str, user: str) -> str:
        response = self._client.models.generate_content(
            model=self._model,
            contents=user,
            config=self._types.GenerateContentConfig(
                system_instruction=system,
                response_mime_type="application/json",
                temperature=0.2,
            ),
        )
        return response.text or ""


class GroqProvider:
    name = "groq"

    def __init__(self, settings: Settings):
        from groq import Groq

        self._model = settings.groq_model
        self._client = Groq(
            api_key=settings.groq_api_key.get_secret_value(),
            timeout=settings.llm_timeout_seconds,
            max_retries=0,
        )

    def complete(self, system: str, user: str) -> str:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            response_format={"type": "json_object"},
            temperature=0.2,
        )
        return response.choices[0].message.content or ""


def parse_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json").strip()
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("not a JSON object")
    return data


def _http_status(exc: BaseException) -> int | None:
    for attr in ("status_code", "code"):
        value = getattr(exc, attr, None)
        if isinstance(value, int) and 100 <= value <= 599:
            return value
    response = getattr(exc, "response", None)
    status = getattr(response, "status_code", None)
    return status if isinstance(status, int) and 100 <= status <= 599 else None


def is_retryable(exc: BaseException) -> bool:
    """Retry 5xx, network/timeouts, JSON parse failures, 408 and 429; never permanent 4xx."""
    status = _http_status(exc)
    if status is not None and 400 <= status < 500:
        return status in (408, 429)
    return True


class FallbackLLM:
    """Try each provider with retries, in order. `before_call` enforces the global cap."""

    def __init__(
        self,
        providers: list[Provider],
        retries: int = 1,
        before_call: Callable[[], None] | None = None,
        deadline_seconds: float | None = None,
    ):
        self.providers = providers
        self.retries = retries
        self.before_call = before_call
        self.used: list[str] = []
        self._deadline: float | None = (
            time.monotonic() + deadline_seconds
            if deadline_seconds and deadline_seconds > 0
            else None
        )
        self._demoted: set[str] = set()

    def start_chat(self, deadline_seconds: float | None) -> None:
        self._demoted.clear()
        self._deadline = (
            time.monotonic() + deadline_seconds
            if deadline_seconds and deadline_seconds > 0
            else None
        )

    def generate(self, system: str, user: str) -> dict:
        active = [p for p in self.providers if p.name not in self._demoted]
        for provider in active:
            for attempt in range(self.retries + 1):
                if self._deadline is not None and time.monotonic() >= self._deadline:
                    raise LLMError("Chat deadline exceeded.")
                if self.before_call:
                    self.before_call()
                try:
                    data = parse_json(provider.complete(system, user))
                    self.used.append(provider.name)
                    return data
                except Exception as exc:  # SDK errors vary; log the type only.
                    log.warning(
                        "%s attempt %d failed: %s", provider.name, attempt + 1, type(exc).__name__
                    )
                    if not is_retryable(exc):
                        break
            self._demoted.add(provider.name)
        raise LLMError("No AI provider returned a usable answer.")


def build_providers(settings: Settings) -> list[Provider]:
    providers: list[Provider] = []
    if settings.gemini_api_key and settings.gemini_api_key.get_secret_value():
        providers.append(GeminiProvider(settings))
    if settings.groq_api_key and settings.groq_api_key.get_secret_value():
        providers.append(GroqProvider(settings))
    return providers


class Embedder(Protocol):
    model_id: str

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class GeminiEmbedder:
    def __init__(self, settings: Settings):
        from google import genai
        from google.genai import types

        self._types = types
        self._model = settings.gemini_embedding_model
        self._dimensions = settings.embedding_dimensions
        self.model_id = f"{self._model}:{self._dimensions}"
        self._client = genai.Client(
            api_key=settings.gemini_api_key.get_secret_value(),
            http_options=types.HttpOptions(
                timeout=int(settings.llm_timeout_seconds * 1000),
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
        )

    def embed(self, texts: list[str]) -> list[list[float]]:
        # gemini-embedding-2 merges a plain list of strings into one vector,
        # so each text must be its own Content object.
        types = self._types
        response = self._client.models.embed_content(
            model=self._model,
            contents=[types.Content(parts=[types.Part.from_text(text=t)]) for t in texts],
            config=types.EmbedContentConfig(output_dimensionality=self._dimensions),
        )
        return [e.values for e in response.embeddings]


def build_embedder(settings: Settings) -> Embedder | None:
    if settings.gemini_api_key and settings.gemini_api_key.get_secret_value():
        return GeminiEmbedder(settings)
    return None
