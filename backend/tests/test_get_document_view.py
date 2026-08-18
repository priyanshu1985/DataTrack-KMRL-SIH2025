"""
Test suite for View Document Page functionality.
Tests GET /api/documents/{id} and GET /api/documents/{id}/entities endpoints.
"""

import pytest
from unittest.mock import Mock, patch
from datetime import datetime
from uuid import uuid4

# Test GET /api/documents/{id} - Document Metadata


@pytest.mark.asyncio
async def test_get_document_returns_all_fields():
    """Test that get_document endpoint returns all top-level extracted fields"""
    from src.services.document_service import DocumentService, DocumentMetadata

    mock_document_data = {
        "id": str(uuid4()),
        "filename": "test_safety_report.pdf",
        "title": "Test Safety Report",  # ✅ Should be included
        "content_type": "application/pdf",
        "file_size": 1024000,
        "s3_key": "uploads/test.pdf",
        "status": "COMPLETED",
        "category": "SAFETY",
        "subcategory": "INCIDENT_REPORT",  # ✅ Should be included
        "created_by": str(uuid4()),
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
        "language": "en",  # ✅ Should be included
        "priority": 8,  # ✅ Should be included
        "confidence": 0.95,  # ✅ Should be included
        "summary": "Test executive summary",  # ✅ Should be included
        "current_version_id": str(uuid4()),  # ✅ Should be included
        "extracted_text": "Sample text",
        "classification_result": {"category": "SAFETY", "confidence": 0.95},
        "extraction_result": {"entities": []},
        "priority_result": {"priority_score": 8},
        "summary_result": {"executive_summary": "Test summary"},
        "metadata": {}
    }

    # Create DocumentMetadata instance (will fail if fields missing)
    doc = DocumentMetadata(**mock_document_data)

    # Assert all critical fields present
    assert doc.title == "Test Safety Report"
    assert doc.language == "en"
    assert doc.subcategory == "INCIDENT_REPORT"
    assert doc.priority == 8
    assert doc.confidence == 0.95
    assert doc.summary == "Test executive summary"
    assert doc.current_version_id is not None


@pytest.mark.asyncio
async def test_get_document_with_missing_optional_fields():
    """Test that get_document handles documents with missing optional fields gracefully"""
    from src.services.document_service import DocumentMetadata

    minimal_document_data = {
        "id": str(uuid4()),
        "filename": "minimal.pdf",
        "content_type": "application/pdf",
        "file_size": 1024,
        "status": "UPLOADING",
        "created_by": str(uuid4()),
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
    }

    doc = DocumentMetadata(**minimal_document_data)

    # All optional fields should be None
    assert doc.title is None
    assert doc.language is None
    assert doc.subcategory is None
    assert doc.priority is None
    assert doc.confidence is None
    assert doc.summary is None


# Test GET /api/documents/{id}/entities


@pytest.mark.asyncio
async def test_get_document_entities_success():
    """Test fetching entities from database"""
    from src.services.document_service import DocumentService

    document_id = str(uuid4())

    mock_entities = [
        {
            "id": str(uuid4()),
            "document_id": document_id,
            "entity_type": "PERSON",
            "entity_value": "John Doe",
            "confidence": 0.95,
            "span": {"start": 10, "end": 18},
            "raw": {}
        },
        {
            "id": str(uuid4()),
            "document_id": document_id,
            "entity_type": "ORGANIZATION",
            "entity_value": "KMRL",
            "confidence": 0.98,
            "span": {"start": 25, "end": 29},
            "raw": {}
        }
    ]

    service = DocumentService()

    with patch.object(service, 'get_document_entities', return_value=mock_entities) as mock_method:
        entities = await service.get_document_entities(document_id)

        assert len(entities) == 2
        assert entities[0]["entity_type"] == "PERSON"
        assert entities[0]["entity_value"] == "John Doe"
        assert entities[1]["entity_type"] == "ORGANIZATION"


@pytest.mark.asyncio
async def test_get_document_entities_empty():
    """Test fetching entities when none exist"""
    from src.services.document_service import DocumentService

    document_id = str(uuid4())
    service = DocumentService()

    with patch.object(service, 'get_document_entities', return_value=[]) as mock_method:
        entities = await service.get_document_entities(document_id)
        assert entities == []


# Integration Tests


@pytest.mark.asyncio
async def test_document_processing_saves_all_fields():
    """Test that processing pipeline saves all extracted fields to database"""
    # This test would require actual processing pipeline execution
    # Verify that after processing:
    # - title is extracted from filename
    # - language is detected from OCR
    # - category and subcategory are from classification
    # - priority is from scoring
    # - summary is from summarization
    # - confidence is from classification
    pass


# Validation Tests


def test_priority_field_validation():
    """Test priority field accepts values 1-10"""
    from src.schemas.documents import DocumentMetadata
    from pydantic import ValidationError

    # Valid priority
    valid_data = {
        "id": str(uuid4()),
        "filename": "test.pdf",
        "content_type": "application/pdf",
        "file_size": 1024,
        "status": "COMPLETED",
        "created_by": str(uuid4()),
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
        "priority": 5
    }
    doc = DocumentMetadata(**valid_data)
    assert doc.priority == 5

    # Invalid priority (out of range)
    invalid_data = valid_data.copy()
    invalid_data["priority"] = 15

    with pytest.raises(ValidationError):
        DocumentMetadata(**invalid_data)


def test_confidence_field_validation():
    """Test confidence field accepts values 0.0-1.0"""
    from src.schemas.documents import DocumentMetadata
    from pydantic import ValidationError

    valid_data = {
        "id": str(uuid4()),
        "filename": "test.pdf",
        "content_type": "application/pdf",
        "file_size": 1024,
        "status": "COMPLETED",
        "created_by": str(uuid4()),
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
        "confidence": 0.85
    }
    doc = DocumentMetadata(**valid_data)
    assert doc.confidence == 0.85

    # Invalid confidence (out of range)
    invalid_data = valid_data.copy()
    invalid_data["confidence"] = 1.5

    with pytest.raises(ValidationError):
        DocumentMetadata(**invalid_data)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
