"""Custom exception hierarchy for the application.

These exceptions are caught by middleware in main.py and converted
into structured JSON error responses.
"""

from fastapi import HTTPException, status


class AppException(HTTPException):
    """Base application exception with a structured error code."""

    def __init__(
        self,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        error_code: str = "INTERNAL_ERROR",
        message: str = "An unexpected error occurred",
    ):
        self.error_code = error_code
        self.message = message
        super().__init__(status_code=status_code, detail=message)


class NotFoundException(AppException):
    """Resource not found (404)."""

    def __init__(self, resource: str = "Resource", id: int | str = ""):
        message = f"{resource} with id {id} not found" if id else f"{resource} not found"
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="NOT_FOUND",
            message=message,
        )


class ConflictException(AppException):
    """Resource conflict — e.g., duplicate email (409)."""

    def __init__(self, message: str = "Resource already exists"):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            error_code="CONFLICT",
            message=message,
        )


class UnauthorizedException(AppException):
    """Authentication failure (401)."""

    def __init__(self, message: str = "Not authenticated"):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="UNAUTHORIZED",
            message=message,
        )


class ForbiddenException(AppException):
    """Authorization failure — insufficient permissions (403)."""

    def __init__(self, message: str = "Insufficient permissions"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            error_code="FORBIDDEN",
            message=message,
        )


class ValidationException(AppException):
    """Request validation error (422)."""

    def __init__(self, message: str = "Validation error"):
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error_code="VALIDATION_ERROR",
            message=message,
        )
