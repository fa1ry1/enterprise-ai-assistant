"""RAG service: orchestrates chunking, embedding, and FAISS storage.

Called after document upload to process documents into searchable
vector embeddings. Also handles retrieval: embedding a query and
searching FAISS for the most relevant chunks.
"""

import asyncio
from typing import List

from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from core.text_extractor import extract_text_with_pages
from models.document import Document
from models.document_chunk import DocumentChunk
from rag.chunker import chunk_pages, TextChunk
from rag.embedder import embed_texts, embed_query
from rag.vector_store import add_vectors, search_vectors, get_chunk_ids
from repositories.chunk_repository import DocumentChunkRepository


class RagService:
    """Handles the RAG pipeline: chunk -> embed -> store -> retrieve."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.chunk_repo = DocumentChunkRepository(db)

    async def process_document(self, document: Document) -> int:
        """Process a document through the RAG pipeline.

        1. Extract text with page numbers
        2. Chunk the text
        3. Generate embeddings
        4. Store vectors in FAISS
        5. Save chunk metadata to database

        Returns:
            Number of chunks created.
        """
        # Step 1: Extract text with pages
        pages = extract_text_with_pages(document.file_path, document.file_type)
        if not pages:
            return 0

        # Step 2: Chunk text (preserving page numbers)
        chunks = chunk_pages(pages)
        if not chunks:
            return 0

        # Step 3: Generate embeddings
        chunk_texts = [c.content for c in chunks]
        embeddings = await embed_texts(chunk_texts)

        # Step 4: Save chunks to database first (to get IDs)
        saved_chunks: list[DocumentChunk] = []
        for chunk in chunks:
            dc = DocumentChunk(
                document_id=document.id,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
                char_count=chunk.char_count,
                page_number=chunk.page_number,
                embedding_id=None,  # Will update after FAISS insertion
            )
            self.db.add(dc)
            saved_chunks.append(dc)
        await self.db.commit()
        for dc in saved_chunks:
            await self.db.refresh(dc)

        # Step 5: Add to FAISS (in a thread since it's synchronous)
        chunk_ids = [dc.id for dc in saved_chunks]
        embedding_ids = await asyncio.to_thread(
            add_vectors, document.user_id, embeddings, chunk_ids
        )

        # Step 6: Update chunks with embedding IDs
        for dc, emb_id in zip(saved_chunks, embedding_ids):
            dc.embedding_id = emb_id
        await self.db.commit()

        return len(chunks)

    async def retrieve_context(
        self, user_id: int, query: str, top_k: int = None
    ) -> list[dict]:
        """Retrieve relevant document chunks for a query.

        1. Embed the query
        2. Search FAISS for top-K chunks
        3. Load chunk + document metadata from database

        Returns:
            List of dicts with: chunk_id, content, page_number,
            document_id, document_name, score.
        """
        k = top_k or settings.RAG_TOP_K

        # Step 1: Embed query
        query_embedding = await embed_query(query)

        # Step 2: Search FAISS
        results = await asyncio.to_thread(
            search_vectors, user_id, query_embedding, k
        )

        if not results:
            return []

        # Step 3: Map embedding IDs to chunk IDs
        embedding_ids = [r[0] for r in results]
        scores = {r[0]: r[1] for r in results}
        chunk_ids = await asyncio.to_thread(get_chunk_ids, user_id, embedding_ids)

        # Step 4: Load chunks from database
        valid_ids = [cid for cid in chunk_ids if cid is not None]
        if not valid_ids:
            return []

        chunks = await self.chunk_repo.get_by_ids(valid_ids)

        # Step 5: Build response with document info
        context = []
        for chunk in chunks:
            # Load the document relationship
            await self.db.refresh(chunk, attribute_names=["document"])
            context.append({
                "chunk_id": chunk.id,
                "content": chunk.content,
                "page_number": chunk.page_number,
                "document_id": chunk.document_id,
                "document_name": chunk.document.original_filename if chunk.document else "Unknown",
                "score": scores.get(chunk.embedding_id, 0.0) if chunk.embedding_id else 0.0,
            })

        # Sort by score descending
        context.sort(key=lambda x: x["score"], reverse=True)
        return context

    async def delete_document_vectors(self, document: Document) -> None:
        """Delete all chunks for a document.

        Note: This doesn't rebuild the FAISS index. For production,
        you'd want to rebuild the index or use a removable index type.
        For now, chunks are removed from DB but FAISS index may have
        orphan vectors (this is acceptable for the portfolio scope).
        """
        await self.chunk_repo.delete_by_document_id(document.id)
