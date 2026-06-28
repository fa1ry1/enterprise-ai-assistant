"""Text chunker for RAG document processing.

Splits extracted text into overlapping chunks suitable for embedding.
Supports page-aware chunking to preserve page number metadata
for source citations.
"""

from dataclasses import dataclass

from core.config import settings
from core.text_extractor import PageContent


@dataclass
class TextChunk:
    """A chunk of text with metadata for source citation."""
    content: str
    chunk_index: int
    page_number: int | None = None
    char_count: int = 0


def chunk_text(text: str, chunk_size: int = None, overlap: int = None) -> list[TextChunk]:
    """Split text into overlapping chunks.

    Args:
        text: The full text to chunk.
        chunk_size: Target characters per chunk. Defaults to settings.CHUNK_SIZE.
        overlap: Character overlap between adjacent chunks. Defaults to settings.CHUNK_OVERLAP.

    Returns:
        List of TextChunk objects.
    """
    if not text or not text.strip():
        return []

    size = chunk_size or settings.CHUNK_SIZE
    ov = overlap or settings.CHUNK_OVERLAP
    if ov >= size:
        ov = size // 4

    chunks = []
    start = 0
    idx = 0

    while start < len(text):
        end = min(start + size, len(text))

        # Try to break at a sentence or paragraph boundary
        if end < len(text):
            # Look for the last period/newline within the last 20% of the chunk
            search_start = start + int(size * 0.8)
            boundary = -1
            for i in range(end, search_start, -1):
                if text[i - 1] in ".!?\n":
                    boundary = i
                    break
            if boundary > 0:
                end = boundary

        chunk_text_str = text[start:end].strip()
        if chunk_text_str:
            chunks.append(TextChunk(
                content=chunk_text_str,
                chunk_index=idx,
                page_number=None,
                char_count=len(chunk_text_str),
            ))
            idx += 1

        if end >= len(text):
            break
        start = end - ov

    return chunks


def chunk_pages(
    pages: list[PageContent],
    chunk_size: int = None,
    overlap: int = None,
) -> list[TextChunk]:
    """Chunk page-aware text, preserving page numbers for citations.

    Args:
        pages: List of PageContent objects from text extraction.
        chunk_size: Target characters per chunk.
        overlap: Character overlap between chunks.

    Returns:
        List of TextChunk objects with page_number set.
    """
    if not pages:
        return []

    size = chunk_size or settings.CHUNK_SIZE
    ov = overlap or settings.CHUNK_OVERLAP

    all_chunks = []
    global_idx = 0

    for page in pages:
        if not page.text or not page.text.strip():
            continue

        page_chunks = chunk_text(page.text, chunk_size=size, overlap=ov)
        for chunk in page_chunks:
            chunk.chunk_index = global_idx
            chunk.page_number = page.page_number
            all_chunks.append(chunk)
            global_idx += 1

    return all_chunks
