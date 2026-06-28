"""Chat-related Pydantic schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Request body for POST /chat."""

    question: str = Field(..., min_length=1, max_length=2000, description="User's question")
    conversation_id: Optional[int] = Field(None, description="Existing conversation ID")


class SourceCitation(BaseModel):
    """A source citation from RAG retrieval."""

    document_name: str
    page_number: Optional[int] = None
    chunk_id: int
    score: float
    preview: str


class ConversationResponse(BaseModel):
    """Conversation metadata."""

    id: int
    user_id: int
    title: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class MessageResponse(BaseModel):
    """A chat message."""

    id: int
    conversation_id: int
    role: str
    content: str
    sources: Optional[list] = None
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ConversationListResponse(BaseModel):
    """List of conversations."""

    items: list[ConversationResponse]
    total: int
