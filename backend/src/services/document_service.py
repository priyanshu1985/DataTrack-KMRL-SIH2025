"""
Database service for document operations.
Handles CRUD operations for documents table using Supabase.
"""

import asyncio
import functools
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any, Tuple
from uuid import uuid4

from supabase import Client

from ..config.settings import get_settings
from ..schemas.documents import DocumentStatus, DocumentCategory, DocumentMetadata, DocumentSearchRequest
from ..clients.supabase_client import get_supabase_admin

logger = logging.getLogger(__name__)


# =============================================
# ASYNC HELPER FOR BLOCKING SUPABASE CALLS
# =============================================
async def run_sync(f, *args, **kwargs):
    """Run a synchronous function in a thread to avoid blocking the event loop."""
    return await asyncio.to_thread(functools.partial(f, *args, **kwargs))


# =============================================
# JSONB SERIALIZATION HELPER
# =============================================
def _to_plain(obj):
    """
    Convert Pydantic models, dataclass-like objects, or complex types to JSON-serializable primitives.
    Prevents serialization errors when saving to JSONB columns.
    """
    try:
        if obj is None:
            return None
        # Pydantic v2 models
        if hasattr(obj, "model_dump"):
            return obj.model_dump()
        # Pydantic v1 models
        if hasattr(obj, "dict"):
            return obj.dict()
        # Primitives and dict/list pass-through
        return obj
    except Exception as e:
        # Last-resort: convert to string to avoid DB crash
        logger.warning(f"Failed to serialize object to plain dict, converting to string: {e}")
        return str(obj)


def _normalize_status(status: str) -> str:
    """Normalize legacy status values to current enum values."""
    status_map = {
        "UPLOADED": "UPLOADING",  # Legacy status -> current enum
        "PENDING": "UPLOADING",   # Legacy status -> current enum
    }
    return status_map.get(status, status)


def _normalize_document_data(doc_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize document data from DB to match Pydantic enum expectations.
    Converts DB text fields to enum-compatible values safely.
    """
    # Normalize status (handles legacy values)
    if "status" in doc_data and doc_data["status"]:
        doc_data["status"] = _normalize_status(doc_data["status"])

    # Normalize category - ensure it's a valid enum value or None
    if "category" in doc_data:
        category_value = doc_data["category"]
        if category_value:
            # DB stores as text, Pydantic expects enum
            # If it's already a valid enum value, keep it; otherwise log warning
            try:
                # Validate it's a valid DocumentCategory value
                DocumentCategory(category_value)
            except ValueError:
                logger.warning(f"Invalid category value '{category_value}', setting to None")
                doc_data["category"] = None
        # else already None, keep as-is

    return doc_data


class DocumentService:
    """Service for document database operations."""

    def __init__(self):
        self.settings = get_settings()
        self._supabase: Optional[Client] = None
        self._mock_documents: Dict[str, Any] = {}  # For demo fallback

    def _extract_title_from_filename(self, filename: str) -> str:
        """
        Extract a clean title from filename.
        Examples:
          'report-Q4-2025.pdf' -> 'Report Q4 2025'
          'SAFETY_AUDIT_NOV.pdf' -> 'Safety Audit Nov'
          'engineering_spec.pdf' -> 'Engineering Spec'
        """
        import re

        # Remove file extension
        title = filename.rsplit('.', 1)[0] if '.' in filename else filename

        # Replace underscores and hyphens with spaces
        title = title.replace('_', ' ').replace('-', ' ')

        # Capitalize each word
        title = title.title()

        # Remove extra spaces
        title = re.sub(r'\s+', ' ', title).strip()

        return title if title else filename

    @property
    def supabase(self) -> Optional[Client]:
        """
        Get Supabase admin client with SERVICE_ROLE key.

        Uses centralized client from clients/supabase_client.py to ensure
        server-side operations always use SERVICE_ROLE key, never ANON key.
        This bypasses RLS and allows server writes.

        Returns:
            Optional[Client]: Supabase admin client, or None if unavailable
        """
        if not self._supabase:
            try:
                # ✅ Use centralized admin client (SERVICE_ROLE key only)
                self._supabase = get_supabase_admin()
                logger.info("Supabase admin client initialized for DocumentService")
            except Exception as e:
                logger.error(f"Failed to get Supabase admin client: {e}")
                # Return None to allow fallback behavior
                return None
        return self._supabase

    async def create_document(
        self,
        filename: str,
        content_type: str,
        file_size: int,
        created_by: str,
        category: Optional[DocumentCategory] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Create a new document record in pending status.

        Returns:
            str: Document ID
        """
        document_id = str(uuid4())

        # Check if Supabase client is available
        if not self.supabase:
            logger.warning("Supabase unavailable - using mock document creation")
            # ✅ FIX: Extract title for mock documents too
            title = self._extract_title_from_filename(filename)
            # Store in memory for demo
            self._mock_documents[document_id] = {
                "id": document_id,
                "filename": filename,
                "title": title,  # ✅ Use extracted title
                "content_type": content_type,
                "file_size": file_size,
                "status": DocumentStatus.UPLOADING.value,
                "category": category.value if category else None,
                "created_by": created_by,
                "metadata": metadata or {},
                "created_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat()
            }
            logger.info(f"Mock: Created document {document_id}: {filename}")
            return document_id

        try:
            # ✅ FIX: Extract clean title from filename
            title = self._extract_title_from_filename(filename)

            # Insert document record
            insert_data = {
                "id": document_id,
                "filename": filename,
                "title": title,  # ✅ FIX: Use extracted title instead of raw filename
                "content_type": content_type,
                "file_size": file_size,
                "status": DocumentStatus.UPLOADING.value,
                "category": category.value if category else None,
                "created_by": created_by,
                "metadata": metadata or {}
            }

            # ✅ Run blocking Supabase call in thread to avoid blocking event loop
            def _insert(data):
                return self.supabase.table("documents").insert(data).execute()

            try:
                result = await run_sync(_insert, insert_data)
            except Exception as insert_err:
                # If foreign key fails because user is not in users table yet, fallback to created_by=None
                if "foreign key" in str(insert_err).lower() or "23503" in str(insert_err):
                    logger.warning(f"User {created_by} not found in users table, falling back to created_by=None")
                    fallback_data = dict(insert_data)
                    fallback_data["created_by"] = None
                    result = await run_sync(_insert, fallback_data)
                else:
                    raise insert_err

            if not result.data:
                raise Exception("Failed to create document record - no data returned")

            logger.info(f"Created document {document_id}: {filename}")
            return document_id

        except Exception as e:
            logger.error(f"Error creating document: {e}")
            logger.error(f"Exception type: {type(e)}")
            logger.error(f"Exception details: {repr(e)}")
            raise

    async def update_document_s3_key(self, document_id: str, s3_key: str) -> bool:
        """
        Update document with S3 key after presigned URL generation.

        Args:
            document_id: Document ID
            s3_key: S3 object key

        Returns:
            bool: Success status
        """
        try:
            if not self.supabase:
                logger.warning("Supabase not available - skipping S3 key update")
                return True

            # ✅ FIX: Run blocking Supabase call in thread
            def _update():
                return self.supabase.table("documents").update({
                    "s3_key": s3_key,
                    "updated_at": datetime.utcnow().isoformat()
                }).eq("id", document_id).execute()
            result = await run_sync(_update)

            if not result.data:
                logger.error(f"Document {document_id} not found for S3 key update")
                return False

            logger.info(f"Updated document {document_id} with S3 key: {s3_key}")
            return True

        except Exception as e:
            logger.error(f"Error updating document S3 key: {e}")
            return False

    async def update_document_uploaded(
        self,
        document_id: str,
        s3_key: str,
        actual_file_size: int,
        etag: Optional[str] = None
    ) -> bool:
        """
        Mark document as uploaded and store S3 metadata.

        Args:
            document_id: Document ID
            s3_key: S3 object key
            actual_file_size: Actual uploaded file size
            etag: S3 ETag for verification

        Returns:
            bool: Success status
        """
        try:
            # Update document with S3 info
            update_data = {
                "s3_key": s3_key,
                "file_size": actual_file_size,
                "status": DocumentStatus.UPLOADING.value,
                "updated_at": datetime.utcnow().isoformat()
            }

            if etag:
                if not update_data.get("metadata"):
                    update_data["metadata"] = {}
                update_data["metadata"]["s3_etag"] = etag

            # ✅ FIX: Run blocking Supabase call in thread
            def _update():
                return self.supabase.table("documents").update(
                    update_data
                ).eq("id", document_id).execute()
            result = await run_sync(_update)

            if not result.data:
                logger.error(f"Document {document_id} not found for upload update")
                return False

            logger.info(f"Updated document {document_id} as uploaded: {s3_key}")
            return True

        except Exception as e:
            logger.error(f"Error updating document upload status: {e}")
            return False

    async def update_document_status(self, document_id: str, status: DocumentStatus) -> bool:
        """
        Update document status.

        Args:
            document_id: Document ID
            status: New status

        Returns:
            bool: Success status
        """
        try:
            # ✅ FIX: Run blocking Supabase call in thread
            def _update():
                return self.supabase.table("documents").update({
                    "status": status.value,
                    "updated_at": datetime.utcnow().isoformat()
                }).eq("id", document_id).execute()
            result = await run_sync(_update)

            if not result.data:
                logger.error(f"Document {document_id} not found for status update")
                return False

            logger.info(f"Updated document {document_id} status to {status.value}")
            return True

        except Exception as e:
            logger.error(f"Error updating document status: {e}")
            return False

    async def start_processing(self, document_id: str) -> bool:
        """
        Mark document as processing and create initial processing job.

        Args:
            document_id: Document ID

        Returns:
            bool: Success status
        """
        try:
            # Update document status
            # ✅ FIX: Run blocking Supabase call in thread
            def _update():
                return self.supabase.table("documents").update({
                    "status": DocumentStatus.PROCESSING.value,
                    "updated_at": datetime.utcnow().isoformat()
                }).eq("id", document_id).execute()
            doc_result = await run_sync(_update)

            if not doc_result.data:
                logger.error(f"Document {document_id} not found")
                return False

            logger.info(f"Started processing for document {document_id}")
            return True

        except Exception as e:
            logger.error(f"Error starting document processing: {e}")
            return False

    async def batch_save_processing_results(
        self,
        document_id: str,
        ocr_result: Optional[Dict[str, Any]] = None,
        classification_result: Optional[Dict[str, Any]] = None,
        extraction_result: Optional[Dict[str, Any]] = None,
        priority_result: Optional[Dict[str, Any]] = None,
        summary_result: Optional[Dict[str, Any]] = None,
        extracted_text: Optional[str] = None,
        status: Optional[DocumentStatus] = None,
        error_message: Optional[str] = None,
        rag_chunks: Optional[List[Dict[str, Any]]] = None,
        rag_indexed: bool = False
    ) -> bool:
        """
        ⚡ OPTIMIZED: Batch save all processing results, entities, chunks, and version in minimal calls.
        
        Combines what used to be 8 separate calls into just 3:
        1. INSERT entities (if any)
        2. INSERT document_chunks (if any)
        3. UPDATE document with all results + INSERT version (in transaction if possible)
        
        Args:
            document_id: Document ID
            ocr_result: OCR processing result
            classification_result: Classification result
            extraction_result: Entity extraction result
            priority_result: Priority scoring result
            summary_result: Summarization result
            extracted_text: Full extracted text
            status: New document status
            error_message: Error message if processing failed
            rag_chunks: List of RAG chunks to save (replaces separate save_document_chunk calls)
            rag_indexed: Whether RAG indexing completed successfully
            
        Returns:
            bool: Success status
        """
        try:
            # Get document for version creation
            doc = await self.get_document(document_id)
            if not doc:
                logger.error(f"Document {document_id} not found")
                return False
            
            # === CALL 1: Batch insert entities (if any) ===
            entities = []
            if extraction_result and isinstance(extraction_result, dict):
                extraction_plain = _to_plain(extraction_result)
                if isinstance(extraction_plain, dict):
                    entities = extraction_plain.get("entities", [])
            
            if entities and isinstance(entities, list):
                entity_records = []
                for entity in entities:
                    entity_records.append({
                        "id": str(uuid4()),
                        "document_id": document_id,
                        "entity_type": entity.get("type", "UNKNOWN"),
                        "entity_value": entity.get("value", ""),
                        "value_normalized": entity.get("normalized"),
                        "confidence": entity.get("confidence", 0.0),
                        "span": entity.get("span"),
                        "raw": entity
                    })
                
                def _insert_entities():
                    return self.supabase.table('entities').insert(entity_records).execute()
                await run_sync(_insert_entities)
                logger.info(f"💾 Batch saved {len(entity_records)} entities")
            
            # === CALL 2: Batch insert RAG chunks (if any) ===
            if rag_chunks and isinstance(rag_chunks, list):
                chunk_records = []
                for chunk in rag_chunks:
                    chunk_records.append({
                        "id": chunk.get("id", str(uuid4())),
                        "document_id": document_id,
                        "chunk_index": chunk.get("chunk_index"),
                        "chunk_text": chunk.get("chunk_text"),
                        "vector_id": chunk.get("vector_id"),
                        "metadata": chunk.get("metadata", {})
                    })
                
                def _insert_chunks():
                    return self.supabase.table('document_chunks').insert(chunk_records).execute()
                await run_sync(_insert_chunks)
                logger.info(f"💾 Batch saved {len(chunk_records)} RAG chunks")
            
            # === CALL 3a: Create version record ===
            version_id = None
            if status == DocumentStatus.COMPLETED and extracted_text:
                version_data = {
                    "id": str(uuid4()),
                    "document_id": document_id,
                    "storage_path": doc.s3_key or f"documents/{doc.created_by}/{document_id}/processed",
                    "s3_key": doc.s3_key,
                    "storage_provider": "s3",
                    "mime_type": doc.content_type,
                    "size_bytes": doc.file_size,
                    "uploader_id": doc.created_by,
                    "metadata": {
                        "ocr_result": _to_plain(ocr_result),
                        "classification_result": _to_plain(classification_result),
                        "extraction_result": _to_plain(extraction_result),
                        "priority_result": _to_plain(priority_result),
                        "summary_result": _to_plain(summary_result),
                        "extracted_text_preview": extracted_text[:1000] if extracted_text else None,
                        "processing_timestamp": datetime.utcnow().isoformat()
                    }
                }
                
                def _insert_version():
                    return self.supabase.table("document_versions").insert(version_data).execute()
                version_result = await run_sync(_insert_version)
                
                if version_result.data:
                    version_id = version_result.data[0]["id"]
                    logger.info(f"✅ Created version {version_id}")
            
            # === CALL 3b: Update document with ALL fields in one call ===
            update_data = {
                "updated_at": datetime.utcnow().isoformat()
            }
            
            # Extract and set all fields from processing results
            if ocr_result:
                update_data["ocr_result"] = _to_plain(ocr_result)
                ocr_plain = _to_plain(ocr_result)
                if isinstance(ocr_plain, dict):
                    translation_meta = ocr_plain.get("translation_meta", {})
                    if isinstance(translation_meta, dict):
                        detected_lang = translation_meta.get("detected_lang")
                        if detected_lang:
                            update_data["language"] = detected_lang
            
            if classification_result:
                update_data["classification_result"] = _to_plain(classification_result)
                classification_plain = _to_plain(classification_result)
                if isinstance(classification_plain, dict):
                    if "category" in classification_plain:
                        update_data["category"] = classification_plain["category"]
                    if "subcategory" in classification_plain:
                        update_data["subcategory"] = classification_plain["subcategory"]
                    if "confidence" in classification_plain:
                        update_data["confidence"] = classification_plain["confidence"]
            
            if extraction_result:
                update_data["extraction_result"] = _to_plain(extraction_result)
            
            if priority_result:
                update_data["priority_result"] = _to_plain(priority_result)
                priority_plain = _to_plain(priority_result)
                if isinstance(priority_plain, dict):
                    priority_score = priority_plain.get("priority_score")
                    if priority_score is not None:
                        update_data["priority"] = priority_score
            
            if summary_result:
                update_data["summary_result"] = _to_plain(summary_result)
                summary_plain = _to_plain(summary_result)
                if isinstance(summary_plain, dict):
                    executive_summary = summary_plain.get("executive_summary")
                    if executive_summary:
                        update_data["summary"] = executive_summary
            
            if extracted_text:
                update_data["extracted_text"] = extracted_text[:10000]
            
            if status:
                update_data["status"] = status.value
            
            if error_message:
                update_data["error_message"] = error_message
            
            # Add version reference if created
            if version_id:
                update_data["current_version_id"] = version_id
            
            # Single UPDATE with all fields
            def _update():
                return self.supabase.table("documents").update(
                    update_data
                ).eq("id", document_id).execute()
            result = await run_sync(_update)
            
            if not result.data:
                logger.error(f"Document {document_id} update failed")
                return False
            
            logger.info(f"✅ Batch saved all processing results for {document_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error in batch_save_processing_results: {e}")
            return False

    async def update_processing_results(
        self,
        document_id: str,
        ocr_result: Optional[Dict[str, Any]] = None,
        classification_result: Optional[Dict[str, Any]] = None,
        extraction_result: Optional[Dict[str, Any]] = None,
        priority_result: Optional[Dict[str, Any]] = None,
        summary_result: Optional[Dict[str, Any]] = None,
        extracted_text: Optional[str] = None,
        status: Optional[DocumentStatus] = None,
        error_message: Optional[str] = None
    ) -> bool:
        """
        Update document with processing results.

        Args:
            document_id: Document ID
            ocr_result: OCR processing result
            classification_result: Classification result
            extraction_result: Entity extraction result
            priority_result: Priority scoring result
            summary_result: Summarization result
            extracted_text: Full extracted text
            status: New document status
            error_message: Error message if processing failed

        Returns:
            bool: Success status
        """
        try:
            # Build update data
            update_data = {
                "updated_at": datetime.utcnow().isoformat()
            }

            # ✅ FIX: Extract language from OCR result
            if ocr_result:
                update_data["ocr_result"] = _to_plain(ocr_result)
                ocr_plain = _to_plain(ocr_result)
                if isinstance(ocr_plain, dict):
                    # Extract language from translation_meta.detected_lang
                    translation_meta = ocr_plain.get("translation_meta", {})
                    if isinstance(translation_meta, dict):
                        detected_lang = translation_meta.get("detected_lang")
                        if detected_lang:
                            update_data["language"] = detected_lang
                            logger.info(f"Extracted language: {detected_lang}")

            # ✅ FIX: Extract category, subcategory, and confidence from classification
            if classification_result:
                update_data["classification_result"] = _to_plain(classification_result)
                classification_plain = _to_plain(classification_result)
                if isinstance(classification_plain, dict):
                    if "category" in classification_plain:
                        update_data["category"] = classification_plain["category"]
                    if "subcategory" in classification_plain:
                        update_data["subcategory"] = classification_plain["subcategory"]
                        logger.info(f"Extracted subcategory: {classification_plain['subcategory']}")
                    if "confidence" in classification_plain:
                        update_data["confidence"] = classification_plain["confidence"]
                        logger.info(f"Extracted confidence: {classification_plain['confidence']}")

            # ✅ FIX: Store extraction result (entities will be saved separately below)
            if extraction_result:
                update_data["extraction_result"] = _to_plain(extraction_result)

            # ✅ FIX: Extract priority from priority_result
            if priority_result:
                update_data["priority_result"] = _to_plain(priority_result)
                priority_plain = _to_plain(priority_result)
                if isinstance(priority_plain, dict):
                    priority_score = priority_plain.get("priority_score")
                    if priority_score is not None:
                        update_data["priority"] = priority_score
                        logger.info(f"Extracted priority: {priority_score}")

            # ✅ FIX: Extract summary from summary_result
            if summary_result:
                update_data["summary_result"] = _to_plain(summary_result)
                summary_plain = _to_plain(summary_result)
                if isinstance(summary_plain, dict):
                    executive_summary = summary_plain.get("executive_summary")
                    if executive_summary:
                        update_data["summary"] = executive_summary
                        logger.info(f"Extracted summary: {executive_summary[:100]}...")

            if extracted_text:
                update_data["extracted_text"] = extracted_text[:10000]  # Limit text length
            if status:
                update_data["status"] = status.value
            if error_message:
                update_data["error_message"] = error_message

            # Update document
            # ✅ FIX: Run blocking Supabase call in thread
            def _update():
                return self.supabase.table("documents").update(
                    update_data
                ).eq("id", document_id).execute()
            result = await run_sync(_update)

            if not result.data:
                logger.error(f"Document {document_id} not found for results update")
                return False

            # ✅ FIX: Save entities to separate entities table
            if extraction_result and isinstance(extraction_result, dict):
                extraction_plain = _to_plain(extraction_result)
                if isinstance(extraction_plain, dict):
                    entities = extraction_plain.get("entities", [])
                    if entities and isinstance(entities, list):
                        logger.info(f"Saving {len(entities)} entities for document {document_id}")
                        await self.save_entities(document_id, entities)
                    else:
                        logger.info(f"No entities to save for document {document_id}")

            # If processing completed successfully, create document version
            if status == DocumentStatus.COMPLETED and extracted_text:
                await self._create_document_version(
                    document_id, extracted_text, {
                        "ocr_result": ocr_result,
                        "classification_result": classification_result,
                        "extraction_result": extraction_result,
                        "priority_result": priority_result,
                        "summary_result": summary_result
                    }
                )

            logger.info(f"Updated processing results for document {document_id}")
            return True

        except Exception as e:
            logger.error(f"Error updating processing results: {e}")
            return False

    async def _create_document_version(
        self,
        document_id: str,
        content: str,
        processing_results: Dict[str, Any]
    ):
        """Create a document version matching actual schema from 001_initial_schema.sql"""
        try:
            # Get parent document for metadata
            doc = await self.get_document(document_id)
            if not doc:
                logger.warning(f"Cannot create version - document {document_id} not found")
                return

            # Match actual schema columns from 001_initial_schema.sql
            # Columns: id, document_id, storage_path, storage_provider, sha256, mime_type,
            # size_bytes, uploaded_at (DEFAULT now()), uploader_id, metadata
            version_data = {
                "id": str(uuid4()),
                "document_id": document_id,
                "storage_path": doc.s3_key or f"documents/{doc.created_by}/{document_id}/processed",
                "s3_key": doc.s3_key,
                "storage_provider": "s3",  # ✅ FIX: consistent with deployments on S3 Storage
                "mime_type": doc.content_type,
                "size_bytes": doc.file_size,
                "uploader_id": doc.created_by,
                "metadata": {
                    # ✅ FIX: Ensure all processing_results values are serialized to plain JSON
                    **{k: _to_plain(v) for k, v in (processing_results or {}).items()},
                    "extracted_text_preview": content[:1000] if content else None,
                    "processing_timestamp": datetime.utcnow().isoformat()
                }
                # uploaded_at uses DEFAULT now() - don't insert manually
            }

            # ✅ Run blocking Supabase call in thread
            def _insert_version(data):
                return self.supabase.table("document_versions").insert(data).execute()

            try:
                version_result = await run_sync(_insert_version, version_data)
            except Exception as v_err:
                if "foreign key" in str(v_err).lower() or "23503" in str(v_err):
                    fallback_v_data = dict(version_data)
                    fallback_v_data["uploader_id"] = None
                    version_result = await run_sync(_insert_version, fallback_v_data)
                else:
                    raise v_err

            # Update document to point to this version
            if version_result.data:
                version_id = version_result.data[0]["id"]
                # ✅ FIX: Run blocking Supabase call in thread
                def _update_version():
                    return self.supabase.table("documents").update({
                        "current_version_id": version_id
                    }).eq("id", document_id).execute()
                await run_sync(_update_version)
                logger.info(f"✅ Created document version {version_id} for document {document_id}")

        except Exception as e:
            # Non-critical - log warning but don't break upload flow
            logger.warning(f"Non-critical: Document version creation failed for {document_id}: {e}")

    async def get_document(self, document_id: str, user_id: Optional[str] = None) -> Optional[DocumentMetadata]:
        """
        Get document by ID.

        Args:
            document_id: Document ID
            user_id: User ID for access control (optional for admin)

        Returns:
            DocumentMetadata or None if not found
        """
        # Check mock storage first if Supabase unavailable
        if not self.supabase:
            if document_id in self._mock_documents:
                doc_data = self._mock_documents[document_id]
                logger.info(f"Mock: Retrieved document {document_id}")
                doc_data = _normalize_document_data(doc_data)
                return DocumentMetadata(**doc_data)
            return None

        try:
            # ✅ FIX: Run blocking Supabase call in thread
            def _query():
                query = self.supabase.table("documents").select("*").eq("id", document_id)
                # Add user filter if provided (RLS will handle this automatically)
                if user_id:
                    query = query.eq("created_by", user_id)
                return query.execute()
            result = await run_sync(_query)

            if not result.data:
                return None

            doc_data = result.data[0]
            # Normalize DB data (status, category) before constructing Pydantic model
            doc_data = _normalize_document_data(doc_data)
            return DocumentMetadata(**doc_data)

        except Exception as e:
            logger.error(f"Error getting document {document_id}: {e}")
            return None

    async def list_documents(
        self,
        user_id: Optional[str] = None,
        search_params: Optional[DocumentSearchRequest] = None
    ) -> Tuple[List[DocumentMetadata], int]:
        """
        List documents with filtering, full-text search, and sorting.

        Args:
            user_id: User ID for filtering (optional for admin)
            search_params: Search and filter parameters

        Returns:
            Tuple of (documents, total_count)
        """
        try:
            # Build base query
            query = self.supabase.table("documents").select("*", count="exact")

            # Apply user filter if provided
            if user_id:
                query = query.eq("created_by", user_id)

            # Apply search filters
            if search_params:
                if search_params.category:
                    query = query.eq("category", search_params.category.value)
                if search_params.status:
                    query = query.eq("status", search_params.status.value)
                if search_params.created_by:
                    query = query.eq("created_by", search_params.created_by)
                if search_params.date_from:
                    query = query.gte("created_at", search_params.date_from.isoformat())
                if search_params.date_to:
                    query = query.lte("created_at", search_params.date_to.isoformat())

                # ✅ NEW: Language filter
                if search_params.language:
                    query = query.eq("language", search_params.language)

                # ✅ NEW: Priority range filters
                if search_params.min_priority is not None:
                    query = query.gte("priority", search_params.min_priority)
                if search_params.max_priority is not None:
                    query = query.lte("priority", search_params.max_priority)

                # ✅ ENHANCED: Full-text search with fallback to ILIKE
                if search_params.query:
                    # Use PostgreSQL full-text search if query is complex enough
                    search_query = search_params.query.strip()
                    if len(search_query) >= 3:
                        # Full-text search on extracted_text (uses GIN index)
                        # Note: Supabase PostgREST supports textSearch filter
                        try:
                            # Try full-text search first (uses idx_documents_extracted_text)
                            query = query.text_search("extracted_text", f"'{search_query}'", config="simple")
                        except:
                            # Fallback to ILIKE if full-text search fails
                            query = query.or_(
                                f"filename.ilike.%{search_query}%,"
                                f"extracted_text.ilike.%{search_query}%,"
                                f"title.ilike.%{search_query}%"
                            )
                    else:
                        # For short queries, use ILIKE
                        query = query.or_(
                            f"filename.ilike.%{search_query}%,"
                            f"title.ilike.%{search_query}%"
                        )

                # ✅ NEW: Dynamic sorting
                sort_by = search_params.sort_by or "created_at"
                sort_order = search_params.sort_order or "desc"

                # Validate sort_by to prevent SQL injection
                allowed_sort_fields = ["created_at", "updated_at", "priority", "filename", "title", "category", "status"]
                if sort_by not in allowed_sort_fields:
                    logger.warning(f"Invalid sort_by field '{sort_by}', defaulting to 'created_at'")
                    sort_by = "created_at"

                # Apply sorting
                query = query.order(sort_by, desc=(sort_order == "desc"))

                # Pagination
                offset = (search_params.page - 1) * search_params.page_size
                query = query.range(offset, offset + search_params.page_size - 1)
            else:
                # Default pagination and sorting
                query = query.order("created_at", desc=True)
                query = query.range(0, 19)  # First 20 records

            # ✅ FIX: Run blocking Supabase call in thread
            def _execute_query():
                return query.execute()
            result = await run_sync(_execute_query)

            # Normalize DB data (status, category) for each document before constructing Pydantic models
            documents = []
            for doc in result.data or []:
                doc = _normalize_document_data(doc)
                documents.append(DocumentMetadata(**doc))
            total_count = result.count or 0

            return documents, total_count

        except Exception as e:
            logger.error(f"Error listing documents: {e}")
            return [], 0

    async def delete_document(self, document_id: str, user_id: Optional[str] = None) -> bool:
        """
        Delete document (soft delete by setting status to ARCHIVED).

        Args:
            document_id: Document ID
            user_id: User ID for access control

        Returns:
            bool: Success status
        """
        try:
            # ✅ FIX: Run blocking Supabase call in thread
            def _delete():
                query = self.supabase.table("documents").update({
                    "status": "ARCHIVED",  # Soft delete status (not in DocumentStatus enum)
                    "updated_at": datetime.utcnow().isoformat()
                }).eq("id", document_id)

                if user_id:
                    query = query.eq("created_by", user_id)

                return query.execute()
            result = await run_sync(_delete)

            if not result.data:
                return False

            logger.info(f"Archived document {document_id}")
            return True

        except Exception as e:
            logger.error(f"Error archiving document {document_id}: {e}")
            return False



    async def get_processing_stats(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Get document processing statistics.

        Args:
            user_id: User ID for filtering (optional for admin)

        Returns:
            Dict with statistics
        """
        try:
            # Build base query
            query = self.supabase.table("documents").select("status", count="exact")

            if user_id:
                query = query.eq("created_by", user_id)

            # ✅ FIX: Run blocking Supabase call in thread
            def _execute_stats():
                return query.execute()
            result = await run_sync(_execute_stats)

            # Count by status
            status_counts = {}
            for doc in result.data or []:
                status = doc["status"]
                status_counts[status] = status_counts.get(status, 0) + 1

            return {
                "total_documents": result.count or 0,
                "by_status": status_counts,
                "processing_rate": status_counts.get("COMPLETED", 0) / max(result.count or 1, 1)
            }

        except Exception as e:
            logger.error(f"Error getting processing stats: {e}")
            return {"total_documents": 0, "by_status": {}, "processing_rate": 0.0}

    # =============================================
    # ENTITY OPERATIONS
    # =============================================

    async def save_entities(
        self,
        document_id: str,
        entities: List[Dict[str, Any]]
    ) -> bool:
        """
        Save extracted entities for a document.

        Args:
            document_id: Document UUID
            entities: List of entity data dicts

        Returns:
            bool: Success status
        """
        try:
            if not entities:
                return True

            if not self.supabase:
                logger.warning("Supabase unavailable - skipping entity save")
                return False

            # Prepare entity records
            entity_records = []
            for entity in entities:
                entity_record = {
                    "id": str(uuid4()),
                    "document_id": document_id,
                    "entity_type": entity.get("type", "UNKNOWN"),
                    "entity_value": entity.get("value", ""),
                    "value_normalized": entity.get("normalized"),
                    "confidence": entity.get("confidence", 0.0),
                    "span": entity.get("span"),
                    "raw": entity
                }
                entity_records.append(entity_record)

            # Batch insert entities
            # ✅ FIX: Run blocking Supabase call in thread
            def _insert_entities():
                return self.supabase.table('entities').insert(entity_records).execute()
            result = await run_sync(_insert_entities)

            success = result.data and len(result.data) == len(entity_records)
            if success:
                logger.info(f"💾 Saved {len(entity_records)} entities for document {document_id}")
            else:
                logger.error(f"❌ Failed to save entities for document {document_id}")

            return success

        except Exception as e:
            logger.error(f"Error saving entities for document {document_id}: {e}")
            return False

    async def get_document_entities(
        self,
        document_id: str
    ) -> List[Dict[str, Any]]:
        """
        Get all entities for a document.

        Args:
            document_id: Document UUID

        Returns:
            List of entity data dicts
        """
        try:
            if not self.supabase:
                logger.warning("Supabase unavailable - returning empty entities")
                return []

            # ✅ FIX: Run blocking Supabase call in thread
            def _get_entities():
                return self.supabase.table('entities').select('*').eq('document_id', document_id).execute()
            result = await run_sync(_get_entities)

            entities = result.data if result.data else []

            logger.info(f"📊 Retrieved {len(entities)} entities for document {document_id}")

            return entities

        except Exception as e:
            logger.error(f"Error getting entities for document {document_id}: {e}")
            return []

    # =============================================
    # DOCUMENT CHUNK OPERATIONS
    # =============================================

    async def save_document_chunk(
        self,
        document_id: str,
        chunk_index: int,
        chunk_text: str,
        vector_id: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Save a document chunk to the database.

        Args:
            document_id: Parent document UUID
            chunk_index: Sequential index of this chunk
            chunk_text: Text content of the chunk
            vector_id: Pinecone vector ID for this chunk
            metadata: Additional chunk metadata

        Returns:
            bool: Success status
        """
        try:
            if not self.supabase:
                logger.warning("Supabase unavailable - skipping chunk save")
                return False

            chunk_data = {
                "document_id": document_id,
                "chunk_index": chunk_index,
                "chunk_text": chunk_text,
                "vector_id": vector_id,
                "metadata": _to_plain(metadata) or {}
            }

            def _insert_chunk():
                return self.supabase.table('document_chunks').insert(chunk_data).execute()

            result = await run_sync(_insert_chunk)
            success = result.data and len(result.data) > 0

            if success:
                logger.debug(f"Saved chunk {chunk_index} for document {document_id}")

            return success

        except Exception as e:
            logger.error(f"Error saving chunk {chunk_index} for document {document_id}: {e}")
            return False

    async def get_document_with_chunks(self, document_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a document along with all its chunks.

        Args:
            document_id: Document UUID

        Returns:
            Dict with document metadata and chunks array, or None
        """
        try:
            if not self.supabase:
                return None

            # Get document
            doc = await self.get_document(document_id)
            if not doc:
                return None

            # Get chunks
            def _get_chunks():
                return (self.supabase.table('document_chunks')
                    .select('*')
                    .eq('document_id', document_id)
                    .order('chunk_index')
                    .execute())

            result = await run_sync(_get_chunks)
            chunks = result.data if result.data else []

            return {
                "document": doc.model_dump() if hasattr(doc, 'model_dump') else doc,
                "chunks": chunks,
                "chunk_count": len(chunks)
            }

        except Exception as e:
            logger.error(f"Error getting document with chunks {document_id}: {e}")
            return None

    async def get_chunks_by_document_ids(
        self,
        document_ids: List[str]
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Get all chunks for multiple documents.

        Args:
            document_ids: List of document UUIDs

        Returns:
            Dict mapping document_id -> list of chunks
        """
        try:
            if not self.supabase or not document_ids:
                return {}

            def _get_chunks():
                return (self.supabase.table('document_chunks')
                    .select('*')
                    .in_('document_id', document_ids)
                    .order('document_id, chunk_index')
                    .execute())

            result = await run_sync(_get_chunks)
            chunks = result.data if result.data else []

            # Group by document_id
            chunks_by_doc: Dict[str, List[Dict[str, Any]]] = {}
            for chunk in chunks:
                doc_id = chunk['document_id']
                if doc_id not in chunks_by_doc:
                    chunks_by_doc[doc_id] = []
                chunks_by_doc[doc_id].append(chunk)

            return chunks_by_doc

        except Exception as e:
            logger.error(f"Error getting chunks for multiple documents: {e}")
            return {}

    async def update_document_index_status(
        self,
        document_id: str,
        is_rag_indexed: bool,
        chunk_count: int
    ) -> bool:
        """
        Update document RAG indexing status.

        Args:
            document_id: Document UUID
            is_rag_indexed: Whether document is indexed for RAG
            chunk_count: Number of chunks created

        Returns:
            bool: Success status
        """
        try:
            if not self.supabase:
                logger.warning("Supabase unavailable - skipping index status update")
                return False

            update_data = {
                "is_rag_indexed": is_rag_indexed,
                "chunk_count": chunk_count,
                "updated_at": datetime.utcnow().isoformat()
            }

            def _update():
                return (self.supabase.table('documents')
                    .update(update_data)
                    .eq('id', document_id)
                    .execute())

            result = await run_sync(_update)
            success = result.data and len(result.data) > 0

            if success:
                logger.info(f"Updated RAG index status for document {document_id}: indexed={is_rag_indexed}, chunks={chunk_count}")

            return success

        except Exception as e:
            logger.error(f"Error updating index status for document {document_id}: {e}")
            return False

    # =============================================
    # EMBEDDING OPERATIONS
    # =============================================

    async def save_embedding_metadata(
        self,
        document_id: str,
        vector_id: str,
        pinecone_namespace: str,
        dimensions: int,
        segment_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Save embedding metadata to Supabase.

        Args:
            document_id: Document UUID
            vector_id: Pinecone vector ID
            pinecone_namespace: Pinecone namespace
            dimensions: Vector dimensions
            segment_id: Document segment ID (optional)
            metadata: Additional metadata (optional)

        Returns:
            bool: Success status
        """
        try:
            if not self.supabase:
                logger.warning("Supabase unavailable - skipping embedding save")
                return False

            embedding_data = {
                "id": str(uuid4()),
                "document_id": document_id,
                "segment_id": segment_id,
                "vector_id": vector_id,
                "pinecone_namespace": pinecone_namespace,
                "dims": dimensions,
                "metadata": metadata or {}
            }

            # ✅ FIX: Run blocking Supabase call in thread
            def _insert_embedding():
                return self.supabase.table('embeddings').insert(embedding_data).execute()
            result = await run_sync(_insert_embedding)

            success = result.data and len(result.data) > 0
            if success:
                logger.info(f"🔗 Saved embedding metadata for document {document_id}, vector {vector_id}")

            return success

        except Exception as e:
            logger.error(f"Error saving embedding metadata for document {document_id}: {e}")
            return False


    async def delete_document_chunks(self, document_id: str) -> bool:
        """
        Delete all chunks for a document (for re-indexing).

        Args:
            document_id: Document UUID

        Returns:
            bool: Success status
        """
        try:
            if not self.supabase:
                logger.warning("Supabase unavailable - skipping chunk deletion")
                return False

            def _delete_chunks():
                return self.supabase.table('document_chunks').delete().eq('document_id', document_id).execute()
            
            result = await run_sync(_delete_chunks)
            logger.info(f"Deleted chunks for document {document_id}")
            return True

        except Exception as e:
            logger.error(f"Error deleting chunks for document {document_id}: {e}")
            return False

    async def update_document_index_status(
        self,
        document_id: str,
        is_rag_indexed: bool,
        chunk_count: int = 0
    ) -> bool:
        """
        Update document RAG indexing status.

        Args:
            document_id: Document UUID
            is_rag_indexed: Whether document is indexed for RAG
            chunk_count: Number of chunks created

        Returns:
            bool: Success status
        """
        try:
            if not self.supabase:
                logger.warning("Supabase unavailable - skipping index status update")
                return False

            def _update_status():
                return self.supabase.table('documents').update({
                    'is_rag_indexed': is_rag_indexed,
                    'chunk_count': chunk_count,
                    'updated_at': datetime.utcnow().isoformat()
                }).eq('id', document_id).execute()
            
            result = await run_sync(_update_status)
            
            if result.data:
                logger.info(f"Updated RAG index status for document {document_id}: indexed={is_rag_indexed}, chunks={chunk_count}")
                return True
            else:
                logger.error(f"Document {document_id} not found for index status update")
                return False

        except Exception as e:
            logger.error(f"Error updating index status for document {document_id}: {e}")
            return False

    # =============================================
    # HEALTH CHECK
    # =============================================

    async def health_check(self) -> Dict[str, Any]:
        """
        Perform a comprehensive health check.

        Returns:
            Health status dict
        """
        try:
            if not self.supabase:
                return {
                    "status": "unhealthy",
                    "connection": False,
                    "error": "Supabase client not initialized",
                    "timestamp": datetime.utcnow().isoformat()
                }

            # Test basic connectivity
            # ✅ FIX: Run blocking Supabase call in thread
            def _test_connection():
                return self.supabase.table('documents').select('id').limit(1).execute()
            result = await run_sync(_test_connection)

            # Check table counts (non-blocking)
            stats = {}
            try:
                def _get_count():
                    return self.supabase.table('documents').select('id', count='exact').execute()
                doc_count = await run_sync(_get_count)
                stats["documents_count"] = len(doc_count.data) if doc_count.data else 0
            except:
                stats["documents_count"] = "unknown"

            return {
                "status": "healthy",
                "connection": True,
                "database_stats": stats,
                "timestamp": datetime.utcnow().isoformat()
            }

        except Exception as e:
            return {
                "status": "unhealthy",
                "connection": False,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }


# Singleton instance
_document_service: Optional[DocumentService] = None

def get_document_service() -> DocumentService:
    """Get document service singleton."""
    global _document_service
    if not _document_service:
        _document_service = DocumentService()
    return _document_service
