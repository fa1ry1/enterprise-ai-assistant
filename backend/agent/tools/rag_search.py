"""RAG Search Tool: Search the document knowledge base.

Wraps the existing RagService to provide document retrieval as an agent tool.
The agent uses this when the question is about uploaded document content.
"""

import asyncio
import json
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from rag.vector_store import get_index_size
from services.rag_service import RagService

# Tool definition for LLM function calling
TOOL_DEFINITION = {
    "type": "function",
    "function": {
        "name": "search_documents",
        "description": (
            "Search the user's uploaded document knowledge base using RAG. "
            "Use this when the user asks about information that might be in their "
            "uploaded documents (PDFs, DOCX, TXT files). "
            "Returns relevant text chunks with source citations."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query to find relevant document chunks.",
                }
            },
            "required": ["query"],
        },
    },
}


async def execute(query: str, user_id: int, db: AsyncSession) -> dict[str, Any]:
    """Search documents using RAG.

    Args:
        query: The search query.
        user_id: The user's ID (for per-user FAISS index).
        db: Database session.

    Returns:
        Dict with chunks, sources, and chunk_count.
    """
    # Check if user has any documents indexed
    index_size = get_index_size(user_id)
    if index_size == 0:
        return {
            "query": query,
            "chunks": [],
            "sources": [],
            "chunk_count": 0,
            "message": "No documents have been uploaded yet.",
        }

    # Retrieve context using RAG
    rag_service = RagService(db)
    chunks = await rag_service.retrieve_context(user_id, query)

    # Build sources for citation
    sources = [
        {
            "document_name": c["document_name"],
            "page_number": c.get("page_number"),
            "chunk_id": c["chunk_id"],
            "score": round(c["score"], 4),
            "preview": c["content"][:200] + ("..." if len(c["content"]) > 200 else ""),
        }
        for c in chunks
    ]

    # Build context text for the LLM
    context_parts = []
    for i, chunk in enumerate(chunks):
        source = f"[{i + 1}] {chunk['document_name']}"
        if chunk.get("page_number"):
            source += f", Page {chunk['page_number']}"
        context_parts.append(f"{source}:\n{chunk['content']}")

    return {
        "query": query,
        "chunks": chunks,
        "sources": sources,
        "chunk_count": len(chunks),
        "context": "\n\n".join(context_parts) if context_parts else "",
    }


def format_result(result: dict[str, Any]) -> str:
    """Format RAG search result for the LLM context."""
    if not result.get("chunks"):
        return "No relevant documents found in the knowledge base."

    parts = [f"Found {result['chunk_count']} relevant document chunk(s):"]
    for i, chunk in enumerate(result["chunks"]):
        source = f"[{i + 1}] {chunk['document_name']}"
        if chunk.get("page_number"):
            source += f", Page {chunk['page_number']}"
        parts.append(f"\n{source}:\n{chunk['content'][:500]}")

    return "\n".join(parts)
