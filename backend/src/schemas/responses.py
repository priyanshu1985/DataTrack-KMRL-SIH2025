"""
Response models for AI Service API.
Consistent response structure for all endpoints.
"""

from typing import List, Optional, Dict, Any, Generic, TypeVar
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum


T = TypeVar('T')


class ProcessingStatus(str, Enum):
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"
    PROCESSING = "processing"


class BaseResponse(BaseModel, Generic[T]):
    """Base response wrapper for consistent API responses."""

    success: bool = Field(..., description="Whether the request was successful")
    data: Optional[T] = Field(None, description="Response data")
    message: Optional[str] = Field(None, description="Human-readable message")
    error: Optional[str] = Field(None, description="Error message if failed")
    processing_time_ms: Optional[float] = Field(None, description="Processing time in milliseconds")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ClassificationResult(BaseModel):
    """Enhanced classification result with Natural Language API features."""

    # Core classification
    category: str = Field(..., description="Primary category")
    subcategory: Optional[str] = Field(None, description="Subcategory")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Classification confidence score")

    # Additional metadata
    reasoning: Optional[str] = Field(None, description="Explanation for classification decision")
    keywords_found: List[str] = Field(default_factory=list, description="Keywords that influenced classification")
    language_detected: str = Field("en", description="Detected document language (en/ml)")
    alternative_categories: Optional[List[Dict[str, Any]]] = Field(None, description="Alternative category suggestions")

    # API provider info
    api_provider: str = Field("google_cloud_language", description="API used for classification")
    sentiment_score: Optional[float] = Field(None, ge=-1.0, le=1.0, description="Document sentiment score (-1 to 1)")

    # Processing metadata
    processing_metadata: Optional[Dict[str, Any]] = Field(None, description="Additional processing information")


class ClassifyResponse(BaseResponse[ClassificationResult]):
    """Response for classification endpoint."""
    pass


class Entity(BaseModel):
    """Extracted entity details."""

    type: str
    value: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    context: Optional[str] = None
    normalized_value: Optional[str] = None
    position: Optional[Dict[str, int]] = None


class KeyInformation(BaseModel):
    """Key information extracted from document."""

    primary_subject: Optional[str] = None
    action_required: bool = False
    deadline: Optional[str] = None
    responsible_party: Optional[str] = None


class ExtractionResult(BaseModel):
    """Entity extraction result details."""

    entities: List[Entity] = Field(default_factory=list)
    summary: Optional[str] = None
    key_information: Optional[KeyInformation] = None
    entity_count: int = 0

    def model_post_init(self, __context):
        self.entity_count = len(self.entities)


class ExtractResponse(BaseResponse[ExtractionResult]):
    """Response for extraction endpoint."""
    pass


class UrgencyFactor(BaseModel):
    """Factor contributing to priority score."""

    factor: str
    weight: float = Field(..., ge=0.0, le=1.0)
    evidence: Optional[str] = None


class PriorityResult(BaseModel):
    """Priority scoring result details."""

    priority_score: int = Field(..., ge=1, le=10)
    priority_level: str
    urgency_factors: List[UrgencyFactor] = Field(default_factory=list)
    deadline_detected: Optional[str] = None
    action_required: bool = False
    recommended_routing: List[str] = Field(default_factory=list)
    escalation_needed: bool = False
    reasoning: Optional[str] = None


class PriorityResponse(BaseResponse[PriorityResult]):
    """Response for priority scoring endpoint."""
    pass


class OCRResult(BaseModel):
    """OCR processing result details."""

    extracted_text: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    language_detected: str = "en"
    page_count: int = 1
    word_count: int = 0
    quality_issues: List[str] = Field(default_factory=list)
    enhanced: bool = False
    corrections_made: Optional[List[Dict[str, str]]] = None


class OCRResponse(BaseResponse[OCRResult]):
    """Response for OCR endpoint."""
    pass


class ActionItem(BaseModel):
    """Action item extracted from document."""

    action: str
    assignee: Optional[str] = None
    deadline: Optional[str] = None
    priority: Optional[str] = None


class ImportantDate(BaseModel):
    """Important date from document."""

    date: str
    description: str


class SummaryResult(BaseModel):
    """Summarization result details."""

    executive_summary: str
    key_points: List[str] = Field(default_factory=list)
    action_items: List[ActionItem] = Field(default_factory=list)
    important_dates: List[ImportantDate] = Field(default_factory=list)
    document_language: str = "en"


class SummarizeResponse(BaseResponse[SummaryResult]):
    """Response for summarization endpoint."""
    pass


class FullProcessingResult(BaseModel):
    """Complete document processing result."""

    document_id: str
    status: ProcessingStatus
    ocr: Optional[OCRResult] = None
    classification: Optional[ClassificationResult] = None
    extraction: Optional[ExtractionResult] = None
    priority: Optional[PriorityResult] = None
    summary: Optional[SummaryResult] = None
    total_processing_time_ms: float
    steps_completed: List[str] = Field(default_factory=list)
    errors: List[Dict[str, str]] = Field(default_factory=list)


class DocumentProcessResponse(BaseResponse[FullProcessingResult]):
    """Response for full document processing."""
    pass


class EmbeddingResult(BaseModel):
    """Embedding generation result."""

    embeddings: List[List[float]]
    model: str
    dimensions: int
    token_count: int


class EmbeddingResponse(BaseResponse[EmbeddingResult]):
    """Response for embedding endpoint."""
    pass


class SearchResult(BaseModel):
    """Single search result."""

    document_id: str
    score: float
    metadata: Optional[Dict[str, Any]] = None
    snippet: Optional[str] = None


class SemanticSearchResult(BaseModel):
    """Semantic search results."""

    query: str
    results: List[SearchResult]
    total_results: int
    search_time_ms: float


class SemanticSearchResponse(BaseResponse[SemanticSearchResult]):
    """Response for semantic search endpoint."""
    pass


class APIComparisonResult(BaseModel):
    """Result of comparing multiple classification APIs."""

    comparison: Dict[str, ClassificationResult] = Field(..., description="Results from each API")
    recommendation: Dict[str, str] = Field(..., description="Recommended API and reasoning")
    performance_metrics: Optional[Dict[str, float]] = Field(None, description="Performance comparison metrics")


class APIComparisonResponse(BaseResponse[APIComparisonResult]):
    """Response for API comparison endpoint."""
    pass


class BatchClassificationResult(BaseModel):
    """Result of batch classification operation."""

    results: List[ClassificationResult] = Field(..., description="Individual classification results")
    total: int = Field(..., description="Total number of documents processed")
    success_count: int = Field(..., description="Number of successful classifications")
    failed_count: int = Field(..., description="Number of failed classifications")
    processing_time_ms: float = Field(..., description="Total processing time in milliseconds")
    api_provider: str = Field("google_cloud_language", description="Primary API used")


class BatchClassificationResponse(BaseResponse[BatchClassificationResult]):
    """Response for batch classification endpoint."""
    pass


class EntityExtractionResult(BaseModel):
    """Enhanced entity extraction from Natural Language API."""

    entities: List[Dict[str, Any]] = Field(default_factory=list, description="Extracted entities")
    entity_count: int = Field(0, description="Total number of entities found")
    entity_types: List[str] = Field(default_factory=list, description="Types of entities found")
    processing_time_ms: float = Field(0.0, description="Processing time in milliseconds")
    api_provider: str = Field("google_cloud_language", description="API used for extraction")
    confidence_threshold: float = Field(0.5, description="Minimum confidence threshold used")


class EntityExtractionResponse(BaseResponse[EntityExtractionResult]):
    """Response for entity extraction endpoint."""
    pass


class HealthStatus(BaseModel):
    """Health check status."""

    status: str = "healthy"
    version: str
    uptime_seconds: float
    services: Dict[str, str] = Field(default_factory=dict)


class HealthResponse(BaseResponse[HealthStatus]):
    """Response for health check endpoint."""
    pass
