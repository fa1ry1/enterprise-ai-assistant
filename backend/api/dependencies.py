"""FastAPI dependencies for dependency injection.

Provides:
    get_current_user      — validates JWT and returns the User
    get_current_active_user — ensures the user is active
    get_optional_user     — returns User or None (for public endpoints)
"""

from fastapi import Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from core.exceptions import UnauthorizedException, ForbiddenException
from core.security import decode_token
from database.session import get_db
from models.user import User
from services.user_service import UserService


security_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Validate the JWT bearer token and return the authenticated user.

    Raises:
        UnauthorizedException: If token is missing, invalid, or user not found.
    """
    if credentials is None:
        raise UnauthorizedException("Authentication required")

    token = credentials.credentials
    payload = decode_token(token)

    if payload is None or payload.get("type") != "access":
        raise UnauthorizedException("Invalid or expired token")

    user_id = payload.get("user_id")
    if not user_id:
        raise UnauthorizedException("Invalid token payload")

    user_service = UserService(db)
    user = await user_service.get_user_by_id(user_id)

    if user is None:
        raise UnauthorizedException("User not found")

    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Ensure the current user is active.

    Raises:
        ForbiddenException: If the user account is disabled.
    """
    if not current_user.is_active:
        raise ForbiddenException("Account is disabled")
    return current_user


async def get_optional_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    """Return the current user if authenticated, None otherwise.

    Use this for endpoints that work for both authenticated and anonymous users.
    """
    if credentials is None:
        return None

    token = credentials.credentials
    payload = decode_token(token)

    if payload is None or payload.get("type") != "access":
        return None

    user_id = payload.get("user_id")
    if not user_id:
        return None

    user_service = UserService(db)
    return await user_service.get_user_by_id(user_id)
