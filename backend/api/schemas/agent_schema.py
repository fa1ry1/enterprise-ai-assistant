"""Agent-related Pydantic schemas."""

from typing import Any, Optional

from pydantic import BaseModel, Field


class AgentRequest(BaseModel):
    """Request body for POST /agent."""

    question: str = Field(
        ..., min_length=1, max_length=2000,
        description="The user's question for the agent to process."
    )
    conversation_id: Optional[int] = Field(
        None, description="Existing conversation ID (optional)."
    )


class ReasoningStep(BaseModel):
    """A single reasoning log entry."""

    step: int
    reasoning_type: str = Field(
        ..., description="Type: decision, tool_call, or tool_result"
    )
    tool: Optional[str] = None
    args: Optional[dict[str, Any]] = None
    content: str
    iteration: Optional[int] = None
    node: Optional[str] = None


class AgentSourceCitation(BaseModel):
    """A source citation from RAG search."""

    document_name: str
    page_number: Optional[int] = None
    chunk_id: int
    score: float
    preview: str
