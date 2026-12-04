"""LLM and embedding providers. Keys never appear in logs or error messages."""

import json
import logging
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
                system_instruction=system, response_mime_type="application/json"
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


class FallbackLLM:
    """Try each provider with retries, in order. `before_call` enforces the global cap."""

    def __init__(
        self,
        providers: list[Provider],
        retries: int = 1,
        before_call: Callable[[], None] | None = None,
    ):
        self.providers = providers
        self.retries = retries
        self.before_call = before_call
        self.used: list[str] = []

    def generate(self, system: str, user: str) -> dict:
        for provider in self.providers:
            for attempt in range(self.retries + 1):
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
            http_options=types.HttpOptions(timeout=int(settings.llm_timeout_seconds * 1000)),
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
