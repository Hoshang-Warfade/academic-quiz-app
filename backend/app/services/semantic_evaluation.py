"""Cloudflare Workers AI embedding client used by teacher review and the synthetic experiment."""

import asyncio
import logging
import math
import re
import unicodedata

import httpx

from app.config import Settings, get_settings

MODEL = "@cf/baai/bge-small-en-v1.5"
POOLING = "mean"
DIMENSIONS = 384
# Leave room for BGE's tokenizer and special tokens below the provider's 512-token limit.
MAX_INPUT_BYTES = 384
MAX_BATCH_TEXTS = 20

# HTTPX can log the request URL at INFO. Keep the account-scoped URL out of app logs.
logging.getLogger("httpx").addFilter(
    lambda record: "api.cloudflare.com/client/v4/accounts/" not in record.getMessage()
)


class SemanticEvaluationError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def unit_vector(vector: object) -> list[float]:
    if not isinstance(vector, list) or len(vector) != DIMENSIONS:
        raise ValueError("Invalid embedding dimensions")
    if any(type(value) not in (int, float) or not math.isfinite(value) for value in vector):
        raise ValueError("Invalid embedding values")
    scale = max(map(abs, vector))
    if not scale:
        raise ValueError("Zero embedding")
    scaled = [value / scale for value in vector]
    norm = math.hypot(*scaled)
    return [value / norm for value in scaled]


def cosine_similarity(first: list[float], second: list[float]) -> float:
    return max(-1.0, min(1.0, math.fsum(a * b for a, b in zip(unit_vector(first), unit_vector(second)))))


async def embed_texts(texts: list[str], *, settings: Settings | None = None) -> list[list[float]]:
    if not 1 <= len(texts) <= MAX_BATCH_TEXTS:
        raise SemanticEvaluationError(422, "Invalid number of embedding inputs.")
    for text in texts:
        normalized = unicodedata.normalize("NFKC", text).casefold()
        if not text.strip():
            raise SemanticEvaluationError(422, "AI evaluation requires nonempty text.")
        if max(len(text.encode("utf-8")), len(normalized.encode("utf-8"))) > MAX_INPUT_BYTES:
            raise SemanticEvaluationError(422, "AI input exceeds 384 UTF-8 bytes. Grade this answer manually.")

    settings = settings or get_settings()
    account = settings.CLOUDFLARE_ACCOUNT_ID or ""
    token = settings.CLOUDFLARE_API_TOKEN
    if not re.fullmatch(r"[a-fA-F0-9]{32}", account) or not token or not token.get_secret_value():
        raise SemanticEvaluationError(503, "AI evaluation is not configured. Manual grading is available.")

    # Keep the token in an Authorization header, never in a URL or an exception.
    try:
        async with asyncio.timeout(15), httpx.AsyncClient(
            timeout=httpx.Timeout(12.0, connect=4.0), follow_redirects=False,
        ) as client:
            response = await client.post(
                f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{MODEL}",
                headers={"Authorization": f"Bearer {token.get_secret_value()}"},
                json={"text": texts, "pooling": POOLING},
            )
    except (httpx.TimeoutException, TimeoutError):
        raise SemanticEvaluationError(504, "AI evaluation timed out. Manual grading is available.") from None
    except httpx.RequestError:
        raise SemanticEvaluationError(502, "Could not reach the AI provider. Manual grading is available.") from None

    if response.status_code in (401, 403):
        raise SemanticEvaluationError(503, "AI provider authentication failed. Manual grading is available.")
    if response.status_code == 429:
        raise SemanticEvaluationError(429, "AI provider rate limit reached. Manual grading is available.")
    if not response.is_success:
        raise SemanticEvaluationError(502, "AI provider request failed. Manual grading is available.")
    try:
        body = response.json()
        vectors = body["result"]["data"]
        if body.get("success") is not True or not isinstance(vectors, list) or len(vectors) != len(texts):
            raise ValueError("Unexpected embedding response")
        for vector in vectors:
            unit_vector(vector)
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
        raise SemanticEvaluationError(502, "Invalid AI provider response. Manual grading is available.") from None
    return vectors


async def evaluate_similarity(reference: str, answer: str) -> dict:
    first, second = await embed_texts([reference, answer])
    return {
        "provider": "Cloudflare Workers AI",
        "model": MODEL,
        "pooling": POOLING,
        "similarity": cosine_similarity(first, second),
    }
