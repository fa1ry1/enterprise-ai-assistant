"""User service: user profile and account management."""

from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from core.security import get_password_hash, verify_password
from core.exceptions import NotFoundException, ValidationException
from models.user import User
from repositories.user_repository import UserRepository


class UserService:
    """Handles user profile operations."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)

    async def get_user_by_id(self, user_id: int) -> User:
        """Get a user by ID. Raises NotFoundException if not found."""
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise NotFoundException("User", user_id)
        return user

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Get a user by email."""
        return await self.user_repo.get_by_email(email)

    async def update_profile(
        self,
        user_id: int,
        full_name: Optional[str] = None,
        current_password: Optional[str] = None,
        new_password: Optional[str] = None,
    ) -> User:
        """Update user profile (name and/or password).

        Args:
            user_id: The user's ID.
            full_name: New display name (optional).
            current_password: Required if changing password.
            new_password: New password (requires current_password).

        Returns:
            Updated User object.

        Raises:
            NotFoundException: If user not found.
            ValidationException: If password change is attempted without current_password.
        """
        user = await self.get_user_by_id(user_id)

        if full_name is not None:
            user.full_name = full_name

        if new_password is not None:
            if not current_password:
                raise ValidationException("Current password is required to set a new password")
            if not verify_password(current_password, user.password_hash):
                raise ValidationException("Current password is incorrect")
            user.password_hash = get_password_hash(new_password)

        return await self.user_repo.update(user)
