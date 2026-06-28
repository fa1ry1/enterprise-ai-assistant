"""Pytest configuration shared across the backend test suite.

Environment variables are set BEFORE the application is imported so that the
Pydantic ``Settings`` singleton picks them up at import time. This keeps the
test run hermetic (isolated database + non-production secret).

Fixtures provided:
    client        — async HTTP client (httpx.AsyncClient + ASGITransport)
    auth_headers  — ``{"Authorization": "Bearer <token>"}`` for a registered test user
"""

import os
import sys
from pathlib import Path

# Make the backend root importable (e.g. ``from main import app``).
backend_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_root))

# --- Isolated test settings (must be set before importing the app) -------
# Use a dedicated test database file under backend/data/ so it is independent
# of the development database (app.db).  The path uses forward slashes so it
# works identically on Windows and Linux (CI runs on ubuntu-latest).
_test_db = backend_root / "data" / "test.db"
_test_db.parent.mkdir(parents=True, exist_ok=True)
os.environ.setdefault(
    "DATABASE_URL", f"sqlite+aiosqlite:///{_test_db.as_posix()}"
)
os.environ.setdefault("SECRET_KEY", "test-secret-key-not-for-production")
os.environ.setdefault("DEBUG", "True")
os.environ.setdefault(
    "CORS_ORIGINS", '["http://localhost:3000","http://localhost:5173"]'
)

import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from database.session import engine
from models.base import Base

# Import every model so that Base.metadata knows about all tables before
# create_all / drop_all is called in the _setup_database fixture below.
from models.user import User  # noqa: F401
from models.document import Document  # noqa: F401
from models.document_chunk import DocumentChunk  # noqa: F401
from models.conversation import Conversation, Message  # noqa: F401

from main import app

# ---------------------------------------------------------------------------
# Constants shared with the test modules.
# ---------------------------------------------------------------------------
API_PREFIX = "/api/v1"
TEST_EMAIL = "testuser@example.com"
TEST_PASSWORD = "TestPass123"
TEST_FULL_NAME = "Test User"


# ---------------------------------------------------------------------------
# Database lifecycle — autouse, function-scoped.
#
# httpx.ASGITransport does NOT run the FastAPI lifespan, so tables are never
# created automatically.  We create them before each test and drop them after
# so every test starts from a clean slate (e.g. test_duplicate_registration
# relies on an empty users table).
# ---------------------------------------------------------------------------
@pytest_asyncio.fixture(autouse=True)
async def _setup_database():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


# ---------------------------------------------------------------------------
# Async HTTP client — function-scoped.
# ---------------------------------------------------------------------------
@pytest_asyncio.fixture
async def client():
    """An async HTTP client backed by the FastAPI ASGI app.

    Tests use ``await client.get(...)`` / ``await client.post(...)`` etc.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# ---------------------------------------------------------------------------
# Authentication helper — function-scoped, depends on ``client``.
# ---------------------------------------------------------------------------
@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient):
    """Register a test user and return the Authorization header dict.

    Returns:
        ``{"Authorization": "Bearer <access_token>"}``
    """
    response = await client.post(
        f"{API_PREFIX}/auth/register",
        json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD,
            "full_name": TEST_FULL_NAME,
        },
    )
    assert response.status_code == 201, (
        f"Failed to register test user: {response.status_code} {response.text}"
    )
    access_token = response.json()["access_token"]
    return {"Authorization": f"Bearer {access_token}"}
