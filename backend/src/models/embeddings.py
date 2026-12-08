"""
Embeddings Service for Semantic Search and Document Similarity.
Generates vector embeddings using Gemini and manages Pinecone vector store.
Based on: Database and Vector Store Optimization.md
"""

import asyncio
import hashlib
import logging
from typing import List, Optional, Dict, Any, Tuple
from functools import lru_cache

import google.generativeai as genai

from ..config.settings import get_settings, Settings
from ..utils.cache import get_cache

logger = logging.getLogger(__name__)


class EmbeddingsService:
    """
    Vector embeddings service for document semantic search.

    Features:
    - Gemini text-embedding-004 model integration
    - Pinecone vector store management
    - Embedding caching for deduplication
    - Batch processing with rate limiting
    - Hybrid search (dense + sparse)
    """

    _instance: Optional['EmbeddingsService'] = None

    # Embedding dimensions for text-embedding-004
    EMBEDDING_DIMENSIONS = 768

    # Task types for different use cases
    TASK_TYPES = {
        "document": "retrieval_document",
        "query": "retrieval_query",
        "similarity": "semantic_similarity",
        "classification": "classification",
        "clustering": "clustering"
    }

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self.settings = get_settings()

        # Configure Gemini
        genai.configure(api_key=self.settings.GEMINI_API_KEY)
        self._model_name = f"models/{self.settings.GEMINI_EMBEDDING_MODEL}"

        # Initialize Pinecone client (lazy loading)
        self._pinecone_index = None

        # Metrics
        self._embedding_count = 0
        self._cache_hits = 0

        self._initialized = True
        logger.info(f"EmbeddingsService initialized with model: {self._model_name}")

    async def generate_embedding(
        self,
        text: str,
        task_type: str = "retrieval_document",
        use_cache: bool = True
    ) -> List[float]:
        """
        Generate embedding vector for a single text.

        Args:
            text: Input text to embed
            task_type: Type of embedding task (affects vector optimization)
            use_cache: Whether to check/use cache

        Returns:
            List of floats representing the embedding vector
        """
        # Check cache first
        if use_cache:
            cache_key = self._get_cache_key(text, task_type)
            cache = get_cache()  # ✅ FIX: Don't await - returns instance directly
            cached = await cache.get(cache_key)  # ✅ Await the cache method
            if cached:
                self._cache_hits += 1
                logger.debug(f"Embedding cache hit for text hash: {cache_key[:16]}")
                return cached

        # Truncate text if too long (model limit ~8000 tokens)
        max_chars = 25000  # ~6000 tokens
        if len(text) > max_chars:
            text = text[:max_chars]
            logger.warning(f"Text truncated to {max_chars} chars for embedding")

        try:
            # Generate embedding using Gemini with explicit 768 dimensionality
            result = await asyncio.to_thread(
                genai.embed_content,
                model=self._model_name,
                content=text,
                task_type=task_type,
                output_dimensionality=self.EMBEDDING_DIMENSIONS
            )

            embedding = result['embedding']
            self._embedding_count += 1

            # Cache the result
            if use_cache:
                cache = get_cache()  # ✅ FIX: Don't await - returns instance directly
                await cache.set(cache_key, embedding, ttl=86400)  # ✅ Await the cache method

            return embedding

        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            raise

    async def generate_embeddings_batch(
        self,
        texts: List[str],
        task_type: str = "retrieval_document",
        batch_size: int = 10,
        use_cache: bool = True
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts with batching.

        Args:
            texts: List of texts to embed
            task_type: Type of embedding task
            batch_size: Number of texts per batch
            use_cache: Whether to use caching

        Returns:
            List of embedding vectors
        """
        embeddings = []
        cache = get_cache() if use_cache else None  # ✅ FIX: Don't await - get_cache() returns instance directly

        # Check cache for all texts first
        uncached_indices = []
        uncached_texts = []

        for i, text in enumerate(texts):
            if use_cache and cache:
                cache_key = self._get_cache_key(text, task_type)
                cached = await cache.get(cache_key)  # ✅ Await the cache.get() method, not get_cache()
                if cached:
                    embeddings.append((i, cached))
                    self._cache_hits += 1
                else:
                    uncached_indices.append(i)
                    uncached_texts.append(text)
            else:
                uncached_indices.append(i)
                uncached_texts.append(text)

        # Generate embeddings for uncached texts
        if uncached_texts:
            logger.info(f"Generating embeddings for {len(uncached_texts)} texts (cached: {len(embeddings)})")

            for batch_start in range(0, len(uncached_texts), batch_size):
                batch_end = min(batch_start + batch_size, len(uncached_texts))
                batch_texts = uncached_texts[batch_start:batch_end]
                batch_indices = uncached_indices[batch_start:batch_end]

                # Generate batch embeddings concurrently
                tasks = [
                    self.generate_embedding(text, task_type, use_cache=False)
                    for text in batch_texts
                ]
                batch_embeddings = await asyncio.gather(*tasks, return_exceptions=True)

                # Process results
                for idx, embedding in zip(batch_indices, batch_embeddings):
                    if isinstance(embedding, Exception):
                        logger.error(f"Failed to generate embedding for text {idx}: {embedding}")
                        # Use zero vector as fallback
                        embedding = [0.0] * self.EMBEDDING_DIMENSIONS

                    embeddings.append((idx, embedding))

                    # Cache individual embeddings
                    if use_cache and not isinstance(embedding, Exception):
                        cache_key = self._get_cache_key(texts[idx], task_type)
                        await cache.set(cache_key, embedding, ttl=86400)

                # Small delay between batches for rate limiting
                if batch_end < len(uncached_texts):
                    await asyncio.sleep(0.1)

        # Sort by original index and return embeddings only
        embeddings.sort(key=lambda x: x[0])
        return [emb for _, emb in embeddings]

    async def generate_query_embedding(self, query: str) -> List[float]:
        """
        Generate embedding optimized for search queries.

        Args:
            query: Search query text

        Returns:
            Query embedding vector
        """
        return await self.generate_embedding(
            text=query,
            task_type=self.TASK_TYPES["query"],
            use_cache=True
        )

    async def generate_document_embedding(self, document_text: str) -> List[float]:
        """
        Generate embedding optimized for document storage.

        Args:
            document_text: Document text to embed

        Returns:
            Document embedding vector
        """
        return await self.generate_embedding(
            text=document_text,
            task_type=self.TASK_TYPES["document"],
            use_cache=True
        )

    # ==================== Pinecone Vector Store Operations ====================

    @property
    def pinecone_index(self):
        """Lazy-load Pinecone index."""
        if self._pinecone_index is None and self.settings.PINECONE_API_KEY:
            try:
                from pinecone import Pinecone

                pc = Pinecone(api_key=self.settings.PINECONE_API_KEY)
                self._pinecone_index = pc.Index(self.settings.PINECONE_INDEX_NAME)
                logger.info(f"Connected to Pinecone index: {self.settings.PINECONE_INDEX_NAME}")
            except Exception as e:
                logger.warning(f"Pinecone connection failed: {e}")

        return self._pinecone_index

    async def upsert_document(
        self,
        document_id: str,
        text: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Upsert document embedding to Pinecone.

        Args:
            document_id: Unique document identifier
            text: Document text to embed
            metadata: Additional metadata to store

        Returns:
            Success status
        """
        if not self.pinecone_index:
            logger.warning("Pinecone not configured, skipping upsert")
            return False

        try:
            # Generate embedding
            embedding = await self.generate_document_embedding(text)

            # Prepare metadata
            doc_metadata = metadata or {}
            doc_metadata.update({
                "document_id": document_id,  # Ensure document_id is always in metadata
                "text_preview": text[:500],  # Store preview for retrieval
                "text_length": len(text),
                "embedding_model": self.settings.GEMINI_EMBEDDING_MODEL
            })

            # Upsert to Pinecone
            await asyncio.to_thread(
                self.pinecone_index.upsert,
                vectors=[{
                    "id": document_id,
                    "values": embedding,
                    "metadata": doc_metadata
                }]
            )

            logger.info(f"Upserted document {document_id} to Pinecone")
            return True

        except Exception as e:
            logger.error(f"Failed to upsert document {document_id}: {e}")
            return False

    async def upsert_documents_batch(
        self,
        documents: List[Dict[str, Any]],
        batch_size: int = 100
    ) -> Tuple[int, int]:
        """
        Batch upsert multiple documents to Pinecone.

        Args:
            documents: List of dicts with 'id', 'text', and optional 'metadata'
            batch_size: Number of documents per batch

        Returns:
            Tuple of (successful_count, failed_count)
        """
        if not self.pinecone_index:
            logger.warning("Pinecone not configured")
            return 0, len(documents)

        # Generate all embeddings first
        texts = [doc.get("text", "") for doc in documents]
        embeddings = await self.generate_embeddings_batch(texts)

        success_count = 0
        fail_count = 0

        # Batch upsert to Pinecone
        for batch_start in range(0, len(documents), batch_size):
            batch_end = min(batch_start + batch_size, len(documents))
            batch_docs = documents[batch_start:batch_end]
            batch_embeddings = embeddings[batch_start:batch_end]

            vectors = []
            for doc, embedding in zip(batch_docs, batch_embeddings):
                metadata = doc.get("metadata", {})
                metadata.update({
                    "document_id": doc["id"],  # Ensure document_id is in metadata
                    "text_preview": doc.get("text", "")[:500],
                    "text_length": len(doc.get("text", ""))
                })

                vectors.append({
                    "id": doc["id"],
                    "values": embedding,
                    "metadata": metadata
                })

            try:
                await asyncio.to_thread(
                    self.pinecone_index.upsert,
                    vectors=vectors
                )
                success_count += len(vectors)
            except Exception as e:
                logger.error(f"Batch upsert failed: {e}")
                fail_count += len(vectors)

        logger.info(f"Batch upsert complete: {success_count} success, {fail_count} failed")
        return success_count, fail_count

    async def search(
        self,
        query: str,
        top_k: int = 10,
        filters: Optional[Dict[str, Any]] = None,
        include_metadata: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Semantic search using query embedding.

        Args:
            query: Search query text
            top_k: Number of results to return
            filters: Pinecone metadata filters
            include_metadata: Whether to include metadata in results

        Returns:
            List of search results with scores and metadata
        """
        if not self.pinecone_index:
            logger.warning("Pinecone not configured")
            return []

        try:
            # Generate query embedding (optimized for retrieval)
            query_embedding = await self.generate_query_embedding(query)

            # Search Pinecone
            results = await asyncio.to_thread(
                self.pinecone_index.query,
                vector=query_embedding,
                top_k=top_k,
                filter=filters,
                include_metadata=include_metadata
            )

            # Format results
            search_results = []
            for match in results.get("matches", []):
                result = {
                    "id": match["id"],  # Vector ID (e.g., "doc_id:chunk:0")
                    "document_id": match["id"],  # Keep for backward compatibility
                    "score": match["score"],
                }
                if include_metadata and "metadata" in match:
                    result["metadata"] = match["metadata"]
                    result["snippet"] = match["metadata"].get("text_preview", "")
                    result["text"] = match["metadata"].get("text_preview", "")  # For RAG context building

                search_results.append(result)

            logger.info(f"Search returned {len(search_results)} results for query: {query[:50]}...")
            return search_results

        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []

    async def find_similar(
        self,
        document_id: str,
        top_k: int = 5,
        exclude_self: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Find documents similar to a given document.

        Args:
            document_id: Source document ID
            top_k: Number of similar documents to return
            exclude_self: Whether to exclude the source document

        Returns:
            List of similar documents with scores
        """
        if not self.pinecone_index:
            return []

        try:
            # Fetch source document's embedding
            fetch_result = await asyncio.to_thread(
                self.pinecone_index.fetch,
                ids=[document_id]
            )

            if document_id not in fetch_result.get("vectors", {}):
                logger.warning(f"Document {document_id} not found in index")
                return []

            source_embedding = fetch_result["vectors"][document_id]["values"]

            # Search for similar documents
            k = top_k + 1 if exclude_self else top_k
            results = await asyncio.to_thread(
                self.pinecone_index.query,
                vector=source_embedding,
                top_k=k,
                include_metadata=True
            )

            # Format and filter results
            similar_docs = []
            for match in results.get("matches", []):
                if exclude_self and match["id"] == document_id:
                    continue

                similar_docs.append({
                    "document_id": match["id"],
                    "score": match["score"],
                    "metadata": match.get("metadata", {})
                })

                if len(similar_docs) >= top_k:
                    break

            return similar_docs

        except Exception as e:
            logger.error(f"Find similar failed: {e}")
            return []

    async def delete_document(self, document_id: str) -> bool:
        """Delete document from vector store."""
        if not self.pinecone_index:
            return False

        try:
            await asyncio.to_thread(
                self.pinecone_index.delete,
                ids=[document_id]
            )
            logger.info(f"Deleted document {document_id} from Pinecone")
            return True
        except Exception as e:
            logger.error(f"Delete failed: {e}")
            return False

    async def delete_documents_batch(self, document_ids: List[str]) -> int:
        """Delete multiple documents from vector store."""
        if not self.pinecone_index:
            return 0

        try:
            await asyncio.to_thread(
                self.pinecone_index.delete,
                ids=document_ids
            )
            logger.info(f"Deleted {len(document_ids)} documents from Pinecone")
            return len(document_ids)
        except Exception as e:
            logger.error(f"Batch delete failed: {e}")
            return 0

    async def delete_document_vectors(self, document_id: str) -> bool:
        """
        Delete all vectors for a document (for re-indexing).
        This deletes vectors with IDs starting with document_id:chunk:
        
        Args:
            document_id: Document UUID
            
        Returns:
            bool: Success status
        """
        if not self.pinecone_index:
            logger.warning("Pinecone index not available for vector deletion")
            return False
            
        try:
            # Use delete with filter to remove all chunks for this document
            # Vector IDs follow pattern: {document_id}:chunk:{chunk_index}
            await asyncio.to_thread(
                self.pinecone_index.delete,
                filter={"document_id": document_id}
            )
            logger.info(f"Deleted all vectors for document {document_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting vectors for document {document_id}: {e}")
            return False

    # ==================== Utility Methods ====================

    def _get_cache_key(self, text: str, task_type: str) -> str:
        """Generate cache key for embedding."""
        text_hash = hashlib.sha256(text.encode()).hexdigest()[:32]
        return f"emb:{task_type}:{text_hash}"

    async def compute_similarity(
        self,
        text1: str,
        text2: str
    ) -> float:
        """
        Compute cosine similarity between two texts.

        Args:
            text1: First text
            text2: Second text

        Returns:
            Similarity score between 0 and 1
        """
        # Generate embeddings with similarity task type
        embeddings = await self.generate_embeddings_batch(
            [text1, text2],
            task_type=self.TASK_TYPES["similarity"]
        )

        # Compute cosine similarity
        import math

        vec1, vec2 = embeddings[0], embeddings[1]
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = math.sqrt(sum(a * a for a in vec1))
        norm2 = math.sqrt(sum(b * b for b in vec2))

        if norm1 == 0 or norm2 == 0:
            return 0.0

        similarity = dot_product / (norm1 * norm2)
        return max(0.0, min(1.0, similarity))  # Clamp to [0, 1]

    def get_metrics(self) -> Dict[str, Any]:
        """Get service metrics."""
        return {
            "total_embeddings_generated": self._embedding_count,
            "cache_hits": self._cache_hits,
            "cache_hit_rate": self._cache_hits / max(1, self._embedding_count + self._cache_hits),
            "model": self.settings.GEMINI_EMBEDDING_MODEL,
            "dimensions": self.EMBEDDING_DIMENSIONS,
            "pinecone_connected": self.pinecone_index is not None
        }


@lru_cache()
def get_embeddings_service() -> EmbeddingsService:
    """Get singleton embeddings service instance."""
    return EmbeddingsService()
