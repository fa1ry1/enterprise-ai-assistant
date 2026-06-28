"""Document-related Pydantic schemas for request and response validation."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class DocumentResponse(BaseModel):
    """Document metadata in API responses."""

    id: int
    user_id: int
    original_filename: str
    stored_filename: str
    file_type: str
    file_size: int
    content_chars: int
    status: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class DocumentListResponse(BaseModel):
    """Paginated list of documents."""

    items: list[DocumentResponse]
    total: int


class DocumentUploadResponse(BaseModel):
    """Response after a successful upload."""

    message: str
    document: DocumentResponse
