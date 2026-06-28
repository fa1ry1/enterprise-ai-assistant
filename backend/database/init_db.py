"""Database initialization script.

Run this once to create all tables (development convenience).
In production, use Alembic migrations instead:
    alembic upgrade head

Usage:
    python -m database.init_db
"""

import asyncio
import os
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncEngine

from database.session import engine
from models.base import Base

# Import all models so they are registered on the Base metadata
from models.user import User  # noqa: F401


async def init_db() -> None:
    """Create all tables defined on Base.metadata."""
    # Ensure the data directory exists for SQLite
    if "sqlite" in str(engine.url):
        db_path = str(engine.url).replace("sqlite+aiosqlite:///", "")
        db_dir = os.path.dirname(db_path)
        if db_dir:
            Path(db_dir).mkdir(parents=True, exist_ok=True)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Database tables created successfully.")


async def drop_db() -> None:
    """Drop all tables (useful for development reset)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    print("Database tables dropped.")


if __name__ == "__main__":
    asyncio.run(init_db())
