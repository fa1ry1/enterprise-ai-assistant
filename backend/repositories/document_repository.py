"""Document repository: data access for the Document model."""

from typing import Optional, Sequence

from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from models.document import Document
from repositories.base_repository import BaseRepository


class DocumentRepository(BaseRepository[Document]):
    """Repository for Document entity operations."""

    def __init__(self, db: AsyncSession):
        super().__init__(Document, db)

    async def get_by_user_id(
        self, user_id: int, skip: int = 0, limit: int = 100
    ) -> Sequence[Document]:
        """Get all documents belonging to a user, ordered by newest first."""
        result = await self.db.execute(
            select(Document)
            .where(Document.user_id == user_id)
            .order_by(desc(Document.created_at))
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def get_by_id_and_user(self, doc_id: int, user_id: int) -> Optional[Document]:
        """Get a document by ID, ensuring it belongs to the specified user."""
        result = await self.db.execute(
            select(Document).where(
                Document.id == doc_id,
                Document.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def count_by_user(self, user_id: int) -> int:
        """Count total documents for a user."""
        result = await self.db.execute(
            select(func.count()).select_from(Document).where(Document.user_id == user_id)
        )
        return result.scalar_one()
