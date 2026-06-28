"""Agent endpoints: LangGraph-based AI agent with tools and RAG.

POST  /agent  — Send a question, stream agent reasoning + answer via SSE

The agent automatically decides whether to use tools (weather, time, calculator)
or RAG (document search) based on the question.
"""

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies import get_current_active_user
from api.schemas.agent_schema import AgentRequest
from database.session import get_db
from models.user import User
from services.agent_service import AgentService


router = APIRouter(prefix="/agent", tags=["Agent"])


@router.post(
    "",
    summary="Ask the AI Agent (streaming)",
    description=(
        "Send a question to the AI agent. The agent uses LangGraph to decide "
        "whether to use tools (weather, time, calculator) or RAG (document search) "
        "to answer the question.\n\n"
        "SSE events:\n"
        "- `reasoning`: Step-by-step agent reasoning log\n"
        "- `sources`: RAG source citations (if document search was used)\n"
        "- `token`: Final answer text chunks\n"
        "- `done`: Completion signal with conversation_id\n"
        "- `error`: Error message"
    ),
)
async def agent(
    request: AgentRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Process a question with the AI agent and stream the response via SSE."""
    service = AgentService(db)

    async def event_stream():
        async for event in service.agent_stream(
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
