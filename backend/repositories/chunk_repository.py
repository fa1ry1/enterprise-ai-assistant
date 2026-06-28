"""Document chunk repository: data access for DocumentChunk model."""

from typing import Optional, Sequence

from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.document_chunk import DocumentChunk
from repositories.base_repository import BaseRepository


class DocumentChunkRepository(BaseRepository[DocumentChunk]):
    """Repository for DocumentChunk operations."""

    def __init__(self, db: AsyncSession):
        super().__init__(DocumentChunk, db)

    async def get_by_document_id(self, document_id: int) -> Sequence[DocumentChunk]:
        """Get all chunks for a document, ordered by chunk_index."""
        result = await self.db.execute(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
            .order_by(DocumentChunk.chunk_index)
        )
        return result.scalars().all()

    async def get_by_ids(self, chunk_ids: list[int]) -> Sequence[DocumentChunk]:
        """Get multiple chunks by their IDs."""
        if not chunk_ids:
            return []
        result = await self.db.execute(
            select(DocumentChunk).where(DocumentChunk.id.in_(chunk_ids))
        )
        return result.scalars().all()

    async def delete_by_document_id(self, document_id: int) -> None:
        """Delete all chunks for a document."""
        await self.db.execute(
            delete(DocumentChunk).where(DocumentChunk.document_id == document_id)
        )
        await self.db.commit()

    async def count_by_document_id(self, document_id: int) -> int:
        """Count chunks for a document."""
        result = await self.db.execute(
            select(func.count()).select_from(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
        )
        return result.scalar_one()
