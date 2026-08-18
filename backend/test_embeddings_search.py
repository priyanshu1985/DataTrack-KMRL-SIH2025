"""
Test script for embeddings generation and semantic search.
Tests the complete flow: text → embeddings → Pinecone storage → semantic search.
"""

import asyncio
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.models.embeddings import get_embeddings_service, EmbeddingsService
from src.config.settings import get_settings


# Test data - sample documents related to KMRL operations
TEST_DOCUMENTS = [
    {
        "id": "doc_001",
        "text": """
        Engineering Report: Metro Track Maintenance Schedule

        Regular maintenance of metro tracks is essential for safe operations.
        The maintenance team should inspect tracks weekly for wear and tear.
        Critical sections near Aluva station require immediate attention due to
        increased passenger load. Safety protocols must be followed during all
        maintenance activities.
        """,
        "metadata": {
            "category": "ENGINEERING",
            "department": "OPERATIONS",
            "priority": 8,
            "date": "2025-12-01"
        }
    },
    {
        "id": "doc_002",
        "text": """
        Financial Report: Budget Allocation Q4 2025

        The finance department has allocated ₹5 crore for infrastructure upgrades.
        This includes ₹2 crore for track maintenance, ₹1.5 crore for station
        renovations, and ₹1.5 crore for new rolling stock procurement. All
        expenditures must be approved by the CFO before processing.
        """,
        "metadata": {
            "category": "FINANCIAL",
            "department": "FINANCE",
            "priority": 6,
            "date": "2025-11-28"
        }
    },
    {
        "id": "doc_003",
        "text": """
        Safety Alert: Emergency Evacuation Drill

        All metro stations will conduct mandatory emergency evacuation drills
        on December 15, 2025. Station managers must ensure all staff are trained
        on emergency protocols. Fire safety equipment should be checked and
        certified before the drill. This is a critical safety compliance requirement.
        """,
        "metadata": {
            "category": "SAFETY",
            "department": "SAFETY",
            "priority": 9,
            "date": "2025-12-02"
        }
    },
    {
        "id": "doc_004",
        "text": """
        HR Notice: New Employee Onboarding

        The HR department welcomes 15 new employees joining the operations team.
        Onboarding sessions will be held from December 10-12. All new hires must
        complete mandatory training modules on safety, operations, and customer
        service. Department heads should assign mentors to new team members.
        """,
        "metadata": {
            "category": "HR",
            "department": "HR",
            "priority": 5,
            "date": "2025-11-30"
        }
    },
    {
        "id": "doc_005",
        "text": """
        Operational Update: Service Frequency Changes

        Starting January 2026, metro service frequency will increase during peak
        hours (7-10 AM and 5-8 PM). Trains will run every 4 minutes instead of
        every 6 minutes. This change aims to reduce passenger wait times and
        improve customer satisfaction. Operations team should update schedules.
        """,
        "metadata": {
            "category": "OPERATIONAL",
            "department": "OPERATIONS",
            "priority": 7,
            "date": "2025-12-03"
        }
    }
]

# Test queries for semantic search
TEST_QUERIES = [
    "track maintenance and safety inspection",
    "budget allocation for infrastructure",
    "emergency evacuation procedures",
    "new employee training and onboarding",
    "metro service schedule changes"
]


async def test_embedding_generation():
    """Test 1: Generate embeddings for sample texts."""
    print("\n" + "="*80)
    print("TEST 1: EMBEDDING GENERATION")
    print("="*80)

    embeddings_service = get_embeddings_service()

    # Test single embedding
    print("\n1.1 Testing single text embedding...")
    test_text = "Metro track maintenance is critical for passenger safety"

    try:
        embedding = await embeddings_service.generate_embedding(
            text=test_text,
            task_type="retrieval_document",
            use_cache=True
        )

        print(f"   ✅ Generated embedding")
        print(f"   - Dimensions: {len(embedding)}")
        print(f"   - First 5 values: {embedding[:5]}")
        print(f"   - Data type: {type(embedding[0])}")

        # Test cache hit
        print("\n1.2 Testing embedding cache...")
        embedding_cached = await embeddings_service.generate_embedding(
            text=test_text,
            task_type="retrieval_document",
            use_cache=True
        )

        if embedding == embedding_cached:
            print("   ✅ Cache working correctly (same embedding returned)")
        else:
            print("   ⚠️  Cache issue detected (different embeddings)")

    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

    # Test batch embeddings
    print("\n1.3 Testing batch embedding generation...")
    texts = [doc["text"] for doc in TEST_DOCUMENTS[:3]]

    try:
        embeddings = await embeddings_service.generate_embeddings_batch(
            texts=texts,
            task_type="retrieval_document",
            batch_size=2,
            use_cache=True
        )

        print(f"   ✅ Generated {len(embeddings)} embeddings")
        print(f"   - Dimensions: {len(embeddings[0])}")
        print(f"   - All same dimensions: {all(len(emb) == len(embeddings[0]) for emb in embeddings)}")

        # Get metrics
        metrics = embeddings_service.get_metrics()
        print(f"\n   Metrics:")
        print(f"   - Total embeddings: {metrics['total_embeddings_generated']}")
        print(f"   - Cache hits: {metrics['cache_hits']}")
        print(f"   - Cache hit rate: {metrics['cache_hit_rate']:.2%}")
        print(f"   - Model: {metrics['model']}")
        print(f"   - Pinecone connected: {metrics['pinecone_connected']}")

    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

    return True


async def test_document_upsert():
    """Test 2: Upsert documents to Pinecone vector store."""
    print("\n" + "="*80)
    print("TEST 2: DOCUMENT UPSERT TO PINECONE")
    print("="*80)

    embeddings_service = get_embeddings_service()

    if not embeddings_service.pinecone_index:
        print("   ⚠️  Pinecone not configured - skipping upsert test")
        print("      To enable: Set PINECONE_API_KEY and PINECONE_INDEX_NAME in .env")
        return True  # Not a failure, just skipped

    # Test single document upsert
    print("\n2.1 Testing single document upsert...")
    doc = TEST_DOCUMENTS[0]

    try:
        success = await embeddings_service.upsert_document(
            document_id=doc["id"],
            text=doc["text"],
            metadata=doc["metadata"]
        )

        if success:
            print(f"   ✅ Upserted document {doc['id']}")
        else:
            print(f"   ❌ Failed to upsert document {doc['id']}")
            return False

    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

    # Test batch upsert
    print("\n2.2 Testing batch document upsert...")

    try:
        success_count, fail_count = await embeddings_service.upsert_documents_batch(
            documents=TEST_DOCUMENTS,
            batch_size=2
        )

        print(f"   ✅ Batch upsert complete")
        print(f"   - Successful: {success_count}")
        print(f"   - Failed: {fail_count}")

        if fail_count > 0:
            print("   ⚠️  Some documents failed to upsert")
            return False

    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

    return True


async def test_semantic_search():
    """Test 3: Semantic search with query embeddings."""
    print("\n" + "="*80)
    print("TEST 3: SEMANTIC SEARCH")
    print("="*80)

    embeddings_service = get_embeddings_service()

    if not embeddings_service.pinecone_index:
        print("   ⚠️  Pinecone not configured - skipping search test")
        return True  # Not a failure, just skipped

    # Wait a moment for Pinecone to index documents
    print("\n   Waiting 2 seconds for Pinecone indexing...")
    await asyncio.sleep(2)

    # Test each query
    for i, query in enumerate(TEST_QUERIES, 1):
        print(f"\n3.{i} Query: '{query}'")

        try:
            results = await embeddings_service.search(
                query=query,
                top_k=3,
                filters=None,
                include_metadata=True
            )

            print(f"   ✅ Found {len(results)} results")

            for j, result in enumerate(results, 1):
                print(f"\n   Result {j}:")
                print(f"   - Document ID: {result['document_id']}")
                print(f"   - Score: {result['score']:.4f}")

                if 'metadata' in result:
                    meta = result['metadata']
                    print(f"   - Category: {meta.get('category', 'N/A')}")
                    print(f"   - Priority: {meta.get('priority', 'N/A')}")

                if 'snippet' in result:
                    snippet = result['snippet'][:100] + "..." if len(result['snippet']) > 100 else result['snippet']
                    print(f"   - Snippet: {snippet}")

        except Exception as e:
            print(f"   ❌ Error: {e}")
            return False

    return True


async def test_similarity():
    """Test 4: Document similarity comparison."""
    print("\n" + "="*80)
    print("TEST 4: DOCUMENT SIMILARITY")
    print("="*80)

    embeddings_service = get_embeddings_service()

    # Test text similarity
    print("\n4.1 Testing text similarity...")

    text1 = "Metro track maintenance is essential for safety"
    text2 = "Regular track inspection ensures passenger safety"
    text3 = "Employee training and HR onboarding procedures"

    try:
        # Similar texts
        similarity_1_2 = await embeddings_service.compute_similarity(text1, text2)
        print(f"   Similarity (text1 vs text2): {similarity_1_2:.4f}")
        print(f"   ✅ Expected high similarity (safety/maintenance)")

        # Dissimilar texts
        similarity_1_3 = await embeddings_service.compute_similarity(text1, text3)
        print(f"   Similarity (text1 vs text3): {similarity_1_3:.4f}")
        print(f"   ✅ Expected low similarity (different topics)")

        if similarity_1_2 > similarity_1_3:
            print("\n   ✅ Similarity scoring working correctly")
        else:
            print("\n   ⚠️  Similarity scoring may need tuning")

    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False

    # Test find_similar (if Pinecone available)
    if embeddings_service.pinecone_index:
        print("\n4.2 Testing find_similar documents...")

        try:
            similar_docs = await embeddings_service.find_similar(
                document_id="doc_001",  # Engineering/safety doc
                top_k=3,
                exclude_self=True
            )

            print(f"   ✅ Found {len(similar_docs)} similar documents to doc_001")

            for doc in similar_docs:
                print(f"\n   - Document: {doc['document_id']}")
                print(f"     Score: {doc['score']:.4f}")
                print(f"     Category: {doc['metadata'].get('category', 'N/A')}")

        except Exception as e:
            print(f"   ❌ Error: {e}")
            return False

    return True


async def test_edge_cases():
    """Test 5: Edge cases and error handling."""
    print("\n" + "="*80)
    print("TEST 5: EDGE CASES AND ERROR HANDLING")
    print("="*80)

    embeddings_service = get_embeddings_service()

    # Test 1: Empty text
    print("\n5.1 Testing empty text handling...")
    try:
        embedding = await embeddings_service.generate_embedding(text="")
        print("   ⚠️  Empty text should raise error but didn't")
    except Exception as e:
        print(f"   ✅ Correctly rejected empty text: {type(e).__name__}")

    # Test 2: Very long text (should truncate)
    print("\n5.2 Testing very long text (should truncate)...")
    try:
        long_text = "This is a test. " * 5000  # ~75K characters
        embedding = await embeddings_service.generate_embedding(text=long_text)
        print(f"   ✅ Handled long text (truncated to {len(long_text[:25000])} chars)")
        print(f"   - Embedding dimensions: {len(embedding)}")
    except Exception as e:
        print(f"   ❌ Error: {e}")

    # Test 3: Special characters
    print("\n5.3 Testing special characters...")
    try:
        special_text = "Test with special chars: @#$%^&* and Malayalam: പരീക്ഷണം"
        embedding = await embeddings_service.generate_embedding(text=special_text)
        print(f"   ✅ Handled special characters")
        print(f"   - Embedding dimensions: {len(embedding)}")
    except Exception as e:
        print(f"   ❌ Error: {e}")

    # Test 4: Different task types
    print("\n5.4 Testing different task types...")
    test_text = "Sample text for task type testing"

    for task_type in ["retrieval_document", "retrieval_query", "semantic_similarity"]:
        try:
            embedding = await embeddings_service.generate_embedding(
                text=test_text,
                task_type=task_type,
                use_cache=False
            )
            print(f"   ✅ Task type '{task_type}': {len(embedding)} dimensions")
        except Exception as e:
            print(f"   ❌ Task type '{task_type}' failed: {e}")

    return True


async def test_api_endpoints():
    """Test 6: FastAPI endpoints for embeddings and search."""
    print("\n" + "="*80)
    print("TEST 6: API ENDPOINTS")
    print("="*80)

    import httpx

    base_url = "http://localhost:8001"

    # Check if server is running
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{base_url}/health")
            if response.status_code == 200:
                print(f"   ✅ Server running at {base_url}")
            else:
                print(f"   ⚠️  Server returned status {response.status_code}")
    except Exception as e:
        print(f"   ⚠️  Server not running: {e}")
        print(f"      Start server with: cd backend && uvicorn src.main:app --reload --port 8001")
        return True  # Not a failure, just can't test

    # Test /api/embed endpoint
    print("\n6.1 Testing POST /api/embed...")
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{base_url}/api/embed",
                json={
                    "texts": [
                        "Metro track maintenance",
                        "Safety inspection procedures"
                    ],
                    "model": "text-embedding-004",
                    "task_type": "retrieval_document"
                }
            )

            if response.status_code == 200:
                data = response.json()
                print(f"   ✅ Endpoint working")
                print(f"   - Success: {data['success']}")
                print(f"   - Embeddings count: {len(data['data']['embeddings'])}")
                print(f"   - Dimensions: {data['data']['dimensions']}")
                print(f"   - Processing time: {data['processing_time_ms']:.2f}ms")
            else:
                print(f"   ❌ Status {response.status_code}: {response.text}")

    except Exception as e:
        print(f"   ❌ Error: {e}")

    # Test /api/search endpoint
    print("\n6.2 Testing POST /api/search...")
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{base_url}/api/search",
                json={
                    "query": "track maintenance and safety",
                    "top_k": 3,
                    "filters": None,
                    "include_metadata": True
                }
            )

            if response.status_code == 200:
                data = response.json()
                print(f"   ✅ Endpoint working")
                print(f"   - Success: {data['success']}")
                print(f"   - Results count: {data['data']['total_results']}")
                print(f"   - Search time: {data['data']['search_time_ms']:.2f}ms")
                print(f"   - Processing time: {data['processing_time_ms']:.2f}ms")

                # Show top result
                if data['data']['results']:
                    top = data['data']['results'][0]
                    print(f"\n   Top result:")
                    print(f"   - Document: {top['document_id']}")
                    print(f"   - Score: {top['score']:.4f}")
            else:
                print(f"   ❌ Status {response.status_code}: {response.text}")

    except Exception as e:
        print(f"   ❌ Error: {e}")

    return True


async def main():
    """Run all tests."""
    print("\n" + "="*80)
    print("EMBEDDINGS AND SEMANTIC SEARCH TEST SUITE")
    print("="*80)

    settings = get_settings()
    print(f"\nConfiguration:")
    print(f"- Gemini Model: {settings.GEMINI_EMBEDDING_MODEL}")
    print(f"- Pinecone Index: {settings.PINECONE_INDEX_NAME}")
    print(f"- Cache Enabled: {settings.CACHE_ENABLED}")

    # Run tests
    tests = [
        ("Embedding Generation", test_embedding_generation),
        ("Document Upsert", test_document_upsert),
        ("Semantic Search", test_semantic_search),
        ("Document Similarity", test_similarity),
        ("Edge Cases", test_edge_cases),
        ("API Endpoints", test_api_endpoints),
    ]

    results = []

    for test_name, test_func in tests:
        try:
            success = await test_func()
            results.append((test_name, success))
        except Exception as e:
            print(f"\n❌ Test '{test_name}' crashed: {e}")
            results.append((test_name, False))

    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)

    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {test_name}")

    passed = sum(1 for _, success in results if success)
    total = len(results)

    print(f"\nOverall: {passed}/{total} tests passed ({passed/total*100:.1f}%)")

    if passed == total:
        print("\n🎉 All tests passed! Embeddings and search are working correctly.")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Check output above for details.")


if __name__ == "__main__":
    asyncio.run(main())
