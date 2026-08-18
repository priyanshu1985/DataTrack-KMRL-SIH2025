"""
Utility for building LLM context from retrieved documents.
"""
from typing import List, Dict, Any


def build_rag_context(
    retrieved_documents: List[Dict[str, Any]],
    max_tokens: int = 3000
) -> str:
    """
    Build context string from retrieved documents with token limit.

    Takes the top documents (up to 3) and builds a formatted context
    string for the LLM, respecting token limits.

    Args:
        retrieved_documents: List of document dicts from RAG retrieval service
            Each should have: {document_id, filename, snippet, chunks, metadata}
        max_tokens: Maximum tokens for context (approximate, 1 token ≈ 4 characters)

    Returns:
        Formatted context string ready for LLM prompt
    """
    if not retrieved_documents:
        return "No relevant documents found."

    # Limit to top 3 documents
    top_documents = retrieved_documents[:3]

    context_parts = []
    current_tokens = 0

    for i, doc in enumerate(top_documents):
        filename = doc.get("filename", "Unknown")
        category = doc.get("metadata", {}).get("category", "N/A")

        # Use best chunks for this document (already sorted by score in retrieval service)
        chunks = doc.get("chunks", [])

        # Build document section
        doc_header = f"\n[Document {i+1}: {filename} - Category: {category}]\n"
        header_tokens = len(doc_header) // 4

        if current_tokens + header_tokens > max_tokens:
            break

        context_parts.append(doc_header)
        current_tokens += header_tokens

        # Add chunks until we hit token limit
        # Prioritize highest-scoring chunks
        sorted_chunks = sorted(chunks, key=lambda c: c.get("score", 0.0), reverse=True)

        for chunk in sorted_chunks:
            chunk_text = chunk.get("text", "")
            chunk_tokens = len(chunk_text) // 4

            if current_tokens + chunk_tokens > max_tokens:
                # Try to add a truncated version
                remaining_tokens = max_tokens - current_tokens
                remaining_chars = remaining_tokens * 4
                if remaining_chars > 100:  # Only add if meaningful amount of text
                    truncated_text = chunk_text[:remaining_chars] + "..."
                    context_parts.append(truncated_text + "\n")
                break

            context_parts.append(chunk_text + "\n")
            current_tokens += chunk_tokens

        # Stop if we've hit the limit
        if current_tokens >= max_tokens * 0.9:  # 90% threshold
            break

    context = "".join(context_parts)

    # Add summary footer
    footer = f"\n---\n[Retrieved {len(top_documents)} document(s) from knowledge base]\n"
    context += footer

    return context


def extract_source_citations(
    retrieved_documents: List[Dict[str, Any]],
    limit: int = 3
) -> List[Dict[str, Any]]:
    """
    Extract source citations from retrieved documents for response metadata.

    Args:
        retrieved_documents: List of document dicts from RAG retrieval
        limit: Maximum number of sources to return

    Returns:
        List of source citation dicts with: {document_id, filename, score, snippet}
    """
    sources = []

    for doc in retrieved_documents[:limit]:
        sources.append({
            "document_id": doc.get("document_id"),
            "filename": doc.get("filename", "Unknown"),
            "score": round(doc.get("aggregated_score", 0.0), 4),
            "snippet": doc.get("snippet", "")[:200]  # Limit snippet length
        })

    return sources

