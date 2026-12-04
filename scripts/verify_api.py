"""Send one small real request each to Gemini, Gemini embeddings, and Groq.

Prints only PASS/FAIL, model, elapsed time, and a safe error type (never keys or details).
"""

import time

import _common  # noqa: F401

from backend.config import get_settings
from backend.llm import GeminiEmbedder, GeminiProvider, GroqProvider, parse_json


def _run_check(label: str, model: str, fn) -> bool:
    started = time.perf_counter()
    try:
        fn()
    except Exception as exc:
        elapsed = time.perf_counter() - started
        print(f"FAIL | {label} | model={model} | time={elapsed:.2f}s | error={type(exc).__name__}")
        return False
    elapsed = time.perf_counter() - started
    print(f"PASS | {label} | model={model} | time={elapsed:.2f}s")
    return True


def main() -> int:
    settings = get_settings()
    results: list[bool] = []

    def check_gemini() -> None:
        if not settings.gemini_api_key or not settings.gemini_api_key.get_secret_value():
            raise RuntimeError("missing key")
        provider = GeminiProvider(settings)
        data = parse_json(
            provider.complete('Return only JSON: {"ok": true}', "Ping. Respond with JSON.")
        )
        if not isinstance(data, dict):
            raise ValueError("unexpected response")

    def check_embeddings() -> None:
        if not settings.gemini_api_key or not settings.gemini_api_key.get_secret_value():
            raise RuntimeError("missing key")
        embedder = GeminiEmbedder(settings)
        vectors = embedder.embed(["deep bass night drive"])
        if len(vectors) != 1 or len(vectors[0]) != settings.embedding_dimensions:
            raise ValueError("dimension mismatch")

    def check_groq() -> None:
        if not settings.groq_api_key or not settings.groq_api_key.get_secret_value():
            raise RuntimeError("missing key")
        provider = GroqProvider(settings)
        data = parse_json(
            provider.complete('Return only JSON: {"ok": true}', "Ping. Respond with JSON.")
        )
        if not isinstance(data, dict):
            raise ValueError("unexpected response")

    results.append(_run_check("gemini_chat", settings.gemini_model, check_gemini))
    results.append(
        _run_check("gemini_embeddings", settings.gemini_embedding_model, check_embeddings)
    )
    results.append(_run_check("groq_chat", settings.groq_model, check_groq))
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
