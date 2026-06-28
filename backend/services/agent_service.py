"""Agent service: orchestrates the LangGraph agent workflow with SSE streaming.

The service:
1. Creates a conversation for the agent interaction
2. Runs the LangGraph workflow
3. Streams reasoning logs, tool calls, tool results, and the final answer via SSE
4. Saves the conversation to the database

SSE Event Types:
- reasoning: Step-by-step agent reasoning log entry
- sources: RAG source citations (if document search was used)
- token: Final answer text chunk (streamed word by word)
- done: Completion signal with conversation_id
- error: Error message
"""

import json
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from agent.graph import create_agent_graph
from core.config import settings
from models.conversation import Conversation, Message
from models.user import User
from repositories.conversation_repository import (
    ConversationRepository,
    MessageRepository,
)

# SSE event types
SSE_REASONING = "reasoning"
SSE_SOURCES = "sources"
SSE_TOKEN = "token"
SSE_DONE = "done"
SSE_ERROR = "error"


def _sse_event(event_type: str, data: dict) -> str:
    """Format a Server-Sent Event."""
    payload = json.dumps({"type": event_type, **data})
    return f"data: {payload}\n\n"


class AgentService:
    """Handles the LangGraph agent workflow with streaming."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.conv_repo = ConversationRepository(db)
        self.msg_repo = MessageRepository(db)

    async def agent_stream(
        self,
        user: User,
        question: str,
        conversation_id: int | None = None,
    ) -> AsyncGenerator[str, None]:
        """Run the agent and stream results via SSE.

        Yields SSE-formatted events:
        - data: {"type": "reasoning", "step": N, "reasoning_type": "...", "content": "..."}
        - data: {"type": "sources", "sources": [...]}
        - data: {"type": "token", "content": "..."}
        - data: {"type": "done", "conversation_id": N}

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
            title = question[:50] + ("..." if len(question) > 50 else "")
            conv = Conversation(user_id=user.id, title=f"Agent: {title}")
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

        # Step 3: Run the LangGraph agent
        try:
            graph = create_agent_graph()

            initial_state = {
                "question": question,
                "messages": [{"role": "user", "content": question}],
                "reasoning": [],
                "tool_calls": [],
                "tool_results": [],
                "sources": [],
                "final_answer": "",
                "iteration": 0,
                "user_id": user.id,
                "db": self.db,
            }

            # Stream graph updates and collect final results
            emitted_reasoning_count = 0
            final_answer = ""
            all_sources = []

            async for event in graph.astream(
                initial_state, stream_mode="updates"
            ):
                # event is {node_name: update_dict}
                for node_name, update in event.items():
                    # Stream only NEW reasoning entries
                    if "reasoning" in update:
                        reasoning_list = update["reasoning"]
                        for i in range(emitted_reasoning_count, len(reasoning_list)):
                            entry = reasoning_list[i]
                            yield _sse_event(SSE_REASONING, {
                                "step": entry.get("step", 0),
                                "reasoning_type": entry.get("type", "unknown"),
                                "tool": entry.get("tool"),
                                "args": entry.get("args"),
                                "content": entry.get("content", ""),
                                "iteration": entry.get("iteration"),
                                "node": node_name,
                            })
                        emitted_reasoning_count = len(reasoning_list)

                    # Stream sources if RAG was used
                    if "sources" in update and update["sources"]:
                        all_sources = update["sources"]
                        yield _sse_event(SSE_SOURCES, {
                            "sources": all_sources,
                        })

                    # Capture final answer when it appears
                    if "final_answer" in update and update["final_answer"]:
                        final_answer = update["final_answer"]

            # Step 4: Stream the final answer word by word
            if not final_answer:
                final_answer = (
                    "I processed your request but couldn't generate a specific answer. "
                    "Please try rephrasing your question."
                )

            words = final_answer.split()
            for word in words:
                yield _sse_event(SSE_TOKEN, {"content": word + " "})

            # Step 5: Save assistant message with sources
            assistant_msg = Message(
                conversation_id=conversation_id,
                role="assistant",
                content=final_answer,
                sources=all_sources if all_sources else None,
            )
            await self.msg_repo.create(assistant_msg)

            # Step 6: Send done event
            yield _sse_event(SSE_DONE, {
                "conversation_id": conversation_id,
                "message_id": assistant_msg.id,
            })

        except Exception as e:
            yield _sse_event(SSE_ERROR, {"message": f"Agent error: {str(e)}"})

    async def list_conversations(self, user: User) -> list[dict]:
        """List all conversations for a user."""
        convs = await self.conv_repo.get_by_user_id(user.id)
        return [c.to_dict() for c in convs]
