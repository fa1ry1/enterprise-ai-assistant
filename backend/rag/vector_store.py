"""FAISS vector store for RAG retrieval.

Manages per-user FAISS indices on disk. Each user has a separate
index file stored under data/vectorstores/user_{id}/index.faiss.
The mapping from FAISS vector IDs to document chunk IDs is stored
in a companion JSON file (id_mapping.json).

Thread-safety: FAISS operations are synchronous and should be called
from a thread pool in async contexts. The store uses a simple lock
per user index to prevent concurrent writes.
"""

import json
import os
import threading
from pathlib import Path
from typing import List, Tuple

import numpy as np
import faiss

from core.config import settings


def _get_vectorstore_dir() -> Path:
    """Return the root vectorstore directory."""
    base = Path(settings.DATABASE_URL.replace("sqlite+aiosqlite:///", "")).parent
    vs_dir = base / "vectorstores"
    vs_dir.mkdir(parents=True, exist_ok=True)
    return vs_dir


def _get_user_dir(user_id: int) -> Path:
    """Return the vectorstore directory for a user."""
    user_dir = _get_vectorstore_dir() / f"user_{user_id}"
    user_dir.mkdir(parents=True, exist_ok=True)
    return user_dir


def _index_path(user_id: int) -> Path:
    return _get_user_dir(user_id) / "index.faiss"


def _mapping_path(user_id: int) -> Path:
    return _get_user_dir(user_id) / "id_mapping.json"


# Per-user locks for thread-safe index operations
_locks: dict[int, threading.Lock] = {}
_locks_guard = threading.Lock()


def _get_lock(user_id: int) -> threading.Lock:
    with _locks_guard:
        if user_id not in _locks:
            _locks[user_id] = threading.Lock()
        return _locks[user_id]


def add_vectors(
    user_id: int,
    embeddings: List[List[float]],
    chunk_ids: List[int],
) -> List[int]:
    """Add embedding vectors to a user's FAISS index.

    Creates the index if it doesn't exist. Returns the FAISS row IDs
    assigned to each vector (sequential integers starting from the
    current index size).

    Args:
        user_id: The user whose index to add to.
        embeddings: List of embedding vectors.
        chunk_ids: List of chunk DB IDs corresponding to each embedding.

    Returns:
        List of FAISS row IDs (embedding_id) for each vector.
    """
    if not embeddings:
        return []

    lock = _get_lock(user_id)
    with lock:
        dim = len(embeddings[0])
        index_file = _index_path(user_id)
        mapping_file = _mapping_path(user_id)

        # Load or create index
        if index_file.exists():
            index = faiss.read_index(str(index_file))
            current_size = index.ntotal
        else:
            index = faiss.IndexFlatIP(dim)  # Inner product (cosine with normalized vectors)
            current_size = 0

        # Load or create ID mapping
        if mapping_file.exists():
            with open(mapping_file, "r") as f:
                mapping = json.load(f)
        else:
            mapping = []

        # Normalize vectors for cosine similarity (FAISS IP + normalized = cosine)
        vectors = np.array(embeddings, dtype=np.float32)
        faiss.normalize_L2(vectors)

        # Add to index
        index.add(vectors)

        # Update mapping: embedding_id -> chunk_id
        new_ids = []
        for i, chunk_id in enumerate(chunk_ids):
            emb_id = current_size + i
            mapping.append({"embedding_id": emb_id, "chunk_id": chunk_id})
            new_ids.append(emb_id)

        # Save index and mapping
        faiss.write_index(index, str(index_file))
        with open(mapping_file, "w") as f:
            json.dump(mapping, f)

        return new_ids


def search_vectors(
    user_id: int,
    query_embedding: List[float],
    top_k: int = None,
) -> List[Tuple[int, float]]:
    """Search a user's FAISS index for the most similar vectors.

    Args:
        user_id: The user whose index to search.
        query_embedding: The query embedding vector.
        top_k: Number of results to return. Defaults to settings.RAG_TOP_K.

    Returns:
        List of (embedding_id, score) tuples, sorted by relevance.
    """
    k = top_k or settings.RAG_TOP_K
    index_file = _index_path(user_id)

    if not index_file.exists():
        return []

    lock = _get_lock(user_id)
    with lock:
        index = faiss.read_index(str(index_file))
        if index.ntotal == 0:
            return []

        # Adjust k if index is smaller than requested
        k = min(k, index.ntotal)

        # Normalize query for cosine similarity
        query = np.array([query_embedding], dtype=np.float32)
        faiss.normalize_L2(query)

        scores, indices = index.search(query, k)

        results = []
        for i in range(k):
            if indices[0][i] >= 0:
                results.append((int(indices[0][i]), float(scores[0][i])))
        return results


def get_chunk_ids(user_id: int, embedding_ids: List[int]) -> List[int]:
    """Map FAISS embedding IDs back to chunk DB IDs.

    Args:
        user_id: The user whose mapping to use.
        embedding_ids: List of FAISS row IDs.

    Returns:
        List of chunk DB IDs corresponding to the embedding IDs.
    """
    mapping_file = _mapping_path(user_id)
    if not mapping_file.exists():
        return []

    with open(mapping_file, "r") as f:
        mapping = json.load(f)

    # Build lookup
    lookup = {m["embedding_id"]: m["chunk_id"] for m in mapping}
    return [lookup.get(eid) for eid in embedding_ids]


def delete_user_index(user_id: int) -> None:
    """Delete a user's entire FAISS index and mapping files."""
    lock = _get_lock(user_id)
    with lock:
        for path in [_index_path(user_id), _mapping_path(user_id)]:
            if path.exists():
                path.unlink()


def get_index_size(user_id: int) -> int:
    """Return the number of vectors in a user's index."""
    index_file = _index_path(user_id)
    if not index_file.exists():
        return 0
    lock = _get_lock(user_id)
    with lock:
        index = faiss.read_index(str(index_file))
        return index.ntotal
