"""Conversation repository: data access for Conversation and Message models."""

from typing import Optional, Sequence

from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.conversation import Conversation, Message
from repositories.base_repository import BaseRepository


class ConversationRepository(BaseRepository[Conversation]):
    """Repository for Conversation operations."""

    def __init__(self, db: AsyncSession):
        super().__init__(Conversation, db)

    async def get_by_user_id(
        self, user_id: int, skip: int = 0, limit: int = 50
    ) -> Sequence[Conversation]:
        """Get all conversations for a user, newest first."""
        result = await self.db.execute(
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(desc(Conversation.created_at))
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def get_by_id_and_user(self, conv_id: int, user_id: int) -> Optional[Conversation]:
        """Get a conversation by ID, ensuring it belongs to the user."""
        result = await self.db.execute(
            select(Conversation).where(
                Conversation.id == conv_id,
                Conversation.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()


class MessageRepository(BaseRepository[Message]):
    """Repository for Message operations."""

    def __init__(self, db: AsyncSession):
        super().__init__(Message, db)

    async def get_by_conversation_id(self, conversation_id: int) -> Sequence[Message]:
        """Get all messages in a conversation, ordered by time."""
        result = await self.db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at)
        )
        return result.scalars().all()

    async def get_recent(self, conversation_id: int, limit: int = 10) -> Sequence[Message]:
        """Get the most recent messages in a conversation."""
        result = await self.db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        messages = result.scalars().all()
        return list(reversed(messages))  # Return in chronological order
