"""Authentication service: registration, login, token management.

This is the core business logic layer for auth. It coordinates between
repositories (data access) and security utilities (password hashing, JWT).
"""

from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from core.exceptions import ConflictException, UnauthorizedException
from core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_password_hash,
    verify_password,
)
from models.user import User
from repositories.user_repository import UserRepository


class AuthService:
    """Handles user authentication and token operations."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)

    async def register(self, email: str, password: str, full_name: str | None = None) -> User:
        """Register a new user.

        Args:
            email: User's email address (must be unique).
            password: Plaintext password (will be hashed).
            full_name: Optional display name.

        Returns:
            The created User object.

        Raises:
            ConflictException: If the email is already registered.
        """
        if await self.user_repo.email_exists(email):
            raise ConflictException(f"Email '{email}' is already registered")

        user = User(
            email=email,
            password_hash=get_password_hash(password),
            full_name=full_name,
        )
        return await self.user_repo.create(user)

    async def login(self, email: str, password: str) -> dict:
        """Authenticate a user and return tokens.

        Args:
            email: User's email address.
            password: Plaintext password.

        Returns:
            Dict with access_token, refresh_token, token_type, and user.

        Raises:
            UnauthorizedException: If credentials are invalid.
        """
        user = await self.user_repo.get_by_email(email)

        if not user or not verify_password(password, user.password_hash):
            raise UnauthorizedException("Invalid email or password")

        if not user.is_active:
            raise UnauthorizedException("Account is disabled")

        token_data = {"sub": user.email, "user_id": user.id}
        access_token = create_access_token(token_data)
        refresh_token = create_refresh_token(token_data)

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": user.to_dict(),
        }

    async def refresh_access_token(self, refresh_token: str) -> dict:
        """Exchange a refresh token for a new access token.

        Args:
            refresh_token: A valid JWT refresh token.

        Returns:
            Dict with new access_token and token_type.

        Raises:
            UnauthorizedException: If the refresh token is invalid.
        """
        payload = decode_token(refresh_token)

        if not payload or payload.get("type") != "refresh":
            raise UnauthorizedException("Invalid refresh token")

        user_id = payload.get("user_id")
        user = await self.user_repo.get_by_id(user_id)

        if not user or not user.is_active:
            raise UnauthorizedException("User not found or disabled")

        token_data = {"sub": user.email, "user_id": user.id}
        new_access_token = create_access_token(token_data)
        new_refresh_token = create_refresh_token(token_data)

        return {
            "access_token": new_access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer",
            "user": user.to_dict(),
        }
