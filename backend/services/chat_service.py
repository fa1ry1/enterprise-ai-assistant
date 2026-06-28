"""Chat service: RAG-powered chat with streaming responses.

Orchestrates the full RAG chat flow:
1. Save user message
2. Embed the question
3. Retrieve relevant chunks from FAISS
4. Build a prompt with context and source citations
5. Stream the LLM response via SSE
6. Save the assistant message with sources
"""

import json
from typing import AsyncGenerator

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from models.conversation import Conversation, Message
from models.user import User
from rag.vector_store import get_index_size
from repositories.conversation_repository import (
    ConversationRepository,
    MessageRepository,
)
from services.rag_service import RagService


# SSE event types
SSE_SOURCES = "sources"
SSE_TOKEN = "token"
SSE_DONE = "done"
SSE_ERROR = "error"


def _build_rag_prompt(question: str, context_chunks: list[dict]) -> str:
    """Build the LLM prompt with retrieved context and citation instructions."""
    if not context_chunks:
        return (
            "You are a helpful AI assistant. A user asked a question, but no "
            "relevant documents were found in the knowledge base.\n\n"
            f"Question: {question}\n\n"
            "Please let the user know that no relevant documents were found "
            "and suggest they upload documents first."
        )

    # Build context block with source citations
    context_parts = []
    for i, chunk in enumerate(context_chunks):
        source = f"[{i + 1}] {chunk['document_name']}"
        if chunk.get("page_number"):
            source += f", Page {chunk['page_number']}"
        context_parts.append(f"{source}:\n{chunk['content']}")

    context_block = "\n\n".join(context_parts)

    return (
        "You are a helpful AI assistant for an enterprise document system. "
        "Answer the user's question based on the retrieved document context below. "
        "Cite sources using [N] notation (e.g., [1], [2]) corresponding to the "
        "source numbers in the context.\n\n"
        f"--- Retrieved Context ---\n{context_block}\n--- End Context ---\n\n"
        f"Question: {question}\n\n"
        "Answer (cite sources using [N] notation):"
    )


def _has_llm_key() -> bool:
    return bool(settings.LLM_API_KEY)


async def _stream_llm_response(prompt: str) -> AsyncGenerator[str, None]:
    """Stream LLM response tokens via OpenAI-compatible API.

    Yields text chunks as they arrive.
    """
    if not _has_llm_key():
        # Fallback: return a mock response when no API key is set
        mock_response = (
            "I found relevant information in your documents. "
            "However, to generate a full AI response, please configure "
            "LLM_API_KEY in your .env file.\n\n"
            "The RAG pipeline successfully retrieved relevant document chunks "
            "from FAISS. Here is what was found:\n\n"
        )
        # Simulate streaming by yielding word by word
        words = mock_response.split()
        for word in words:
            yield word + " "
        return

    base_url = settings.LLM_BASE_URL.rstrip("/")
    headers = {
        "Authorization": f"Bearer {settings.LLM_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.LLM_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "stream": True,
        "max_tokens": 1000,
        "temperature": 0.7,
    }

    async with httpx.AsyncClient(timeout=120.0) as client:
        async with client.stream(
            "POST",
            f"{base_url}/chat/completions",
            headers=headers,
            json=payload,
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line.startswith("data: "):
                    continue
                data_str = line[6:]
                if data_str.strip() == "[DONE]":
                    break
                try:
                    data = json.loads(data_str)
                    delta = data.get("choices", [{}])[0].get("delta", {})
                    content = delta.get("content")
                    if content:
                        yield content
                except json.JSONDecodeError:
                    continue


class ChatService:
    """Handles RAG-powered chat with streaming responses."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.conv_repo = ConversationRepository(db)
        self.msg_repo = MessageRepository(db)
        self.rag_service = RagService(db)

    async def chat_stream(
        self,
        user: User,
        question: str,
        conversation_id: int | None = None,
    ) -> AsyncGenerator[str, None]:
        """Process a chat request and stream the response via SSE.

        Yields SSE-formatted events:
        - data: {"type": "sources", "sources": [...]}
        - data: {"type": "token", "content": "..."}
        - data: {"type": "done", "message_id": N}

        Args:
            user: The authenticated user.
            question: The user's question.
            conversation_id: Optional existing conversation ID.
        """
        # Step 1: Get or create conversation
        if conversation_id:
            conv = await self.conv_repo.get_by_id_and_user(conversation_id, user.id)
            if not conv:
                yield _sse_event(SSE_ERROR, {"message": "Conversation not found"})
                return
        else:
            # Create new conversation with title from question
            title = question[:50] + ("..." if len(question) > 50 else "")
            conv = Conversation(user_id=user.id, title=title)
            conv = await self.conv_repo.create(conv)
            conversation_id = conv.id

        # Step 2: Save user message
        user_msg = Message(
            conversation_id=conversation_id,
            role="user",
            content=question,
            sources=None,
        )
        await self.msg_repo.create(user_msg)

        # Step 3: Check if user has any indexed documents
        index_size = get_index_size(user.id)
        if index_size == 0:
            # No documents - return helpful message
            no_doc_response = (
                "I couldn't find any documents in your knowledge base. "
                "Please upload some documents (PDF, DOCX, or TXT) first, "
                "and I'll be able to answer questions based on their content."
            )
            assistant_msg = Message(
                conversation_id=conversation_id,
                role="assistant",
                content=no_doc_response,
                sources=[],
            )
            await self.msg_repo.create(assistant_msg)

            yield _sse_event(SSE_SOURCES, {"sources": []})
            yield _sse_event(SSE_TOKEN, {"content": no_doc_response})
            yield _sse_event(SSE_DONE, {"message_id": assistant_msg.id})
            return

        # Step 4: Retrieve relevant context via RAG
        context_chunks = await self.rag_service.retrieve_context(user.id, question)

        # Step 5: Send source citations as first SSE event
        sources = [
            {
                "document_name": c["document_name"],
                "page_number": c.get("page_number"),
                "chunk_id": c["chunk_id"],
                "score": round(c["score"], 4),
                "preview": c["content"][:200] + ("..." if len(c["content"]) > 200 else ""),
            }
            for c in context_chunks
        ]
        yield _sse_event(SSE_SOURCES, {"sources": sources})

        # Step 6: Build prompt and stream LLM response
        prompt = _build_rag_prompt(question, context_chunks)
        full_response = []

        async for token in _stream_llm_response(prompt):
            full_response.append(token)
            yield _sse_event(SSE_TOKEN, {"content": token})

        # Step 7: Save assistant message with sources
        response_text = "".join(full_response)
        assistant_msg = Message(
            conversation_id=conversation_id,
            role="assistant",
            content=response_text,
            sources=sources,
        )
        await self.msg_repo.create(assistant_msg)

        yield _sse_event(SSE_DONE, {"message_id": assistant_msg.id, "conversation_id": conversation_id})

    async def list_conversations(self, user: User) -> list[dict]:
        """List all conversations for a user."""
        convs = await self.conv_repo.get_by_user_id(user.id)
        return [c.to_dict() for c in convs]

    async def get_conversation_messages(
        self, user: User, conversation_id: int
    ) -> list[dict]:
        """Get all messages in a conversation."""
        conv = await self.conv_repo.get_by_id_and_user(conversation_id, user.id)
        if not conv:
            from core.exceptions import NotFoundException
            raise NotFoundException("Conversation", conversation_id)

        messages = await self.msg_repo.get_by_conversation_id(conversation_id)
        return [m.to_dict() for m in messages]


def _sse_event(event_type: str, data: dict) -> str:
    """Format a Server-Sent Event."""
    payload = json.dumps({"type": event_type, **data})
    return f"data: {payload}\n\n"
