"""
Tests for document search and filtering functionality.
Tests the enhanced list_documents() implementation.
"""

import pytest
from datetime import datetime, timedelta
from typing import Dict, Any

from src.services.document_service import DocumentService, get_document_service
from src.schemas.documents import DocumentSearchRequest, DocumentStatus, DocumentCategory


@pytest.fixture
async def doc_service():
    """Get document service instance."""
    return get_document_service()


@pytest.fixture
async def test_documents(doc_service: DocumentService):
    """Create test documents with various attributes."""
    test_user_id = "test-user-123"
    documents = []

    # Create diverse test documents
    test_data = [
        {
            "filename": "safety_report.pdf",
            "category": DocumentCategory.SAFETY,
            "priority": 9,
            "language": "en",
            "status": DocumentStatus.COMPLETED
        },
        {
            "filename": "engineering_spec.pdf",
            "category": DocumentCategory.ENGINEERING,
            "priority": 5,
            "language": "en",
            "status": DocumentStatus.COMPLETED
        },
        {
            "filename": "financial_audit.pdf",
            "category": DocumentCategory.FINANCIAL,
            "priority": 8,
            "language": "ml",
            "status": DocumentStatus.PROCESSING
        },
        {
            "filename": "hr_policy.pdf",
            "category": DocumentCategory.HR,
            "priority": 3,
            "language": "en",
            "status": DocumentStatus.COMPLETED
        },
    ]

    for data in test_data:
        doc_id = await doc_service.create_document(
            filename=data["filename"],
            content_type="application/pdf",
            file_size=1024 * 100,  # 100KB
            created_by=test_user_id,
            category=data["category"],
            metadata={"test": True}
        )

        # Update with priority and language
        await doc_service.update_processing_results(
            document_id=doc_id,
            classification_result={"category": data["category"].value},
            priority_result={"priority_score": data["priority"]},
            ocr_result={"translation_meta": {"detected_lang": data["language"]}},
            status=data["status"]
        )

        documents.append(doc_id)

    yield documents, test_user_id

    # Cleanup
    for doc_id in documents:
        await doc_service.delete_document(doc_id, test_user_id)


class TestDocumentListing:
    """Test document listing and filtering."""

    @pytest.mark.asyncio
    async def test_list_all_documents(self, doc_service, test_documents):
        """Test listing all documents for a user."""
        doc_ids, user_id = test_documents

        documents, total = await doc_service.list_documents(user_id=user_id)

        assert total >= 4
        assert len(documents) >= 4
        assert all(doc.created_by == user_id for doc in documents)

    @pytest.mark.asyncio
    async def test_filter_by_category(self, doc_service, test_documents):
        """Test filtering by category."""
        doc_ids, user_id = test_documents

        search_params = DocumentSearchRequest(
            category=DocumentCategory.SAFETY,
            page=1,
            page_size=20
        )

        documents, total = await doc_service.list_documents(
            user_id=user_id,
            search_params=search_params
        )

        assert total >= 1
        assert all(doc.category == DocumentCategory.SAFETY for doc in documents)

    @pytest.mark.asyncio
    async def test_filter_by_status(self, doc_service, test_documents):
        """Test filtering by status."""
        doc_ids, user_id = test_documents

        search_params = DocumentSearchRequest(
            status=DocumentStatus.COMPLETED,
            page=1,
            page_size=20
        )

        documents, total = await doc_service.list_documents(
            user_id=user_id,
            search_params=search_params
        )

        assert total >= 3
        assert all(doc.status == DocumentStatus.COMPLETED for doc in documents)

    @pytest.mark.asyncio
    async def test_filter_by_language(self, doc_service, test_documents):
        """Test filtering by language."""
        doc_ids, user_id = test_documents

        search_params = DocumentSearchRequest(
            language="en",
            page=1,
            page_size=20
        )

        documents, total = await doc_service.list_documents(
            user_id=user_id,
            search_params=search_params
        )

        assert total >= 2
        # Note: language might be None for some documents
        assert all(doc.language == "en" or doc.language is None for doc in documents)

    @pytest.mark.asyncio
    async def test_filter_by_priority_range(self, doc_service, test_documents):
        """Test filtering by priority range."""
        doc_ids, user_id = test_documents

        search_params = DocumentSearchRequest(
            min_priority=7,
            max_priority=10,
            page=1,
            page_size=20
        )

        documents, total = await doc_service.list_documents(
            user_id=user_id,
            search_params=search_params
        )

        assert total >= 2  # safety_report (9) and financial_audit (8)
        for doc in documents:
            if doc.priority is not None:
                assert 7 <= doc.priority <= 10

    @pytest.mark.asyncio
    async def test_sort_by_priority_desc(self, doc_service, test_documents):
        """Test sorting by priority descending."""
        doc_ids, user_id = test_documents

        search_params = DocumentSearchRequest(
            sort_by="priority",
            sort_order="desc",
            page=1,
            page_size=20
        )

        documents, total = await doc_service.list_documents(
            user_id=user_id,
            search_params=search_params
        )

        # Check descending order (9, 8, 5, 3)
        priorities = [doc.priority for doc in documents if doc.priority is not None]
        assert priorities == sorted(priorities, reverse=True)

    @pytest.mark.asyncio
    async def test_sort_by_filename_asc(self, doc_service, test_documents):
        """Test sorting by filename ascending."""
        doc_ids, user_id = test_documents

        search_params = DocumentSearchRequest(
            sort_by="filename",
            sort_order="asc",
            page=1,
            page_size=20
        )

        documents, total = await doc_service.list_documents(
            user_id=user_id,
            search_params=search_params
        )

        filenames = [doc.filename for doc in documents]
        assert filenames == sorted(filenames)

    @pytest.mark.asyncio
    async def test_pagination(self, doc_service, test_documents):
        """Test pagination functionality."""
        doc_ids, user_id = test_documents

        # Page 1
        search_params_p1 = DocumentSearchRequest(
            page=1,
            page_size=2
        )

        docs_p1, total = await doc_service.list_documents(
            user_id=user_id,
            search_params=search_params_p1
        )

        assert len(docs_p1) == 2
        assert total >= 4

        # Page 2
        search_params_p2 = DocumentSearchRequest(
            page=2,
            page_size=2
        )

        docs_p2, total = await doc_service.list_documents(
            user_id=user_id,
            search_params=search_params_p2
        )

        assert len(docs_p2) >= 2

        # Ensure pages don't overlap
        page1_ids = {doc.id for doc in docs_p1}
        page2_ids = {doc.id for doc in docs_p2}
        assert page1_ids.isdisjoint(page2_ids)

    @pytest.mark.asyncio
    async def test_text_search(self, doc_service, test_documents):
        """Test text search functionality."""
        doc_ids, user_id = test_documents

        search_params = DocumentSearchRequest(
            query="safety",
            page=1,
            page_size=20
        )

        documents, total = await doc_service.list_documents(
            user_id=user_id,
            search_params=search_params
        )

        # Should find safety_report.pdf
        assert total >= 1
        assert any("safety" in doc.filename.lower() for doc in documents)

    @pytest.mark.asyncio
    async def test_combined_filters(self, doc_service, test_documents):
        """Test combining multiple filters."""
        doc_ids, user_id = test_documents

        search_params = DocumentSearchRequest(
            category=DocumentCategory.ENGINEERING,
            status=DocumentStatus.COMPLETED,
            min_priority=4,
            sort_by="priority",
            sort_order="desc",
            page=1,
            page_size=20
        )

        documents, total = await doc_service.list_documents(
            user_id=user_id,
            search_params=search_params
        )

        # Should find engineering_spec.pdf (priority 5, status COMPLETED)
        assert total >= 1
        for doc in documents:
            assert doc.category == DocumentCategory.ENGINEERING
            assert doc.status == DocumentStatus.COMPLETED
            if doc.priority is not None:
                assert doc.priority >= 4

    @pytest.mark.asyncio
    async def test_date_range_filter(self, doc_service, test_documents):
        """Test date range filtering."""
        doc_ids, user_id = test_documents

        # Filter documents from last hour
        one_hour_ago = datetime.utcnow() - timedelta(hours=1)

        search_params = DocumentSearchRequest(
            date_from=one_hour_ago,
            page=1,
            page_size=20
        )

        documents, total = await doc_service.list_documents(
            user_id=user_id,
            search_params=search_params
        )

        # All test documents should be within last hour
        assert total >= 4
        for doc in documents:
            assert doc.created_at >= one_hour_ago


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
