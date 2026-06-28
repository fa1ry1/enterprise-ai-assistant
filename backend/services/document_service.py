"""Document service: upload, list, get, delete operations.

Coordinates between the repository (database), file storage (disk),
text extraction (content parsing), and RAG pipeline (chunking +
embedding) layers.
"""

from pathlib import Path
from typing import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from core.exceptions import NotFoundException, ValidationException
from core.file_storage import (
    MAX_FILE_SIZE,
    delete_file as remove_file_from_disk,
    generate_stored_filename,
    get_file_extension,
    get_user_upload_dir,
    is_allowed_extension,
    save_file,
)
from core.text_extractor import extract_text
from models.document import Document
from models.user import User
from repositories.chunk_repository import DocumentChunkRepository
from repositories.document_repository import DocumentRepository
from services.rag_service import RagService


class DocumentService:
    """Handles document upload, retrieval, deletion, and RAG processing."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.doc_repo = DocumentRepository(db)

    async def upload_document(
        self,
        user: User,
        filename: str,
        content: bytes,
    ) -> Document:
        """Upload a new document.

        Validates the file, saves it to disk, extracts text content,
        runs RAG processing (chunking + embedding), and stores metadata.

        Args:
            user: The authenticated user.
            filename: Original filename from upload.
            content: Raw file bytes.

        Returns:
            The created Document object with chunk_count set.

        Raises:
            ValidationException: If file type is unsupported or file is too large.
        """
        # Validate extension
        if not is_allowed_extension(filename):
            raise ValidationException(
                f"Unsupported file type. Allowed: pdf, docx, txt"
            )

        # Validate size
        if len(content) > MAX_FILE_SIZE:
            raise ValidationException(
                f"File too large. Maximum size is {MAX_FILE_SIZE // (1024 * 1024)} MB"
            )

        file_type = get_file_extension(filename)
        stored_filename = generate_stored_filename(filename)
        user_dir = get_user_upload_dir(user.id)
        file_path = user_dir / stored_filename

        # Save file to disk
        save_file(file_path, content)

        # Create database record with "processing" status
        document = Document(
            user_id=user.id,
            original_filename=filename,
            stored_filename=stored_filename,
            file_path=str(file_path),
            file_type=file_type,
            file_size=len(content),
            content_text="",
            content_chars=0,
            status="processing",
        )
        document = await self.doc_repo.create(document)

        # Run RAG pipeline: extract text -> chunk -> embed -> store
        try:
            rag_service = RagService(self.db)
            extracted = extract_text(str(file_path), file_type)
            document.content_text = extracted
            document.content_chars = len(extracted)

            # Process into chunks + embeddings
            chunk_count = await rag_service.process_document(document)
            document.status = "processed"
        except Exception:
            document.status = "failed"

        await self.doc_repo.update(document)
        return document

    async def list_documents(
        self, user: User, skip: int = 0, limit: int = 100
    ) -> Sequence[Document]:
        """List all documents for a user."""
        return await self.doc_repo.get_by_user_id(user.id, skip=skip, limit=limit)

    async def get_document(self, user: User, doc_id: int) -> Document:
        """Get a single document by ID (owned by the user).

        Raises:
            NotFoundException: If document doesn't exist or doesn't belong to user.
        """
        doc = await self.doc_repo.get_by_id_and_user(doc_id, user.id)
        if not doc:
            raise NotFoundException("Document", doc_id)
        return doc

    async def delete_document(self, user: User, doc_id: int) -> None:
        """Delete a document, its chunks, and its file from disk.

        Raises:
            NotFoundException: If document doesn't exist or doesn't belong to user.
        """
        doc = await self.get_document(user, doc_id)

        # Delete chunks from database
        rag_service = RagService(self.db)
        await rag_service.delete_document_vectors(doc)

        # Delete file from disk
        remove_file_from_disk(doc.file_path)

        # Delete from database
        await self.doc_repo.delete(doc)

    async def count_documents(self, user: User) -> int:
        """Count total documents for a user."""
        return await self.doc_repo.count_by_user(user.id)

    async def count_chunks(self, user: User) -> int:
        """Count total chunks across all documents for a user."""
        docs = await self.doc_repo.get_by_user_id(user.id, limit=10000)
        total = 0
        chunk_repo = DocumentChunkRepository(self.db)
        for doc in docs:
            total += await chunk_repo.count_by_document_id(doc.id)
        return total
