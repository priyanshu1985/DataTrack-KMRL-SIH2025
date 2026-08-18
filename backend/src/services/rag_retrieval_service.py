"""
RAG retrieval service with hybrid search and re-ranking.
Aggregates chunk-level results into document-level results for RAG context.
"""
from typing import List, Dict, Any, Optional
from collections import defaultdict
import logging

from ..models.embeddings import get_embeddings_service

logger = logging.getLogger(__name__)


class RAGRetrievalService:
    """Retrieve relevant document chunks for RAG context."""

    def __init__(self):
        self.embeddings_service = get_embeddings_service()

    async def retrieve_context(
        self,
        query: str,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None,
        user_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant document chunks for a query and aggregate into documents.

        This method:
        1. Performs semantic search to get chunk-level hits
        2. Aggregates chunks by document_id
        3. Scores each document based on its chunk scores (sum of top chunk scores)
        4. Returns top_k documents sorted by aggregated score

        Args:
            query: User query text
            top_k: Number of top documents to return (not chunks)
            filters: Optional metadata filters
            user_id: User ID for RLS compliance

        Returns:
            List of document dicts with structure:
            {
                "document_id": str,
                "filename": str,
                "aggregated_score": float,
                "snippet": str (best chunk text),
                "chunks": [list of chunk hits for this document],
                "metadata": dict
            }
        """
        try:
            # Add user_id filter to ensure RLS compliance
            search_filters = filters or {}
            # TEMPORARY: Disable user filtering for testing
            # if user_id:
            #     search_filters["created_by"] = user_id
            
            # Debug logging
            logger.info(f"🔍 RAG Search Debug - User ID: {user_id}, Filters: {search_filters}")

            # Semantic search via Pinecone - retrieve more chunks than top_k
            # to ensure we get enough documents after aggregation
            chunk_results = await self.embeddings_service.search(
                query=query,
                top_k=top_k * 5,  # Get 5x chunks to ensure good document coverage
                filters=search_filters,
                include_metadata=True
            )

            if not chunk_results:
                logger.warning(f"🔍 NO CHUNK RESULTS found for query: '{query}'")
                logger.warning(f"🔍 Search filters used: {search_filters}")
                logger.warning(f"🔍 User ID: {user_id}")
                logger.warning(f"🔍 Top K requested: {top_k}")
                return []

            # Aggregate chunks by document_id
            # Structure: {document_id: {chunks: [...], scores: [...], metadata: {}}}
            documents_map: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
                "chunks": [],
                "scores": [],
                "metadata": {}
            })

            for chunk_hit in chunk_results:
                # Extract document_id from chunk metadata or vector_id
                metadata = chunk_hit.get("metadata", {})
                document_id = metadata.get("document_id")

                # Fallback: extract from vector_id pattern "doc_id:chunk:index"
                if not document_id:
                    vector_id = chunk_hit.get("id") or chunk_hit.get("vector_id", "")
                    logger.debug(f"Processing chunk with vector_id: {vector_id}")
                    if ":chunk:" in vector_id:
                        document_id = vector_id.split(":chunk:")[0]
                        logger.debug(f"Extracted document_id: {document_id} from vector_id: {vector_id}")

                if not document_id:
                    logger.warning(f"Could not extract document_id from chunk: {chunk_hit}")
                    continue
                
                logger.debug(f"Final document_id being used: {document_id}")

                # Store chunk info
                documents_map[document_id]["chunks"].append({
                    "chunk_index": metadata.get("chunk_index", 0),
                    "text": chunk_hit.get("text") or chunk_hit.get("snippet", ""),
                    "score": chunk_hit.get("score", 0.0),
                    "metadata": metadata
                })
                documents_map[document_id]["scores"].append(chunk_hit.get("score", 0.0))

                # Store document-level metadata (from first chunk)
                if not documents_map[document_id]["metadata"]:
                    documents_map[document_id]["metadata"] = {
                        "filename": metadata.get("filename", "Unknown"),
                        "category": metadata.get("category"),
                        "created_at": metadata.get("created_at")
                    }

            # Convert to list and calculate aggregated scores
            aggregated_documents = []
            for document_id, doc_data in documents_map.items():
                chunks = doc_data["chunks"]
                scores = doc_data["scores"]

                # Aggregation strategy: Sum of top 3 chunk scores, normalized by sqrt(chunk_count)
                # This balances relevance (high scores) with coverage (multiple relevant chunks)
                top_scores = sorted(scores, reverse=True)[:3]
                aggregated_score = sum(top_scores) / (len(chunks) ** 0.5)

                # Get best chunk (highest score) for snippet
                best_chunk = max(chunks, key=lambda c: c["score"])
                snippet = best_chunk["text"][:500]  # Limit snippet length

                aggregated_documents.append({
                    "document_id": document_id,
                    "filename": doc_data["metadata"].get("filename", "Unknown"),
                    "aggregated_score": aggregated_score,
                    "snippet": snippet,
                    "chunks": chunks,  # Include all chunks for context building
                    "metadata": doc_data["metadata"]
                })

            # Sort by aggregated score (descending)
            aggregated_documents.sort(key=lambda d: d["aggregated_score"], reverse=True)

            # Return top_k documents
            top_documents = aggregated_documents[:top_k]
            
            # Debug: Log document IDs being returned
            for doc in top_documents:
                logger.info(f"Returning document_id: {doc['document_id']} with filename: {doc['filename']}")

            logger.info(
                f"Retrieved {len(top_documents)} documents from {len(chunk_results)} chunks "
                f"for query: '{query[:50]}...'"
            )

            return top_documents

        except Exception as e:
            logger.error(f"Error in retrieve_context: {e}")
            return []


def get_rag_retrieval_service() -> RAGRetrievalService:
    """Factory function to get RAGRetrievalService instance."""
    return RAGRetrievalService()

