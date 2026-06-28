"""System endpoints: health checks and metrics.

GET /health       — Liveness probe (returns 200 if process is running)
GET /health/ready — Readiness probe (checks database connectivity)
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from api.schemas.common_schema import HealthResponse
from core.config import settings
from database.session import get_db


router = APIRouter(tags=["System"])


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Liveness probe",
    description="Returns 200 if the process is running. Does not check dependencies.",
)
async def health_check() -> HealthResponse:
    """Liveness probe."""
    return HealthResponse(status="healthy", version=settings.APP_VERSION)


@router.get(
    "/health/ready",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Readiness probe",
    description="Returns 200 if the service is ready to accept requests (database reachable).",
)
async def readiness_check(
    db: AsyncSession = Depends(get_db),
) -> HealthResponse:
    """Readiness probe — checks database connectivity."""
    try:
        await db.execute(text("SELECT 1"))
        return HealthResponse(status="ready", version=settings.APP_VERSION)
    except Exception as e:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Service not ready: {str(e)}",
        )
