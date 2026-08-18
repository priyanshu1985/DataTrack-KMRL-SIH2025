"""
Request models for AI Service API.
Following Pydantic v2 patterns for validation.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator
from enum import Enum


class DocumentCategory(str, Enum):
    ENGINEERING = "ENGINEERING"
    MAINTENANCE = "MAINTENANCE"
    SAFETY = "SAFETY"
    FINANCIAL = "FINANCIAL"
    REGULATORY = "REGULATORY"
    HR = "HR"
    LEGAL = "LEGAL"
    OPERATIONAL = "OPERATIONAL"


class ProcessingMode(str, Enum):
    FULL = "full"  # All processing steps
    CLASSIFY_ONLY = "classify_only"
    EXTRACT_ONLY = "extract_only"
    OCR_ONLY = "ocr_only"
    PRIORITY_ONLY = "priority_only"


class ClassifyRequest(BaseModel):
    """Request model for document classification."""

    text: str = Field(..., min_length=10, max_length=100000, description="Document text to classify")
    language_hint: Optional[str] = Field(None, pattern="^(en|ml|mixed)$", description="Language hint")
    include_reasoning: bool = Field(True, description="Include classification reasoning")

    @field_validator('text')
    @classmethod
    def clean_text(cls, v: str) -> str:
        return v.strip()


class ExtractRequest(BaseModel):
    """Request model for entity extraction."""

    text: str = Field(..., min_length=10, max_length=100000)
    category: Optional[DocumentCategory] = Field(None, description="Pre-classified category")
    entity_types: Optional[List[str]] = Field(
        None,
        description="Specific entity types to extract"
    )
    include_summary: bool = Field(True)


class PriorityRequest(BaseModel):
    """Request model for priority scoring."""

    text: str = Field(..., min_length=10, max_length=100000)
    category: Optional[DocumentCategory] = None
    entities: Optional[Dict[str, Any]] = Field(None, description="Pre-extracted entities")
    deadline_context: Optional[str] = Field(None, description="Known deadline information")


class OCRRequest(BaseModel):
    """Request model for OCR processing."""

    image_base64: Optional[str] = Field(None, description="Base64 encoded image")
    image_url: Optional[str] = Field(None, description="URL to image (must start with http:// or https://)")
    file_type: str = Field("pdf", pattern="^(pdf|png|jpg|jpeg|tiff)$")
    enhance_text: bool = Field(True, description="Apply AI enhancement to OCR output")
    language_hints: List[str] = Field(default_factory=lambda: ["en", "ml"], description="Expected languages")

    @field_validator('image_url')
    @classmethod
    def validate_image_url(cls, v):
        if v is not None and v.strip():
            v = v.strip()
            if not v.startswith(('http://', 'https://')):
                raise ValueError("image_url must start with 'http://' or 'https://'")
        else:
            v = None  # Convert empty string to None
        return v

    @field_validator('image_base64')
    @classmethod
    def validate_image_base64(cls, v):
        if v is not None and not v.strip():
            v = None  # Convert empty string to None
        return v

    def model_post_init(self, __context):
        """Validate that at least one image source is provided."""
        if not self.image_base64 and not self.image_url:
            raise ValueError("Either 'image_base64' or 'image_url' must be provided")


class SummarizeRequest(BaseModel):
    """Request model for document summarization."""

    text: str = Field(..., min_length=50, max_length=100000)
    category: Optional[DocumentCategory] = None
    priority: Optional[int] = Field(None, ge=1, le=10)
    max_summary_length: int = Field(500, ge=100, le=2000)
    include_action_items: bool = Field(True)


class BatchProcessRequest(BaseModel):
    """Request model for batch processing multiple documents."""

    documents: List[Dict[str, Any]] = Field(..., min_length=1, max_length=50)
    processing_mode: ProcessingMode = Field(ProcessingMode.FULL)
    parallel: bool = Field(True, description="Process in parallel")


class DocumentProcessRequest(BaseModel):
    """Unified request for full document processing pipeline."""

    document_id: str = Field(..., description="Unique document identifier")
    text: Optional[str] = Field(None, description="Document text (if already extracted)")
    image_base64: Optional[str] = Field(None, description="Image for OCR")
    file_url: Optional[str] = Field(None, description="URL to document file")
    file_type: str = Field("pdf")
    processing_mode: ProcessingMode = Field(ProcessingMode.FULL)
    callback_url: Optional[str] = Field(None, description="Webhook for async processing")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")

    @field_validator('text', 'image_base64', 'file_url')
    @classmethod
    def validate_input_source(cls, v, info):
        return v


class EmbeddingRequest(BaseModel):
    """Request model for generating embeddings."""

    texts: List[str] = Field(..., min_length=1, max_length=100)
    model: str = Field("text-embedding-004")
    task_type: str = Field("retrieval_document", pattern="^(retrieval_document|retrieval_query|semantic_similarity)$")


class SemanticSearchRequest(BaseModel):
    """Request model for semantic search."""

    query: str = Field(..., min_length=3, max_length=1000)
    top_k: int = Field(10, ge=1, le=100)
    filters: Optional[Dict[str, Any]] = Field(None)
    include_metadata: bool = Field(True)
