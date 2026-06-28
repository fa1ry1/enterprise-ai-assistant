"""Authentication endpoints: register, login, refresh, profile.

POST   /auth/register  — Create a new account
POST   /auth/login      — Authenticate and get tokens
POST   /auth/refresh    — Exchange refresh token for new access token
GET    /auth/me         — Get current user profile
PUT    /auth/me         — Update profile (name, password)
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies import get_current_active_user
from api.schemas.auth_schema import (
    AuthResponse,
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
    UpdateProfileRequest,
    UserResponse,
)
from core.config import settings
from database.session import get_db
from models.user import User
from services.auth_service import AuthService
from services.user_service import UserService


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="Create a new user account. Returns access and refresh tokens.",
)
async def register(
    request: RegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    """Register a new user account."""
    service = AuthService(db)
    user = await service.register(
        email=request.email,
        password=request.password,
        full_name=request.full_name,
    )

    token_data = {"sub": user.email, "user_id": user.id}
    from core.security import create_access_token, create_refresh_token

    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    return AuthResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user.to_dict()),
    )


@router.post(
    "/login",
    response_model=AuthResponse,
    summary="Login",
    description="Authenticate with email and password. Returns access and refresh tokens.",
)
async def login(
    request: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    """Login with email and password."""
    service = AuthService(db)
    result = await service.login(
        email=request.email,
        password=request.password,
    )

    return AuthResponse(
        access_token=result["access_token"],
        refresh_token=result["refresh_token"],
        token_type=result["token_type"],
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(result["user"]),
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh access token",
    description="Exchange a valid refresh token for a new access token.",
)
async def refresh_token(
    request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Refresh the access token using a refresh token."""
    service = AuthService(db)
    result = await service.refresh_access_token(request.refresh_token)

    return TokenResponse(
        access_token=result["access_token"],
        refresh_token=result["refresh_token"],
        token_type=result["token_type"],
        user=UserResponse.model_validate(result["user"]),
    )


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user",
    description="Get the authenticated user's profile information.",
)
async def get_me(
    current_user: User = Depends(get_current_active_user),
) -> UserResponse:
    """Get current user profile."""
    return UserResponse.model_validate(current_user.to_dict())


@router.put(
    "/me",
    response_model=UserResponse,
    summary="Update profile",
    description="Update the current user's profile (full name and/or password).",
)
async def update_me(
    request: UpdateProfileRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Update current user profile."""
    service = UserService(db)
    user = await service.update_profile(
        user_id=current_user.id,
        full_name=request.full_name,
        current_password=request.current_password,
        new_password=request.new_password,
    )
    return UserResponse.model_validate(user.to_dict())
