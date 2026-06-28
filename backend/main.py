"""Enterprise AI Assistant — FastAPI Application Entry Point

Run development server:
    uvicorn main:app --reload --host 0.0.0.0 --port 8000

Or use the Makefile:
    make dev
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.v1 import auth as auth_router
from api.v1 import system as system_router
from api.v1 import documents as documents_router
from api.v1 import chat as chat_router
from api.v1 import agent as agent_router
from core.config import settings
from core.exceptions import AppException


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown events."""
    # Startup: ensure data directory exists for SQLite
    if "sqlite" in settings.DATABASE_URL:
        db_path = settings.DATABASE_URL.replace("sqlite+aiosqlite:///", "")
        db_dir = Path(db_path).parent
        db_dir.mkdir(parents=True, exist_ok=True)

    # Import Base and all models so create_all picks them up
    from database.session import engine
    from models.base import Base
    from models.user import User  # noqa: F401
    from models.document import Document  # noqa: F401
    from models.document_chunk import DocumentChunk  # noqa: F401
    from models.conversation import Conversation, Message  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    print(f"🚀 {settings.APP_NAME} v{settings.APP_VERSION} started")
    print(f"📚 API Docs: http://localhost:8000{settings.API_V1_PREFIX}/docs")

    yield

    # Shutdown
    print(f"👋 {settings.APP_NAME} shutting down...")


app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "An enterprise-grade RAG application with AI agent.\n\n"
        "## Features\n"
        "- JWT Authentication\n"
        "- Document management with text extraction\n"
        "- RAG engine (FAISS, chunking, embeddings)\n"
        "- Chat with streaming SSE responses\n"
        "- AI Agent (LangGraph) with tools: weather, time, calculator, RAG\n"
        "- Clean layered architecture (API → Services → Repositories → Database)\n\n"
        "## Architecture\n"
        "Built with FastAPI, SQLAlchemy, LangGraph, and Pydantic."
    ),
    version=settings.APP_VERSION,
    docs_url=f"{settings.API_V1_PREFIX}/docs",
    redoc_url=f"{settings.API_V1_PREFIX}/redoc",
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Exception handler
# ---------------------------------------------------------------------------

from fastapi import Request
from fastapi.responses import JSONResponse


@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    """Convert AppException into a structured JSON error response."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.error_code,
                "message": exc.message,
                "status_code": exc.status_code,
            }
        },
    )


# ---------------------------------------------------------------------------
# Register routers
# ---------------------------------------------------------------------------

from fastapi import APIRouter

api_router = APIRouter(prefix=settings.API_V1_PREFIX)
api_router.include_router(auth_router.router)
api_router.include_router(system_router.router)
api_router.include_router(documents_router.router)
api_router.include_router(chat_router.router)
api_router.include_router(agent_router.router)

app.include_router(api_router)


# ---------------------------------------------------------------------------
# Root endpoint
# ---------------------------------------------------------------------------

@app.get("/", tags=["Root"])
async def root():
    """Root endpoint — redirects to API docs."""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": f"{settings.API_V1_PREFIX}/docs",
        "health": f"{settings.API_V1_PREFIX}/health",
    }
