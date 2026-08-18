"""
Document management schemas for DataTrack API.
Handles document upload, metadata, and processing lifecycle.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field, validator
from .requests import DocumentCategory


class DocumentStatus(str, Enum):
    """Document processing status for synchronous processing."""
    UPLOADING = "UPLOADING"      # Document being uploaded
    PROCESSING = "PROCESSING"    # AI processing in progress
    COMPLETED = "COMPLETED"      # Processing completed successfully
    FAILED = "FAILED"            # Processing failed


class DocumentType(str, Enum):
    """Document file types."""
    PDF = "PDF"
    IMAGE = "IMAGE"
    DOC = "DOC"
    DOCX = "DOCX"
    TXT = "TXT"


class PresignedUploadRequest(BaseModel):
    """Request for generating presigned upload URL."""
    filename: str = Field(..., min_length=1, max_length=255, description="Original filename")
    content_type: str = Field(..., description="MIME type of file")
    file_size: int = Field(..., gt=0, le=50_000_000, description="File size in bytes (max 50MB)")
    category: Optional[DocumentCategory] = Field(None, description="Expected document category")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")

    @validator('content_type')
    def validate_content_type(cls, v):
        allowed_types = [
            'application/pdf',
            'image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/webp',
            'application/msword',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'text/plain'
        ]
        if v not in allowed_types:
            raise ValueError(f'Unsupported content type: {v}')
        return v

    @validator('filename')
    def validate_filename(cls, v):
        # Basic filename validation
        if not v or v.startswith('.') or '/' in v or '\\' in v:
            raise ValueError('Invalid filename')
        return v


class PresignedUploadResponse(BaseModel):
    """Response with presigned upload URL and document metadata."""
    document_id: str = Field(..., description="Unique document ID")
    upload_url: str = Field(..., description="Presigned S3 upload URL")
    s3_key: str = Field(..., description="S3 object key")
    expires_at: datetime = Field(..., description="Upload URL expiration time")
    max_file_size: int = Field(..., description="Maximum allowed file size")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class DocumentUploadedRequest(BaseModel):
    """Callback after successful file upload to S3."""
    s3_key: str = Field(..., description="S3 object key")
    file_size: int = Field(..., gt=0, description="Actual uploaded file size")
    etag: Optional[str] = Field(None, description="S3 ETag for verification")


class DocumentMetadata(BaseModel):
    """Document metadata and processing results."""
    id: str
    filename: str
    title: Optional[str] = None  # ✅ FIX: Extracted title from filename
    content_type: str
    file_size: int
    s3_key: Optional[str] = None
    status: DocumentStatus
    category: Optional[DocumentCategory] = None
    subcategory: Optional[str] = None  # ✅ FIX: Extracted from classification
    created_by: str
    created_at: datetime
    updated_at: datetime

    # ✅ FIX: Top-level extracted fields from AI processing
    language: Optional[str] = None  # Detected language (en, ml, etc.)
    priority: Optional[int] = Field(None, ge=1, le=10, description="Priority score 1-10")
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="Classification confidence")
    summary: Optional[str] = None  # Executive summary extracted from AI
    current_version_id: Optional[str] = None  # Current version reference
    
    # RAG indexing status
    is_rag_indexed: Optional[bool] = Field(False, description="Whether document is indexed for RAG search")
    chunk_count: Optional[int] = Field(0, description="Number of chunks created for RAG")

    # Processing results (JSONB)
    extracted_text: Optional[str] = None
    classification_result: Optional[Dict[str, Any]] = None
    extraction_result: Optional[Dict[str, Any]] = None
    priority_result: Optional[Dict[str, Any]] = None
    summary_result: Optional[Dict[str, Any]] = None

    # Metadata
    metadata: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    processing_time_ms: Optional[float] = None

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class DocumentListResponse(BaseModel):
    """Response for document list queries."""
    documents: List[DocumentMetadata]
    total: int
    page: int
    page_size: int
    has_more: bool


class DocumentSearchRequest(BaseModel):
    """Request for searching documents."""
    query: Optional[str] = Field(None, min_length=1, max_length=1000, description="Search query")
    category: Optional[DocumentCategory] = Field(None, description="Filter by category")
    status: Optional[DocumentStatus] = Field(None, description="Filter by status")
    created_by: Optional[str] = Field(None, description="Filter by creator")
    date_from: Optional[datetime] = Field(None, description="Filter from date")
    date_to: Optional[datetime] = Field(None, description="Filter to date")
    language: Optional[str] = Field(None, description="Filter by language (e.g., 'en', 'ml')")
    min_priority: Optional[int] = Field(None, ge=0, le=10, description="Minimum priority score")
    max_priority: Optional[int] = Field(None, ge=0, le=10, description="Maximum priority score")
    sort_by: Optional[str] = Field("created_at", description="Sort field: created_at, priority, filename, updated_at")
    sort_order: Optional[str] = Field("desc", pattern="^(asc|desc)$", description="Sort order: asc or desc")
    page: int = Field(1, ge=1, description="Page number")
    page_size: int = Field(20, ge=1, le=100, description="Results per page")


class DocumentProcessingStart(BaseModel):
    """Request to start document processing."""
    document_id: str = Field(..., description="Document ID to process")
    force_reprocess: bool = Field(False, description="Force reprocessing if already processed")
    include_ocr: bool = Field(True, description="Include OCR for image/PDF files")
    include_classification: bool = Field(True, description="Include document classification")
    include_extraction: bool = Field(True, description="Include entity extraction")
    include_priority: bool = Field(True, description="Include priority scoring")
    include_summary: bool = Field(True, description="Include summarization")


class DocumentProcessingStatus(BaseModel):
    """Document processing status and results."""
    document_id: str
    status: DocumentStatus
    steps_completed: List[str] = Field(default_factory=list)
    steps_failed: List[str] = Field(default_factory=list)
    current_step: Optional[str] = None
    progress_percentage: int = Field(0, ge=0, le=100)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None

    # Results (populated as processing completes)
    ocr_result: Optional[Dict[str, Any]] = None
    classification_result: Optional[Dict[str, Any]] = None
    extraction_result: Optional[Dict[str, Any]] = None
    priority_result: Optional[Dict[str, Any]] = None
    summary_result: Optional[Dict[str, Any]] = None

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class DocumentDownloadResponse(BaseModel):
    """Response for document download request."""
    download_url: str = Field(..., description="Presigned S3 download URL")
    expires_at: datetime = Field(..., description="Download URL expiration time")
    filename: str = Field(..., description="Original filename")
    content_type: str = Field(..., description="MIME type")
    file_size: int = Field(..., description="File size in bytes")

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


# Response wrappers using existing BaseResponse pattern
from .responses import BaseResponse

class DocumentUploadResponse(BaseResponse[PresignedUploadResponse]):
    """Response for presigned upload URL generation."""
    pass

class DocumentMetadataResponse(BaseResponse[DocumentMetadata]):
    """Response for single document metadata."""
    pass

class DocumentListAPIResponse(BaseResponse[DocumentListResponse]):
    """Response for document list API."""
    pass

class DocumentProcessingStatusResponse(BaseResponse[DocumentProcessingStatus]):
    """Response for document processing status."""
    pass

class DocumentDownloadAPIResponse(BaseResponse[DocumentDownloadResponse]):
    """Response for document download URL."""
    pass
