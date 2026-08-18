"""
Simple integration test for RAG chatbot feature.
Tests the full flow: indexing -> retrieval -> chat response.

Usage:
    python test_rag_integration.py
"""

import asyncio
import sys
import uuid
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.services.rag_indexing_service import RAGIndexingService
from src.services.chat_service import ChatService
from src.services.document_service import get_document_service


async def test_rag_workflow():
    """Test the complete RAG workflow."""
    print("=" * 80)
    print("RAG Integration Test")
    print("=" * 80)

    try:
        # 1. Get a document to test with
        print("\n1. Fetching a test document...")
        doc_service = get_document_service()

        # List available documents
        docs, total = await doc_service.list_documents(search_params=None)

        if not docs or len(docs) == 0:
            print("❌ No documents found. Please upload a document first.")
            return False

        test_doc = docs[0]
        print(f"✓ Found test document: {test_doc.filename} (ID: {test_doc.id})")

        # 2. Index the document for RAG
        print("\n2. Indexing document for RAG...")
        indexing_service = RAGIndexingService()

        try:
            await indexing_service.index_document(
                document_id=test_doc.id,
                force_reindex=True  # Re-index for testing
            )
            print("✓ Document indexed successfully")
        except Exception as e:
            print(f"❌ Indexing failed: {e}")
            return False

        # 3. Test chat with a relevant query
        print("\n3. Testing chat with RAG retrieval...")
        chat_service = ChatService()

        # Create a test query (generic - should work with any document)
        test_query = "What is this document about?"
        print(f"   Query: '{test_query}'")

        try:
            result = await chat_service.chat(
                user_message=test_query,
                conversation_id=None,
                user_id=str(uuid.uuid4()),  # Use proper UUID format
                document_filters=None,
                top_k=3
            )

            print(f"\n✓ Chat response generated:")
            print(f"   Response: {result['response'][:200]}...")
            print(f"   Sources: {len(result['sources'])} documents")

            for i, source in enumerate(result['sources']):
                print(f"      {i+1}. {source['filename']} (score: {source['score']:.4f})")

            print(f"   Conversation ID: {result['conversation_id']}")

            # Validate response structure
            assert 'response' in result, "Missing 'response' field"
            assert 'sources' in result, "Missing 'sources' field"
            assert 'conversation_id' in result, "Missing 'conversation_id' field"
            assert isinstance(result['sources'], list), "'sources' must be a list"
            assert len(result['sources']) <= 3, "Should return max 3 sources"

            print("\n✅ All tests passed!")
            return True

        except Exception as e:
            print(f"❌ Chat failed: {e}")
            import traceback
            traceback.print_exc()
            return False

    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_document_indexing_only():
    """Test just the document indexing workflow."""
    print("=" * 80)
    print("Document Indexing Test")
    print("=" * 80)

    try:
        # Get a document
        print("\nFetching documents...")
        doc_service = get_document_service()
        docs, total = await doc_service.list_documents(search_params=None)

        if not docs or len(docs) == 0:
            print("❌ No documents found. Please upload a document first.")
            return False

        print(f"Found {total} documents")

        # Index first 3 documents
        indexing_service = RAGIndexingService()

        for i, doc in enumerate(docs[:3]):
            print(f"\n[{i+1}] Indexing: {doc.filename}")
            if not doc.extracted_text or not doc.extracted_text.strip():
                print(f"    ⚠️  Skipped: No extracted text")
                continue
            try:
                await indexing_service.index_document(
                    document_id=doc.id,
                    force_reindex=True
                )
                print(f"    ✓ Indexed successfully")
            except Exception as e:
                print(f"    ❌ Failed: {e}")

        print("\n✅ Indexing test completed")
        return True

    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Test RAG integration")
    parser.add_argument(
        "--index-only",
        action="store_true",
        help="Only test document indexing (skip chat)"
    )

    args = parser.parse_args()

    if args.index_only:
        success = asyncio.run(test_document_indexing_only())
    else:
        success = asyncio.run(test_rag_workflow())

    sys.exit(0 if success else 1)
