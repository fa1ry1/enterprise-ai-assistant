"""Chat endpoints: streaming RAG chat, conversation history.

POST   /chat               — Send a question, stream AI response via SSE
GET    /chat/conversations  — List all conversations
GET    /chat/conversations/{id}/messages — Get messages in a conversation
"""

from fastapi import APIRouter, Depends, status, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies import get_current_active_user
from api.schemas.chat_schema import (
    ChatRequest,
    ConversationListResponse,
    ConversationResponse,
    MessageResponse,
)
from database.session import get_db
from models.user import User
from services.chat_service import ChatService


router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post(
    "",
    summary="Chat with RAG (streaming)",
    description=(
        "Send a question and receive a streaming AI response via Server-Sent Events. "
        "The response includes source citations from retrieved document chunks.\n\n"
        "SSE events:\n"
        "- `sources`: Source citations (document name, page, score)\n"
        "- `token`: LLM response text chunks\n"
        "- `done`: Completion signal with message_id\n"
        "- `error`: Error message"
    ),
)
async def chat(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Process a chat request and stream the response via SSE."""
    service = ChatService(db)

    async def event_stream():
        async for event in service.chat_stream(
            user=current_user,
            question=request.question,
            conversation_id=request.conversation_id,
        ):
            yield event

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get(
    "/conversations",
    response_model=ConversationListResponse,
    summary="List conversations",
)
async def list_conversations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """List all conversations for the current user."""
    service = ChatService(db)
    convs = await service.list_conversations(current_user)
    return ConversationListResponse(
        items=[ConversationResponse.model_validate(c) for c in convs],
        total=len(convs),
    )


@router.get(
    "/conversations/{conv_id}/messages",
    response_model=list[MessageResponse],
    summary="Get conversation messages",
)
async def get_messages(
    conv_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get all messages in a conversation."""
    service = ChatService(db)
    messages = await service.get_conversation_messages(current_user, conv_id)
    return [MessageResponse.model_validate(m) for m in messages]
