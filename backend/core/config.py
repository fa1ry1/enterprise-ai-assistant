"""Application configuration using Pydantic Settings.

All settings are loaded from environment variables or a .env file.
"""

from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """Application settings loaded from environment."""

    # App
    APP_NAME: str = "Enterprise AI Assistant"
    APP_VERSION: str = "0.4.0"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/app.db"

    # JWT
    SECRET_KEY: str = "dev-secret-key-change-in-production-use-a-long-random-string"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://localhost:8080",
    ]

    # Password hashing
    PWD_SCHEME: str = "bcrypt"

    # RAG: Chunking
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50

    # RAG: Retrieval
    RAG_TOP_K: int = 5

    # LLM (OpenAI-compatible API)
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.openai.com/v1"
    LLM_MODEL: str = "gpt-4o-mini"

    # Embeddings (OpenAI-compatible API)
    EMBEDDING_API_KEY: str = ""
    EMBEDDING_BASE_URL: str = ""
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    # When EMBEDDING_API_KEY is empty, a local hash-based fallback is used

    # Agent (LangGraph)
    AGENT_MAX_ITERATIONS: int = 5  # Max tool-calling loops to prevent infinite loops

    model_config = {
        "env_file": ".env",
        "case_sensitive": True,
    }


settings = Settings()
