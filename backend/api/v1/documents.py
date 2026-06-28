"""Document management endpoints: upload, list, get, delete.

POST   /documents/upload  — Upload a new document (PDF, DOCX, TXT)
GET    /documents          — List all documents for the current user
GET    /documents/{id}     — Get a single document's metadata
DELETE /documents/{id}     — Delete a document and its file
"""

from fastapi import APIRouter, Depends, UploadFile, File, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies import get_current_active_user
from api.schemas.document_schema import (
    DocumentListResponse,
    DocumentResponse,
    DocumentUploadResponse,
)
from core.file_storage import MAX_FILE_SIZE
from database.session import get_db
from models.user import User
from services.document_service import DocumentService


router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a document",
    description="Upload a PDF, DOCX, or TXT file. Max size 50 MB.",
)
async def upload_document(
    file: UploadFile = File(..., description="Document file (PDF, DOCX, TXT)"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> DocumentUploadResponse:
    """Upload a new document."""
    content = await file.read()
    service = DocumentService(db)
    document = await service.upload_document(
        user=current_user,
        filename=file.filename or "untitled",
        content=content,
    )
    return DocumentUploadResponse(
        message="Document uploaded successfully",
        document=DocumentResponse.model_validate(document.to_dict()),
    )


@router.get(
    "",
    response_model=DocumentListResponse,
    summary="List documents",
    description="List all documents belonging to the current user.",
)
async def list_documents(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=500, description="Maximum number of records"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> DocumentListResponse:
    """List all documents for the current user."""
    service = DocumentService(db)
    documents = await service.list_documents(current_user, skip=skip, limit=limit)
    total = await service.count_documents(current_user)
    return DocumentListResponse(
        items=[DocumentResponse.model_validate(d.to_dict()) for d in documents],
        total=total,
    )


@router.get(
    "/{doc_id}",
    response_model=DocumentResponse,
    summary="Get document",
    description="Get metadata for a single document by ID.",
)
async def get_document(
    doc_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> DocumentResponse:
    """Get a single document by ID."""
    service = DocumentService(db)
    document = await service.get_document(current_user, doc_id)
    return DocumentResponse.model_validate(document.to_dict())


@router.delete(
    "/{doc_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete document",
    description="Delete a document and its file from disk.",
)
async def delete_document(
    doc_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Delete a document by ID."""
    service = DocumentService(db)
    await service.delete_document(current_user, doc_id)
    return None
