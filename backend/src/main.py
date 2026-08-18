"""
FastAPI Application for DataTrack AI Service (updated).
- Removed /api/v1/ prefix in favor of /api/*
- Lightweight health check
- Global consistent error format
- Token-based demo auth + RBAC dependency
- Batch processing endpoint for full AI pipeline (/api/process/batch/)
- Integrates metrics collector where available
Original: cleaned up version you provided. :contentReference[oaicite:7]{index=7}
"""
import sys
import asyncio
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import time
import logging
from contextlib import asynccontextmanager
from typing import Any, Dict, List

import uvicorn
from fastapi import FastAPI, Request, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, Response

# Imports from your project (kept as in original layout)
from .config.settings import get_settings, Settings
from .schemas.requests import (
    ClassifyRequest, ExtractRequest, PriorityRequest,
    OCRRequest, SummarizeRequest, DocumentProcessRequest,
    EmbeddingRequest, SemanticSearchRequest
)
from .schemas.responses import (
    ClassifyResponse, ExtractResponse, PriorityResponse,
    OCRResponse, SummarizeResponse, DocumentProcessResponse,
    EmbeddingResponse, SemanticSearchResponse, HealthResponse,
    HealthStatus, ProcessingStatus
)
from .services.classifier import ClassifierService
from .services.extractor import ExtractorService
from .services.scorer import ScorerService
from .services.summarizer import SummarizerService
from .models.gemini_client import get_gemini_client
from .models.vision_ocr import VisionOCRService
from .utils.cache import get_cache, CacheService
from .utils.monitoring import MetricsCollector, get_metrics_collector

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

APP_START_TIME = time.time()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown tasks."""
    logger.info("Starting DataTrack AI Service...")
    settings = get_settings()

    try:
        # pre-warm / init critical clients
        _ = get_gemini_client()
        logger.info("Gemini client initialized")

        app.state.metrics = get_metrics_collector()
        logger.info("Metrics collector initialized")
        await app.state.metrics.update_service_health("ai_service", "healthy", 0.0, 0.0)
    except Exception as e:
        logger.error("Startup initialization failed", exc_info=True)
        raise

    logger.info(f"Service started (host={settings.HOST} port={settings.PORT})")
    yield
    logger.info("Shutting down DataTrack AI Service...")


app = FastAPI(
    title="DataTrack AI Service",
    description="AI-powered document processing for KMRL",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Simple consistent error response helpers
def make_error_response(status_code: int, message: str, code: str = "error") -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "error": {"code": code, "message": message},
            "data": None
        }
    )

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    logger.warning(f"HTTP error: {exc.detail} (status {exc.status_code})")
    return make_error_response(exc.status_code, str(exc.detail), code="http_error")

@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled server error")
    return make_error_response(status.HTTP_500_INTERNAL_SERVER_ERROR, "Internal server error", code="server_error")


# Middleware: process time header + gzip + cors
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = (time.time() - start_time) * 1000
    response.headers["X-Process-Time-Ms"] = str(round(process_time, 2))
    return response

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:8080",
        "http://localhost:8001",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8080",
        "http://127.0.0.1:8001",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "Accept",
        "X-Requested-With",
        "Origin",
        "X-Process-Time-Ms",
    ],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Include routers (documents router stays under /api/documents)
from .routers import documents_router
from .routers.realtime import router as realtime_router
from .routers.notifications import router as notifications_router
from .routers.auth import router as auth_router, get_current_user
from .routers.analytics import router as analytics_router
from .routers.chat import router as chat_router

app.include_router(documents_router)
app.include_router(realtime_router)
app.include_router(notifications_router)
app.include_router(auth_router)
app.include_router(analytics_router)
app.include_router(chat_router)

# Dependency factories for services
async def get_classifier() -> ClassifierService:
    return ClassifierService()

async def get_extractor() -> ExtractorService:
    return ExtractorService()

async def get_scorer() -> ScorerService:
    return ScorerService()

async def get_summarizer() -> SummarizerService:
    return SummarizerService()

async def get_ocr_service() -> VisionOCRService:
    return VisionOCRService()

# ----------------------------
# Lightweight health endpoint
# ----------------------------
@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """Lightweight health check suitable for load balancers and quick probes."""
    uptime = time.time() - APP_START_TIME
    settings = get_settings()

    # Basic connectivity checks kept intentionally lightweight (no heavy API calls)
    services: Dict[str, Any] = {
        "app": "healthy",
        "cache": "disabled" if not settings.CACHE_ENABLED else "healthy",
    }

    # record / expose via metrics collector if available
    try:
        metrics_collector = get_metrics_collector()
        await metrics_collector.update_service_health("ai_service", "healthy", 0.0, 0.0)
    except Exception:
        logger.debug("Metrics collector not available during health check", exc_info=True)

    return HealthResponse(
        success=True,
        data=HealthStatus(
            status="healthy",
            version=settings.APP_VERSION,
            uptime_seconds=uptime,
            services=services
        ),
        message="Service healthy",
        error=None,
        processing_time_ms=0.0
    )

# ----------------------------
# AI endpoints (no /v1 prefix)
# ----------------------------
@app.post("/api/classify", response_model=ClassifyResponse, tags=["Classification"])
async def classify_document(
    request: ClassifyRequest,
    classifier: ClassifierService = Depends(get_classifier),
    cache: CacheService = Depends(get_cache)
):
    start_time = time.time()
    try:
        cache_key = f"classify:{hash(request.text[:1000])}"
        cached = await cache.get(cache_key)
        if cached:
            await app.state.metrics.record_cache_operation("classification", hit=True)
            processing_time = (time.time() - start_time) * 1000
            return ClassifyResponse(success=True, data=cached, message="Cached", error=None, processing_time_ms=processing_time)
        await app.state.metrics.record_cache_operation("classification", hit=False)
        result = await classifier.classify(text=request.text, language_hint=request.language_hint, include_reasoning=request.include_reasoning, use_primary_api=True)
        await cache.set(cache_key, result.model_dump(), ttl=3600)
        processing_time = (time.time() - start_time) * 1000
        return ClassifyResponse(success=True, data=result, message="Classified", error=None, processing_time_ms=processing_time)
    except Exception as e:
        logger.exception("Classification failed")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/extract", response_model=ExtractResponse, tags=["Extraction"])
async def extract_entities(request: ExtractRequest, extractor: ExtractorService = Depends(get_extractor)):
    start_time = time.time()
    try:
        result = await extractor.extract(text=request.text, category=request.category, entity_types=request.entity_types, include_summary=request.include_summary)
        processing_time = (time.time() - start_time) * 1000
        return ExtractResponse(success=True, data=result, message="Extracted", error=None, processing_time_ms=processing_time)
    except Exception as e:
        logger.exception("Extraction failed")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/priority", response_model=PriorityResponse, tags=["Priority"])
async def score_priority(request: PriorityRequest, scorer: ScorerService = Depends(get_scorer)):
    start_time = time.time()
    try:
        result = await scorer.score(text=request.text, category=request.category, entities=request.entities, deadline_context=request.deadline_context)
        processing_time = (time.time() - start_time) * 1000
        return PriorityResponse(success=True, data=result, message="Scored", error=None, processing_time_ms=processing_time)
    except Exception as e:
        logger.exception("Priority scoring failed")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/ocr", response_model=OCRResponse, tags=["OCR"])
async def process_ocr(request: OCRRequest, ocr_service: VisionOCRService = Depends(get_ocr_service)):
    start_time = time.time()
    try:
        result = await ocr_service.process(image_base64=request.image_base64, image_url=request.image_url, file_type=request.file_type, enhance_text=request.enhance_text, language_hints=request.language_hints)
        processing_time = (time.time() - start_time) * 1000
        return OCRResponse(success=True, data=result, message="OCR done", error=None, processing_time_ms=processing_time)
    except Exception as e:
        logger.exception("OCR failed")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/summarize", response_model=SummarizeResponse, tags=["Summarization"])
async def summarize_document(request: SummarizeRequest, summarizer: SummarizerService = Depends(get_summarizer)):
    start_time = time.time()
    try:
        result = await summarizer.summarize(text=request.text, category=request.category, priority=request.priority, max_length=request.max_summary_length, include_action_items=request.include_action_items)
        processing_time = (time.time() - start_time) * 1000
        return SummarizeResponse(success=True, data=result, message="Summarized", error=None, processing_time_ms=processing_time)
    except Exception as e:
        logger.exception("Summarization failed")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/process", response_model=DocumentProcessResponse, tags=["Processing"])
async def process_document(
    request: DocumentProcessRequest,
    classifier: ClassifierService = Depends(get_classifier),
    extractor: ExtractorService = Depends(get_extractor),
    scorer: ScorerService = Depends(get_scorer),
    summarizer: SummarizerService = Depends(get_summarizer),
    ocr_service: VisionOCRService = Depends(get_ocr_service)
):
    """
    Full synchronous document processing pipeline. Synchronous by design for this demo (no background queues).
    """
    start_time = time.time()
    steps_completed = []
    errors = []

    try:
        text = request.text

        # OCR if needed
        ocr_result = None
        if request.image_base64 or request.file_url:
            try:
                step_start = time.time()
                ocr_result = await ocr_service.process(image_base64=request.image_base64, image_url=request.file_url, enhance_text=True)
                text = ocr_result.text  # type: ignore
                steps_completed.append({"step": "ocr", "duration_ms": (time.time() - step_start) * 1000, "status": "success"})
            except Exception as e:
                errors.append({"step": "ocr", "error": str(e)})
                if not text:
                    raise HTTPException(status_code=400, detail="OCR failed and no text provided")

        if not text or not text.strip():
            raise HTTPException(status_code=400, detail="No text content available for processing")

        # Classification
        classification_result = None
        try:
            step_start = time.time()
            classification_result = await classifier.classify(text=text, use_primary_api=True)
            steps_completed.append({"step": "classification", "duration_ms": (time.time() - step_start) * 1000, "status": "success"})
        except Exception as e:
            errors.append({"step": "classification", "error": str(e)})

        # Extraction
        extraction_result = None
        try:
            extraction_result = await extractor.extract(text=text, category=(classification_result.category if classification_result else None))
            steps_completed.append({"step": "extraction", "status": "success"})
        except Exception as e:
            errors.append({"step": "extraction", "error": str(e)})

        # Priority scoring
        priority_result = None
        try:
            # Convert entities list to dict format if extraction succeeded
            entities_dict = None
            if extraction_result and extraction_result.entities:
                entities_dict = {"entities": [e.model_dump() for e in extraction_result.entities]}
            priority_result = await scorer.score(text=text, category=(classification_result.category if classification_result else None), entities=entities_dict)
            steps_completed.append({"step": "priority", "status": "success"})
        except Exception as e:
            errors.append({"step": "priority", "error": str(e)})

        # Summarization
        summary_result = None
        try:
            summary_result = await summarizer.summarize(text=text, category=(classification_result.category if classification_result else None), priority=(priority_result.priority_score if priority_result else None))
            steps_completed.append({"step": "summarization", "status": "success"})
        except Exception as e:
            errors.append({"step": "summarization", "error": str(e)})

        total_time = (time.time() - start_time) * 1000
        status = ProcessingStatus.SUCCESS if not errors else ProcessingStatus.PARTIAL if classification_result else ProcessingStatus.FAILED

        from .schemas.responses import FullProcessingResult
        result = FullProcessingResult(
            document_id=request.document_id,
            status=status,
            ocr=ocr_result,
            classification=classification_result,
            extraction=extraction_result,
            priority=priority_result,
            summary=summary_result,
            total_processing_time_ms=total_time,
            steps_completed=steps_completed,
            errors=errors
        )

        return DocumentProcessResponse(success=(status != ProcessingStatus.FAILED), data=result, message="Processed", error=None, processing_time_ms=total_time)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Processing pipeline failed")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/process/batch", response_model=List[DocumentProcessResponse], tags=["Processing"])
async def process_batch(
    requests: List[DocumentProcessRequest],
    current_user: Dict = Depends(get_current_user),
    classifier: ClassifierService = Depends(get_classifier),
    extractor: ExtractorService = Depends(get_extractor),
    scorer: ScorerService = Depends(get_scorer),
    summarizer: SummarizerService = Depends(get_summarizer),
    ocr_service: VisionOCRService = Depends(get_ocr_service)
):
    """
    Batch processing of multiple documents. Runs the same synchronous pipeline for each item.
    Note: for demo only - may be slow if too many items.
    """
    results = []
    for req in requests:
        resp = await process_document(req, classifier, extractor, scorer, summarizer, ocr_service)
        results.append(resp)
    return results

@app.post("/api/embed", response_model=EmbeddingResponse, tags=["Embeddings"])
async def generate_embeddings(request: EmbeddingRequest):
    """Generate embeddings for a list of texts using Gemini embedding model."""
    start_time = time.time()
    try:
        from .models.embeddings import get_embeddings_service
        from .schemas.responses import EmbeddingResult

        svc = get_embeddings_service()
        embeddings = await svc.generate_embeddings_batch(
            texts=request.texts,
            task_type=request.task_type
        )

        processing_time = (time.time() - start_time) * 1000
        result = EmbeddingResult(
            embeddings=embeddings,
            model=request.model,
            dimensions=len(embeddings[0]) if embeddings else 0,
            token_count=sum(len(t) // 4 for t in request.texts)
        )

        return EmbeddingResponse(
            success=True,
            data=result,
            message="Embeddings generated",
            error=None,
            processing_time_ms=processing_time
        )
    except Exception as e:
        logger.exception("Embedding generation failed")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/search", response_model=SemanticSearchResponse, tags=["Search"])
async def semantic_search(request: SemanticSearchRequest):
    start_time = time.time()
    try:
        from .models.embeddings import get_embeddings_service
        from .schemas.responses import SemanticSearchResult, SearchResult

        svc = get_embeddings_service()
        # Use correct parameters from SemanticSearchRequest (filters instead of category_filter/min_score)
        results = await svc.search(query=request.query, top_k=request.top_k, filters=request.filters)

        # Convert results to SearchResult objects if they aren't already
        search_results = []
        for r in results:
            if isinstance(r, dict):
                search_results.append(SearchResult(**r))
            else:
                search_results.append(r)

        search_time_ms = (time.time() - start_time) * 1000
        search_result = SemanticSearchResult(
            query=request.query,
            results=search_results,
            total_results=len(search_results),
            search_time_ms=search_time_ms
        )
        return SemanticSearchResponse(success=True, data=search_result, message="Search complete", error=None, processing_time_ms=search_time_ms)
    except Exception as e:
        logger.exception("Semantic search failed")
        raise HTTPException(status_code=500, detail=str(e))

# Metrics endpoint
@app.get("/metrics", tags=["Monitoring"])
async def get_prometheus_metrics():
    try:
        metrics_collector = get_metrics_collector()
        metrics_data = metrics_collector.get_prometheus_metrics()
        content_type = metrics_collector.get_prometheus_content_type()
        return Response(content=metrics_data, media_type=content_type)
    except Exception:
        return make_error_response(500, "Metrics unavailable")

@app.get("/", tags=["Root"])
async def root():
    settings = get_settings()
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs",
        "health": "/health",
        "endpoints": {
            "classify": "POST /api/classify",
            "extract": "POST /api/extract",
            "priority": "POST /api/priority",
            "ocr": "POST /api/ocr",
            "summarize": "POST /api/summarize",
            "process": "POST /api/process",
            "process_batch": "POST /api/process/batch",
            "embed": "POST /api/embed",
            "search": "POST /api/search"
        }
    }

if __name__ == "__main__":
    settings = get_settings()
    uvicorn.run("src.main:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)
