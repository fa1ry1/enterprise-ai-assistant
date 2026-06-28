"""File storage utility for managing uploaded document files on disk.

Stores files under a configurable upload directory, organized by user ID.
Each file gets a unique stored filename (UUID + original extension) to
avoid collisions and path traversal issues.
"""

import os
import uuid
from pathlib import Path
from typing import Optional

from core.config import settings


# Allowed file extensions and their MIME types
ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB


def get_upload_dir() -> Path:
    """Return the root upload directory path."""
    upload_dir = Path(settings.DATABASE_URL.replace("sqlite+aiosqlite:///", "")).parent / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    return upload_dir


def get_user_upload_dir(user_id: int) -> Path:
    """Return the upload directory for a specific user."""
    user_dir = get_upload_dir() / str(user_id)
    user_dir.mkdir(parents=True, exist_ok=True)
    return user_dir


def generate_stored_filename(original_filename: str) -> str:
    """Generate a unique stored filename using UUID + original extension."""
    ext = get_file_extension(original_filename)
    return f"{uuid.uuid4().hex}.{ext}"


def get_file_extension(filename: str) -> str:
    """Extract the file extension (without dot, lowercase)."""
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


def is_allowed_extension(filename: str) -> bool:
    """Check if the file extension is in the allowed list."""
    ext = get_file_extension(filename)
    return ext in ALLOWED_EXTENSIONS


def save_file(file_path: Path, content: bytes) -> None:
    """Write file content to disk."""
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(file_path, "wb") as f:
        f.write(content)


def delete_file(file_path: str) -> bool:
    """Delete a file from disk. Returns True if deleted, False if not found."""
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            return True
        return False
    except OSError:
        return False


def get_file_size(file_path: str) -> int:
    """Get file size in bytes."""
    try:
        return os.path.getsize(file_path)
    except OSError:
        return 0
