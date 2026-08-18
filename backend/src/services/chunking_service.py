"""
Document chunking service for RAG.
Splits documents into semantic chunks with overlap for optimal retrieval.
"""
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


class ChunkingService:
    """
    Split documents into chunks optimized for RAG retrieval.

    Uses token/word-based chunking with overlap to preserve context.
    Default: 1000 words per chunk with 200-word overlap.
    """

    def __init__(self, chunk_size: int = 100, overlap: int = 20):
        """
        Initialize chunking service.

        Args:
            chunk_size: Target number of words per chunk
            overlap: Number of words to overlap between consecutive chunks
        """
        if overlap >= chunk_size:
            raise ValueError("Overlap must be smaller than chunk_size")

        self.chunk_size = chunk_size
        self.overlap = overlap
        logger.info(f"ChunkingService initialized: chunk_size={chunk_size}, overlap={overlap}")

    async def chunk_document(
        self,
        text: str,
        document_id: str,
        metadata: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Split document text into overlapping chunks.

        Strategy:
        - Split text into words
        - Create chunks of `chunk_size` words
        - Overlap consecutive chunks by `overlap` words
        - Preserve metadata for each chunk

        Args:
            text: Full document text to chunk
            document_id: ID of the source document
            metadata: Additional metadata to attach to each chunk

        Returns:
            List of chunk dicts with structure:
            {
                "document_id": str,
                "chunk_index": int,
                "chunk_text": str,
                "metadata": dict (includes original metadata + chunk-specific info)
            }
        """
        if not text or not text.strip():
            logger.warning(f"Document {document_id} has no text to chunk")
            return []

        # Split into words (simple whitespace split)
        words = text.split()
        total_words = len(words)

        if total_words == 0:
            logger.warning(f"Document {document_id} has no words after splitting")
            return []

        chunks = []
        chunk_index = 0
        start_pos = 0

        while start_pos < total_words:
            # Calculate end position for this chunk
            end_pos = min(start_pos + self.chunk_size, total_words)

            # Extract chunk words
            chunk_words = words[start_pos:end_pos]
            chunk_text = ' '.join(chunk_words)

            # Build chunk metadata
            chunk_metadata = {
                **metadata,
                "chunk_word_count": len(chunk_words),
                "chunk_start_word": start_pos,
                "chunk_end_word": end_pos,
                "total_document_words": total_words
            }

            chunks.append({
                "document_id": document_id,
                "chunk_index": chunk_index,
                "chunk_text": chunk_text,
                "metadata": chunk_metadata
            })

            # Move to next chunk position (with overlap)
            # If this is the last chunk, break to avoid creating empty chunks
            if end_pos >= total_words:
                break

            start_pos = end_pos - self.overlap
            chunk_index += 1

        logger.info(
            f"Document {document_id} chunked into {len(chunks)} chunks "
            f"({total_words} total words)"
        )

        return chunks


def get_chunking_service(chunk_size: int = 1000, overlap: int = 200) -> ChunkingService:
    """
    Factory function to get a ChunkingService instance.

    Args:
        chunk_size: Words per chunk
        overlap: Words to overlap

    Returns:
        ChunkingService instance
    """
    return ChunkingService(chunk_size=chunk_size, overlap=overlap)
