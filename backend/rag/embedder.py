"""Embedding generation for RAG.

Uses OpenAI-compatible API for production embeddings. Falls back to
a deterministic hash-based embedding when no API key is configured,
allowing the pipeline to work end-to-end for local development.

The fallback uses SHA-256 hashing to produce a fixed-dimensional
vector. While not semantically meaningful, it enables testing the
full RAG pipeline without an API key.
"""

import hashlib
import struct
from typing import List

import httpx

from core.config import settings


# Fallback embedding dimension (used when no API key is set)
FALLBACK_DIMENSION = 256


def _has_api_key() -> bool:
    """Check if an embedding API key is configured."""
    return bool(settings.EMBEDDING_API_KEY or settings.LLM_API_KEY)


def get_embedding_dimension() -> int:
    """Return the expected embedding dimension.

    Uses the API model's dimension if configured, otherwise the fallback.
    """
    if _has_api_key():
        # OpenAI text-embedding-3-small uses 1536 dimensions
        return 1536
    return FALLBACK_DIMENSION


async def embed_texts(texts: List[str]) -> List[List[float]]:
    """Generate embeddings for a list of texts.

    Uses the configured OpenAI-compatible API. Falls back to
    hash-based embeddings when no API key is set.

    Args:
        texts: List of text strings to embed.

    Returns:
        List of embedding vectors (one per text).
    """
    if not texts:
        return []

    if _has_api_key():
        return await _embed_via_api(texts)
    else:
        return [_hash_embedding(t) for t in texts]


async def embed_query(text: str) -> List[float]:
    """Generate an embedding for a single query text."""
    results = await embed_texts([text])
    return results[0] if results else [0.0] * get_embedding_dimension()


async def _embed_via_api(texts: List[str]) -> List[List[float]]:
    """Generate embeddings using OpenAI-compatible API."""
    api_key = settings.EMBEDDING_API_KEY or settings.LLM_API_KEY
    base_url = settings.EMBEDDING_BASE_URL or settings.LLM_BASE_URL

    # Remove trailing slash
    base_url = base_url.rstrip("/")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.EMBEDDING_MODEL,
        "input": texts,
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            f"{base_url}/embeddings",
            headers=headers,
            json=payload,
        )
        response.raise_for_status()
        data = response.json()

    # Sort by index to ensure order matches input
    embeddings = sorted(data["data"], key=lambda x: x["index"])
    return [e["embedding"] for e in embeddings]


def _hash_embedding(text: str) -> List[float]:
    """Generate a deterministic pseudo-embedding from text hash.

    This is NOT semantically meaningful but allows the RAG pipeline
    to function end-to-end for local development without an API key.
    Two identical texts will produce identical embeddings, enabling
    exact-match retrieval.
    """
    dim = FALLBACK_DIMENSION
    # Generate multiple hash blocks to fill the vector
    vector = []
    for i in range(0, dim, 8):
        h = hashlib.sha256(f"{i}:{text}".encode("utf-8")).digest()
        # Unpack 8 bytes as 4 shorts (uint16)
        for j in range(0, len(h), 2):
            val = struct.unpack("H", h[j:j + 2])[0]
            # Normalize to [-1, 1] range
            vector.append((val / 65535.0) * 2 - 1)
            if len(vector) >= dim:
                break
        if len(vector) >= dim:
            break

    # Pad if needed
    while len(vector) < dim:
        vector.append(0.0)

    return vector[:dim]
