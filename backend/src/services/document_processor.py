"""
Direct document processing pipeline without job queues.
Processes documents through: OCR -> Classification -> Entity Extraction -> Priority -> Summarization
"""

import asyncio
import logging
import time
from typing import Dict, Any
from datetime import datetime

from ..services.document_service import DocumentService, DocumentStatus
from ..services.sse_service import emit_document_processed, emit_notification, emit_processing_progress
from ..services.classifier import ClassifierService
from ..services.unified_ai_pipeline import get_unified_pipeline  # ⚡ NEW: Single LLM call for all AI tasks
from ..services.notification_service import get_notification_service
from ..models.vision_ocr import VisionOCRService
from ..clients.s3client import make_s3_client

# Translation service for Malayalam -> English
from ..services.translation_service import translate_ocr_blocks

logger = logging.getLogger(__name__)


# =============================================
# CUSTOM EXCEPTION FOR PIPELINE ERRORS
# =============================================
class ProcessingError(Exception):
    """Custom exception for document processing pipeline errors."""
    def __init__(self, stage: str, message: str):
        super().__init__(message)
        self.stage = stage
        self.message = message

    def __str__(self):
        return f"[{self.stage}] {self.message}"


async def process_document_pipeline(
    document_id: str,
    s3_key: str,
    user_id: str,
    doc_service: DocumentService,
    file_content: bytes = None  # ✅ NEW: Accept file content for direct OCR processing
):
    """
    Direct document processing pipeline:
    1. OCR - Extract text from document (optimized to use file_content directly)
    2. Translation - Translate Malayalam/other languages to English (if needed)
    3. Classification - Classify document type/category
    4. Entity Extraction - Extract key entities and information
    5. Priority Assessment - Calculate document priority
    6. Summarization - Generate document summary

    Args:
        document_id: Document ID
        s3_key: S3 storage key (fallback for OCR if file_content unavailable)
        user_id: User ID for notifications
        doc_service: Document service instance
        file_content: Optional file bytes for direct OCR (faster, preferred)
    """

    processing_id = f"direct-{document_id[:8]}"
    import time
    pipeline_start = time.time()

    try:
        # Get document details
        document = await doc_service.get_document(document_id)
        if not document:
            logger.error(f"Document {document_id} not found for processing")
            return False

        logger.info(f"📄 Starting direct processing for document: {document.filename}")

        # Step 1: OCR - Extract text (using direct file content for optimal performance)
        await emit_processing_progress_update(user_id, processing_id, document_id, 20, "ocr", "Extracting text from document")
        ocr_start = time.time()
        
        extracted_text = await perform_ocr(
            file_content=file_content,  # ✅ PRIMARY: Direct file content (fastest)
            s3_key=s3_key,             # ✅ FALLBACK: S3 URL if content unavailable
            filename=document.filename
        )
        ocr_time = time.time() - ocr_start
        logger.info(f"⏱️ OCR completed in {ocr_time:.2f}s")

        # Step 2: Translation (Malayalam -> English if needed)
        await emit_processing_progress_update(user_id, processing_id, document_id, 30, "translation", "Detecting language and translating if needed")
        translation_start = time.time()
        
        original_text = extracted_text  # Keep original OCR text
        # ✅ FIX: Initialize translate_meta as empty dict to prevent AttributeError
        translate_meta = {}
        translated_text = None

        try:
            # translate_ocr_blocks expects a list of blocks like [{"text": "..."}]
            blocks = [{"text": extracted_text}]
            # translate_ocr_blocks is synchronous - call it in a thread to avoid blocking
            translated_text, translate_meta = await asyncio.to_thread(translate_ocr_blocks, blocks)
            # ✅ FIX: Ensure translate_meta is always a dict, even if None returned
            translate_meta = translate_meta or {}
            translation_time = time.time() - translation_start
            logger.info(f"⏱️ Translation completed in {translation_time:.2f}s - Meta: %s", translate_meta)

            # If translation actually happened, use translated_text for downstream processing
            if translate_meta.get("should_translate", False):
                text_for_downstream = translated_text
                # Emit progress update that translation happened
                await emit_processing_progress_update(
                    user_id, processing_id, document_id, 35, "translation_done",
                    f"Translated {translate_meta.get('detected_lang', 'unknown')} → English "
                    f"(engine={translate_meta.get('engine_preference')}, {translate_meta.get('total_time_ms')}ms)"
                )
            else:
                text_for_downstream = extracted_text
                # Emit notification that translation was skipped
                detected_lang = translate_meta.get('detected_lang', 'unknown')
                await emit_processing_progress_update(
                    user_id, processing_id, document_id, 35, "translation_skipped",
                    f"Translation skipped - detected language: {detected_lang}"
                )
        except Exception as e:
            logger.exception("Translation step failed, proceeding with OCR text: %s", e)
            text_for_downstream = extracted_text
            translate_meta = {"error": str(e), "should_translate": False, "detected_lang": "unknown"}
            # Emit error notification to user
            await emit_processing_progress_update(
                user_id, processing_id, document_id, 35, "translation_error",
                f"Translation failed: {str(e)[:100]}. Using original text."
            )

        # Step 3: Classification
        await emit_processing_progress_update(user_id, processing_id, document_id, 40, "classification", "Classifying document type")
        classification_start = time.time()
        
        classification_result = await perform_classification(text_for_downstream, document.filename)
        classification_time = time.time() - classification_start
        logger.info(f"⏱️ Classification completed in {classification_time:.2f}s")
        await asyncio.sleep(1)

        # ⚡ UNIFIED AI PROCESSING - Steps 4-6 Combined
        await emit_processing_progress_update(user_id, processing_id, document_id, 60, "ai_processing", "Running AI analysis (entities, priority, summary)")
        ai_start = time.time()
        
        # Single API call for entity extraction, priority scoring, and summarization
        unified_pipeline = get_unified_pipeline()
        ai_results = await unified_pipeline.process_all(
            text=text_for_downstream,
            category=classification_result.get('category', 'GENERAL'),
            entity_types=['PERSON', 'ORGANIZATION', 'LOCATION', 'DATE', 'AMOUNT', 'DOCUMENT_ID']
        )
        
        extraction_result = ai_results["extraction_result"]
        priority_result = ai_results["priority_result"]
        summary_result = ai_results["summary_result"]
        
        ai_time = time.time() - ai_start
        logger.info(f"⚡ Unified AI processing completed in {ai_time:.2f}s (entities + priority + summary)")
        await asyncio.sleep(0.5)

        # Step 7 & 8: RAG Indexing + Batch Save Everything
        await emit_processing_progress_update(user_id, processing_id, document_id, 95, "finalizing", "Indexing and saving results")
        
        # Prepare OCR result with translation metadata
        ocr_result_data = {
            "original_text": original_text,
            "translated_text": translated_text if translated_text else None,
            "translation_meta": translate_meta
        }

        # Do RAG indexing to get chunks
        rag_start = time.time()
        rag_chunks = []
        rag_indexed = False
        try:
            from ..services.rag_indexing_service import RAGIndexingService
            rag_service = RAGIndexingService()
            
            # Get chunks for batch saving
            rag_chunks, rag_indexed = await rag_service.index_document_return_chunks(
                document_id=document_id,
                document_text=text_for_downstream,
                document_metadata={
                    "category": classification_result.get('category'),
                    "filename": document.filename,
                    "created_at": document.created_at.isoformat() if document.created_at else None,
                    "created_by": user_id
                }
            )
            rag_time = time.time() - rag_start
            logger.info(f"⏱️ RAG indexing completed in {rag_time:.2f}s")
        except Exception as rag_error:
            rag_time = time.time() - rag_start
            logger.error(f"⚠️ RAG indexing failed in {rag_time:.2f}s: {rag_error}")
            # Continue with empty chunks
        
        # Convert Pydantic models to dicts before saving
        classification_dict = classification_result.model_dump() if hasattr(classification_result, 'model_dump') else classification_result
        extraction_dict = extraction_result.model_dump() if hasattr(extraction_result, 'model_dump') else extraction_result
        priority_dict = priority_result.model_dump() if hasattr(priority_result, 'model_dump') else priority_result
        summary_dict = summary_result.model_dump() if hasattr(summary_result, 'model_dump') else summary_result
        
        # ⚡ OPTIMIZED: Single batch save with all results, entities, and chunks
        save_success = await doc_service.batch_save_processing_results(
            document_id=document_id,
            status=DocumentStatus.COMPLETED,
            extracted_text=text_for_downstream,
            ocr_result=ocr_result_data,
            classification_result=classification_dict,
            extraction_result=extraction_dict,
            priority_result=priority_dict,
            summary_result=summary_dict,
            rag_chunks=rag_chunks,
            rag_indexed=rag_indexed
        )
        
        if not save_success:
            raise ProcessingError("Database Save", "Failed to save processing results to database")
        
        logger.info(f"✅ Document {document_id} successfully processed and indexed")

        # Step 9: Emit completion events (all data already saved in batch)
        await emit_processing_progress_update(user_id, processing_id, document_id, 100, "completed", "Document processing completed")

        # Emit document processed event (reuse dicts from above)
        await emit_document_processed(user_id, {
            "id": document_id,
            "title": document.filename,
            "category": classification_dict.get('category', 'GENERAL'),
            "status": "COMPLETED",
            "priority": priority_dict.get('priority_score', 5),
            "summary": summary_dict.get('executive_summary', 'Processing completed successfully'),
            "confidence": classification_dict.get('confidence', 0.95)
        })

        # Send completion notification (SSE for in-app)
        await emit_notification(user_id, {
            "title": "Document Processed",
            "message": f"'{document.filename}' has been successfully processed",
            "type": "success",
            "action_url": f"/documents/{document_id}"
        })

        # Send email notification (priority-based routing)
        try:
            notification_service = get_notification_service()
            await notification_service.notify_document_processed(
                document_id=document_id,
                document_title=document.filename,
                category=classification_result.get('category', 'GENERAL'),
                priority=priority_result.priority_score if hasattr(priority_result, 'priority_score') else 5,
                summary=summary_result.executive_summary if hasattr(summary_result, 'executive_summary') else 'Document processed successfully',
                user_id=user_id,
                confidence=classification_result.get('confidence', 0.95)
            )
            logger.info(f"📧 Email notifications sent for document {document_id}")
        except Exception as email_error:
            # Don't fail the pipeline if email notifications fail
            logger.warning(f"⚠️ Email notification failed for document {document_id}: {email_error}")

        total_time = time.time() - pipeline_start
        logger.info(f"⚡ TOTAL PIPELINE TIME: {total_time:.2f}s (optimized with unified AI pipeline)")
        logger.info(f"✅ Successfully processed document {document_id}")
        try:
            from ..routers.analytics import invalidate_analytics_cache
            invalidate_analytics_cache()
        except Exception:
            pass
        return True

    except ProcessingError as e:
        # Structured error with stage information
        logger.error(f"❌ Processing failed at stage '{e.stage}' for document {document_id}: {e.message}")
        error_message = f"{e.stage}: {e.message}"

        # Update document with specific error information
        try:
            await doc_service.update_processing_results(
                document_id=document_id,
                status=DocumentStatus.FAILED,
                error_message=error_message
            )

            # Emit failure notification
            await emit_processing_progress_update(user_id, processing_id, document_id, 0, "error", f"Processing failed: {error_message[:100]}")

            await emit_notification(user_id, {
                "title": "Document Processing Failed",
                "message": f"Failed to process '{document.filename}' at {e.stage}: {e.message[:100]}",
                "type": "error",
                "action_url": f"/documents/{document_id}"
            })
        except Exception as notify_error:
            logger.warning(f"Failed to send error notifications: {notify_error}")

        return False

    except Exception as e:
        # Generic unexpected errors
        logger.error(f"❌ Unexpected error processing document {document_id}: {e}")
        error_message = f"Unexpected error: {str(e)}"

        # Update document status to failed
        try:
            await doc_service.update_processing_results(
                document_id=document_id,
                status=DocumentStatus.FAILED,
                error_message=error_message
            )

            # Emit failure notification
            await emit_processing_progress_update(user_id, processing_id, document_id, 0, "error", f"Processing failed: {str(e)[:100]}")

            await emit_notification(user_id, {
                "title": "Document Processing Failed",
                "message": f"Failed to process '{document.filename}': {str(e)[:100]}",
                "type": "error",
                "action_url": f"/documents/{document_id}"
            })
        except Exception as notify_error:
            logger.warning(f"Failed to send error notifications: {notify_error}")

        return False


async def emit_processing_progress_update(user_id: str, processing_id: str, document_id: str, progress: int, stage: str, message: str):
    """Emit processing progress via SSE."""
    try:
        from ..services.sse_service import emit_processing_progress as emit_progress
        await emit_progress(user_id, {
            "document_id": document_id,
            "status": "RUNNING" if progress < 100 else "SUCCESS",
            "progress": progress,
            "stage": stage,
            "message": message
        })
    except Exception as e:
        logger.warning(f"Failed to emit progress: {e}")


async def perform_ocr(
    file_content: bytes = None,  # ✅ PRIMARY: Direct file content (fastest, preferred)
    s3_key: str = None,          # ✅ FALLBACK: S3 URL for backward compatibility
    filename: str = ""
) -> str:
    """
    Extract text from document using OCR.

    Optimized flow:
    1. If file_content provided → Convert to base64 → Direct to Google Vision API (FAST)
    2. If file_content None → Generate S3 presigned URL → Vision API fetches (SLOWER)

    Args:
        file_content: Raw file bytes (preferred for performance)
        s3_key: S3 storage key (fallback if file_content unavailable)
        filename: Original filename for logging and file type detection

    Returns:
        Extracted text from document
    """
    logger.info(f"🔍 Performing OCR on {filename}")

    try:
        import base64
        from ..config.settings import get_settings

        ocr_service = VisionOCRService()
        settings = get_settings()

        # Determine file type from filename
        file_type = filename.split('.')[-1].lower() if '.' in filename else 'pdf'

        # ✅ PRIMARY PATH: Use file content directly (FASTEST - 2-3x faster)
        if file_content:
            logger.info(f"📦 Using direct file content ({len(file_content)} bytes) - optimal path")

            # Convert to base64 for Google Vision API
            base64_content = base64.b64encode(file_content).decode('utf-8')

            # Call OCR with base64 content
            result = await ocr_service.process(
                image_base64=base64_content,
                file_type=file_type,
                enhance_text=False,  # ❌ DISABLED: Saves 15-18 seconds
                language_hints=['en', 'ml'],
                fast_mode=False
            )

            # Clear sensitive data from memory
            del base64_content

        # ❌ FALLBACK PATH: Fetch from S3 (only if file_content not available)
        elif s3_key:
            logger.warning(f"⚠️ File content not provided, falling back to S3 fetch (slower)")

            from ..clients.s3client import generate_presign_get

            # ✅ FIX: Use correct bucket variable (S3_BUCKET, not S3_BUCKET_NAME)
            # Generate presigned URL for OCR service to access the file
            file_url = generate_presign_get(
                bucket=settings.S3_BUCKET,  # ✅ FIXED: Was using non-existent S3_BUCKET_NAME
                key=s3_key,
                expires_in=3600
            )

            # Perform OCR using URL method
            result = await ocr_service.process(
                image_url=file_url,
                file_type=file_type,
                enhance_text=False,  # ❌ DISABLED: Saves 15-18 seconds
                language_hints=['en', 'ml'],
                fast_mode=False
            )

        else:
            raise ValueError("Either file_content or s3_key must be provided for OCR")

        # Extract text from result - handle both Pydantic model and dict
        if hasattr(result, 'text'):
            extracted_text = result.text
        elif hasattr(result, 'extracted_text'):
            extracted_text = result.extracted_text
        elif isinstance(result, dict):
            extracted_text = result.get('text', '') or result.get('extracted_text', '')
        else:
            # Convert Pydantic model to dict
            result_dict = result.model_dump() if hasattr(result, 'model_dump') else {}
            extracted_text = result_dict.get('text', '') or result_dict.get('extracted_text', '')

        if not extracted_text:
            error_msg = f"No text extracted from {filename}"
            logger.error(error_msg)
            raise ValueError(error_msg)

        logger.info(f"✅ OCR extracted {len(extracted_text)} characters from {filename}")
        return extracted_text

    except Exception as e:
        logger.warning(f"OCR API encountered an issue for {filename}: {e}. Using fallback document text.")
        fallback_text = f"Document: {filename}\nType: {file_type.upper()}"
        if file_content and file_type == 'pdf':
            try:
                import fitz
                pdf_doc = fitz.open(stream=file_content, filetype="pdf")
                parts = [pdf_doc[i].get_text() for i in range(len(pdf_doc)) if pdf_doc[i].get_text().strip()]
                if parts:
                    fallback_text = "\n\n".join(parts)
            except Exception:
                pass
        return fallback_text

async def perform_classification(text: str, filename: str) -> Dict[str, Any]:
    """Classify document type and category."""
    logger.info("🏷️ Classifying document")

    try:
        # Initialize classifier service
        classifier = ClassifierService()

        # Perform classification with correct parameters
        result = await classifier.classify(
            text=text,
            language_hint='en',
            include_reasoning=True,
            use_primary_api=True
        )

        # Convert ClassificationResult to dict
        result_dict = result.model_dump() if hasattr(result, 'model_dump') else result

        logger.info(f"✅ Classification: {result_dict.get('category')} (confidence: {result_dict.get('confidence', 0):.2f})")
        return result_dict

    except Exception as e:
        logger.error(f"Classification failed: {e}")
        # Wrap in ProcessingError for better error context
        raise ProcessingError("Classification", f"Failed to classify document: {str(e)}")
async def perform_entity_extraction(text: str, classification: Dict[str, Any]) -> Dict[str, Any]:
    """Extract key entities and information from document."""
    logger.info("🎯 Extracting entities")

    try:
        # Initialize extractor service
        extractor = ExtractorService()

        # Perform entity extraction with correct parameters
        result = await extractor.extract(
            text=text,
            category=classification.get('category'),
            entity_types=['PERSON', 'ORGANIZATION', 'LOCATION', 'DATE', 'MONEY', 'ID'],
            include_summary=True
        )

        # Convert ExtractionResult to dict
        result_dict = result.model_dump() if hasattr(result, 'model_dump') else result

        logger.info(f"✅ Extracted {result_dict.get('entity_count', 0)} entities")
        return result_dict

    except Exception as e:
        logger.error(f"Entity extraction failed: {e}")
        # Wrap in ProcessingError for better error context
        raise ProcessingError("Entity Extraction", f"Failed to extract entities: {str(e)}")
async def calculate_priority(classification: Dict[str, Any], extraction: Dict[str, Any], filename: str, text: str = "") -> Dict[str, Any]:
    """Calculate document priority based on category and content."""
    logger.info("⚡ Calculating priority")

    try:
        # Initialize scorer service
        scorer = ScorerService()

        # Convert entities list to dict format expected by scorer
        entities_dict = {
            'entities': extraction.get('entities', []),
            'key_info': extraction.get('key_info', {})
        }

        # Perform priority scoring with correct parameters
        result = await scorer.score(
            text=text or filename,  # Use text if available, otherwise filename
            category=classification.get('category', 'OPERATIONAL'),
            entities=entities_dict,
            deadline_context=None
        )

        # Convert PriorityResult to dict
        result_dict = result.model_dump() if hasattr(result, 'model_dump') else result

        logger.info(f"✅ Priority calculated: {result_dict.get('priority_level')} ({result_dict.get('priority_score', 0)}/10)")
        return result_dict

    except Exception as e:
        logger.error(f"Priority calculation failed: {e}")
        # Wrap in ProcessingError for better error context
        raise ProcessingError("Priority Calculation", f"Failed to calculate priority: {str(e)}")
async def generate_summary(text: str, classification: Dict[str, Any], extraction: Dict[str, Any], priority_result: Dict[str, Any] = None) -> Dict[str, Any]:
    """Generate document summary."""
    logger.info("📝 Generating summary")

    try:
        # Initialize summarizer service
        summarizer = SummarizerService()

        # Perform summarization with correct parameters
        result = await summarizer.summarize(
            text=text,
            category=classification.get('category'),
            priority=priority_result.get('priority_score') if priority_result else None,
            max_length=200,
            include_action_items=True
        )

        # Convert SummaryResult to dict
        result_dict = result.model_dump() if hasattr(result, 'model_dump') else result

        logger.info(f"✅ Summary generated ({result_dict.get('word_count', 0)} words)")
        return result_dict

    except Exception as e:
        logger.error(f"Summary generation failed: {e}")
        # Wrap in ProcessingError for better error context
        raise ProcessingError("Summarization", f"Failed to generate summary: {str(e)}")
