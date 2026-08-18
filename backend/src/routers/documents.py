"""
Document management API router (updated).
- Router lives under /api/documents (no versioning)
- Enforces simple token-based auth + RBAC
- Strict file type & size validation
- Synchronous processing (no background tasks)
- Optional callback webhook support and simple SSE subscription for process-complete notifications
- Consistent error format
Original: cleaned up version you provided. :contentReference[oaicite:8]{index=8}
"""
import logging
import json
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from uuid import uuid4
import asyncio

from fastapi import APIRouter, HTTPException, Depends, Query, File, UploadFile, Form, Request
from fastapi.responses import JSONResponse, StreamingResponse
import httpx

from ..routers.auth import get_current_user  # Import from auth.py
from ..clients.s3client import make_s3_client, generate_presign_get
from ..config.settings import get_settings
from ..schemas.documents import (
    DocumentMetadata, DocumentStatus, DocumentMetadataResponse,
    DocumentListAPIResponse, DocumentDownloadAPIResponse
)
from ..services.document_service import get_document_service, DocumentService
from ..services.document_processor import process_document_pipeline

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/documents", tags=["Documents"])

# -------------------------
# Simple demo auth + RBAC
# -------------------------
# DEMO token format (for hackathon demo):
#   Authorization: Bearer demo:{user_id}:{role}
# examples:
#   Bearer demo:alice:user
#   Bearer demo:bob:admin
# This is intentionally simple. Replace with JWT or real auth in production.

def parse_demo_token(auth_header: Optional[str]) -> Dict[str, str]:
    if not auth_header:
        raise HTTPException(status_code=401, detail="Missing Authorization header")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid Authorization header")
    token = auth_header[len("Bearer "):].strip()
    if not token.startswith("demo:"):
        raise HTTPException(status_code=401, detail="Invalid demo token format")
    parts = token.split(":")
    if len(parts) != 3:
        raise HTTPException(status_code=401, detail="Invalid demo token format (expected demo:{user_id}:{role})")
    _, user_id, role = parts
    return {"id": user_id, "role": role}

async def get_current_user(request: Request) -> Dict[str, str]:
    auth_header = request.headers.get("authorization") or request.headers.get("Authorization")
    return parse_demo_token(auth_header)

def require_role(allowed_roles: List[str]):
    async def _checker(current_user: Dict = Depends(get_current_user)):
        if current_user.get("role") not in allowed_roles:
            raise HTTPException(status_code=403, detail="Forbidden: insufficient role")
        return current_user
    return _checker

# -------------------------
# Simple SSE manager
# -------------------------
# Very small in-memory SSE notification manager keyed by user_id
_sse_connections: Dict[str, List[asyncio.Queue]] = {}

async def _push_sse(user_id: str, event: Dict[str, Any]):
    queues = _sse_connections.get(user_id, [])
    for q in queues:
        try:
            q.put_nowait(event)
        except asyncio.QueueFull:
            logger.debug("SSE queue full for user %s", user_id)

# -------------------------
# Dependencies
# -------------------------
def get_settings_dep():
    return get_settings()

def get_document_service_dep() -> DocumentService:
    return get_document_service()

# -------------------------
# Helpers
# -------------------------
def make_success(payload: Any, message: str = "ok"):
    return JSONResponse(status_code=200, content={"success": True, "data": payload, "message": message})

def make_error(status_code: int, message: str):
    raise HTTPException(status_code=status_code, detail=message)

ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "txt", "docx"}
ALLOWED_MIME_PREFIXES = {"application/pdf", "image/", "text/", "application/vnd.openxmlformats-officedocument"}
MAX_UPLOAD_SIZE_BYTES = 25 * 1024 * 1024  # 25 MB default (configurable)

# -------------------------
# Routes
# -------------------------
@router.post("/upload", response_model=DocumentMetadataResponse, summary="Upload a document (direct upload, synchronous processing)")
async def upload_document(
    request: Request,
    file: UploadFile = File(..., description="Document file to upload"),
    metadata: Optional[str] = Form(None, description="JSON string of additional metadata; optional 'callback_url' may be included"),
    settings=Depends(get_settings_dep),
    doc_service: DocumentService = Depends(get_document_service_dep),
    current_user: Dict = Depends(get_current_user)
    # current_user: Dict = Depends(require_role(["user", "admin"]))  # allow both user and admin to upload
):
    """
    Direct document upload endpoint.
    - Strictly validates file type and size.
    - Uploads to S3.
    - Creates DB record.
    - Runs processing pipeline synchronously (no background jobs).
    - Optionally notifies via callback_url in metadata and via SSE subscription.
    """
    try:
        user_id = current_user["id"]
        logger.info(f"Upload started by user={user_id} file={file.filename}")

        if not file.filename:
            return make_error(400, "Filename required")

        content_type = file.content_type or "application/octet-stream"
        # Validate content-type quickly
        if not any(content_type.startswith(p) for p in ALLOWED_MIME_PREFIXES):
            return make_error(400, f"Unsupported content type: {content_type}")

        # Validate extension
        if '.' in file.filename:
            ext = file.filename.rsplit('.', 1)[1].lower()
        else:
            ext = ''
        if ext not in ALLOWED_EXTENSIONS:
            return make_error(400, f"File extension '{ext}' not allowed")

        # Read file bytes (keep in memory for direct upload - be mindful of MAX size)
        file_content = await file.read()
        file_size = len(file_content)
        if file_size > MAX_UPLOAD_SIZE_BYTES:
            return make_error(400, f"File too large ({file_size} bytes). Max allowed is {MAX_UPLOAD_SIZE_BYTES} bytes")

        # Parse metadata JSON if present
        parsed_metadata: Dict[str, Any] = {}
        callback_url: Optional[str] = None
        if metadata:
            try:
                parsed_metadata = json.loads(metadata)
                callback_url = parsed_metadata.get("callback_url")
            except json.JSONDecodeError:
                logger.warning("Failed to parse metadata as JSON; ignoring")

        # Create document id and S3 key
        document_id = str(uuid4())
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        safe_filename = file.filename.replace(" ", "_")
        s3_key = f"documents/{user_id}/{document_id}/{timestamp}_{safe_filename}"

        # Upload to S3
        s3_client = make_s3_client()
        try:
            s3_client.put_object(Bucket=settings.S3_BUCKET, Key=s3_key, Body=file_content, ContentType=content_type)
            logger.info("Uploaded to S3 key=%s", s3_key)
        except Exception as s3_error:
            logger.exception("S3 upload failed")
            return make_error(500, f"S3 upload failed: {s3_error}")

        # Create DB record
        try:
            db_document_id = await doc_service.create_document(
                filename=file.filename,
                content_type=content_type,
                file_size=file_size,
                created_by=current_user["id"],
                category=parsed_metadata.get('category'),
                metadata=parsed_metadata
            )
            # Update with S3 key after creation
            await doc_service.update_document_s3_key(db_document_id, s3_key)
        except Exception as db_err:
            logger.exception("DB create failed; attempting S3 cleanup")
            try:
                s3_client.delete_object(Bucket=settings.S3_BUCKET, Key=s3_key)
            except Exception:
                pass
            return make_error(500, f"Failed to create document record: {db_err}")

        # Synchronous processing (no background tasks)
        # ✅ Pass file content directly to pipeline for faster OCR
        try:
            processing_result = await process_document_pipeline(
                document_id=db_document_id,
                s3_key=s3_key,
                user_id=user_id,
                doc_service=doc_service,
                file_content=file_content  # ✅ NEW: Direct file content for OCR
            )
        except Exception as proc_err:
            logger.exception("Processing pipeline error")
            # mark document as failed in DB (best-effort)
            try:
                await doc_service.update_document_status(db_document_id, DocumentStatus.FAILED)
            except Exception:
                logger.debug("Failed to update document status")
            return make_error(500, f"Processing failed: {proc_err}")
        finally:
            # ✅ Clear file content from memory for security
            del file_content

        # Notify via webhook callback_url if provided
        if callback_url:
            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    payload = {"document_id": db_document_id, "status": "processed", "result": processing_result}
                    await client.post(callback_url, json=payload)
                    logger.info("Callback posted to %s", callback_url)
            except Exception as cb_err:
                logger.warning("Callback failed: %s", cb_err)

        # Notify SSE subscribers (simple in-memory)
        try:
            await _push_sse(user_id, {"type": "document_processed", "document_id": db_document_id, "status": "processed"})
        except Exception:
            logger.debug("SSE push failed (no subscribers?)")

        # ⚡ OPTIMIZED: Get updated document (SSE already notified frontend)
        document = await doc_service.get_document(db_document_id, user_id)
        if not document:
            return make_error(404, "Document not found after processing")

        return JSONResponse(status_code=200, content={"success": True, "data": document.model_dump(mode='json'), "message": "Uploaded and processed"})

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Upload failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("", response_model=DocumentListAPIResponse)
async def list_documents(
    request: Request,
    category: Optional[str] = Query(None, description="Filter by category"),
    status: Optional[str] = Query(None, description="Filter by status"),
    query: Optional[str] = Query(None, description="Search query"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Results per page"),
    doc_service: DocumentService = Depends(get_document_service_dep),
    current_user: Dict = Depends(require_role(["user", "admin"]))
):
    """
    List documents for the authenticated user with pagination.
    """
    try:
        user_id = current_user["id"]
        from ..schemas.documents import DocumentSearchRequest, DocumentCategory, DocumentStatus

        # Convert string parameters to enums if provided
        category_enum = DocumentCategory(category) if category else None
        status_enum = DocumentStatus(status) if status else None

        # Create search params with required fields
        search_params = DocumentSearchRequest(
            query=query,
            category=category_enum,
            status=status_enum,
            created_by=current_user["id"],
            date_from=None,
            date_to=None,
            page=page,
            page_size=page_size
        )

        # list_documents returns Tuple[List[DocumentMetadata], int]
        documents, total = await doc_service.list_documents(user_id=user_id, search_params=search_params)

        # Build pagination response matching DocumentListResponse schema
        has_more = total > (page * page_size)
        payload = {
            "documents": [doc.model_dump(mode='json') for doc in documents],
            "total": total,
            "page": page,
            "page_size": page_size,
            "has_more": has_more
        }
        return JSONResponse(status_code=200, content={"success": True, "data": payload, "message": f"Found {total} documents"})
    except Exception as e:
        logger.exception("List documents failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{document_id}", response_model=DocumentMetadataResponse)
async def get_document_metadata(
    request: Request,
    document_id: str,
    include_url: bool = Query(True, description="Include presigned download URL in response"),
    url_expires_in: int = Query(3600, ge=300, le=86400, description="URL expiration time in seconds (5min-24hrs)"),
    doc_service: DocumentService = Depends(get_document_service_dep),
    current_user: Dict = Depends(require_role(["user", "admin"])),
    settings = Depends(get_settings_dep)
):
    """Get document metadata with optional presigned download URL."""
    user_id = current_user["id"]
    try:
        document = await doc_service.get_document(document_id, user_id)
        if not document:
            return make_error(404, "Document not found")

        # Convert to dict for JSON response (mode='json' serializes datetime)
        response_data = document.model_dump(mode='json') if hasattr(document, 'model_dump') else document

        # Generate presigned download URL if requested and S3 key exists
        if include_url and hasattr(document, 's3_key') and document.s3_key:
            try:
                download_url = generate_presign_get(
                    bucket=settings.S3_BUCKET,
                    key=document.s3_key,
                    expires_in=url_expires_in
                )

                # Add URL and expiry timestamp to response
                response_data["download_url"] = download_url
                response_data["download_url_expires_at"] = (
                    datetime.utcnow() + timedelta(seconds=url_expires_in)
                ).isoformat() + "Z"

                logger.info(f"Generated presigned URL: doc={document_id} user={user_id} expires_in={url_expires_in}s")

            except Exception as url_error:
                logger.error(f"Failed to generate presigned URL for doc={document_id}: {url_error}")
                # Don't fail the entire request, just omit the URL
                response_data["download_url"] = None
                response_data["download_url_expires_at"] = None

        return JSONResponse(status_code=200, content={"success": True, "data": response_data, "message": "Document metadata retrieved"})
    except Exception as e:
        logger.exception("Get metadata failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{document_id}/download", response_model=DocumentDownloadAPIResponse)
async def get_download_url(
    request: Request,
    document_id: str,
    doc_service: DocumentService = Depends(get_document_service_dep),
    current_user: Dict = Depends(require_role(["user", "admin"])),
    settings=Depends(get_settings_dep)
):
    user_id = current_user["id"]
    try:
        document = await doc_service.get_document(document_id, user_id)
        if not document:
            return make_error(404, "Document not found")
        if not document.s3_key:
            return make_error(400, "Document has no S3 key")

        # Generate presigned URL (function creates its own s3 client)
        download_url = generate_presign_get(bucket=settings.S3_BUCKET, key=document.s3_key, expires_in=3600)
        expires_at = datetime.utcnow() + timedelta(seconds=3600)
        from ..schemas.documents import DocumentDownloadResponse
        response_data = DocumentDownloadResponse(
            download_url=download_url,
            filename=document.filename,
            content_type=document.content_type,
            file_size=document.file_size,
            expires_at=expires_at
        )
        return JSONResponse(status_code=200, content={"success": True, "data": response_data.model_dump(mode='json'), "message": "Download URL generated"})
    except Exception as e:
        logger.exception("Generate download URL failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{document_id}/stream")
async def download_document_stream(
    request: Request,
    document_id: str,
    doc_service: DocumentService = Depends(get_document_service_dep),
    current_user: Dict = Depends(require_role(["user", "admin"])),
    settings=Depends(get_settings_dep)
):
    """
    Stream download a document directly (bypasses presigned URL).
    
    This endpoint streams the file content directly from S3 through the API,
    which is useful for authenticated downloads without exposing presigned URLs.
    """
    user_id = current_user["id"]
    try:
        # Get document metadata with permission check
        document = await doc_service.get_document(document_id, user_id)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        if not document.s3_key:
            raise HTTPException(status_code=400, detail="Document has no storage key")

        # Stream file from S3
        s3_client = make_s3_client()
        
        try:
            # Get object from S3
            response = s3_client.get_object(
                Bucket=settings.S3_BUCKET,
                Key=document.s3_key
            )
            
            # Create streaming response
            def iter_file():
                try:
                    # Read in chunks from S3 response body\n                    while True:\n                        chunk = response['Body'].read(8192)\n                        if not chunk:\n                            break
                        yield chunk
                finally:
                    response['Body'].close()
            
            # Return streaming response with proper headers
            return StreamingResponse(
                iter_file(),
                media_type=document.content_type or "application/octet-stream",
                headers={
                    "Content-Disposition": f'attachment; filename="{document.filename}"',
                    "Content-Length": str(document.file_size or 0)
                }
            )
            
        except Exception as s3_error:
            logger.error(f"S3 download error for document {document_id}: {s3_error}")
            raise HTTPException(status_code=500, detail="Failed to download file from storage")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Document stream download failed for {document_id}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{document_id}/entities")
async def get_document_entities(
    request: Request,
    document_id: str,
    doc_service: DocumentService = Depends(get_document_service_dep),
    current_user: Dict = Depends(require_role(["user", "admin"]))
):
    """
    Get all entities extracted from a document.

    Returns entities with type, value, confidence, and position information.
    """
    user_id = current_user["id"]
    try:
        # Verify user has access to document
        document = await doc_service.get_document(document_id, user_id)
        if not document:
            return make_error(404, "Document not found")

        # Fetch entities from entities table
        entities = await doc_service.get_document_entities(document_id)

        return JSONResponse(
            status_code=200,
            content={
                "success": True,
                "data": {
                    "document_id": document_id,
                    "entities": entities,
                    "count": len(entities)
                },
                "message": f"Retrieved {len(entities)} entities"
            }
        )
    except Exception as e:
        logger.exception(f"Get entities failed for document {document_id}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{document_id}")
async def delete_document(
    request: Request,
    document_id: str,
    doc_service: DocumentService = Depends(get_document_service_dep),
    current_user: Dict = Depends(require_role(["admin"]))  # only admin can delete in demo
):
    user_id = current_user["id"]
    try:
        success = await doc_service.delete_document(document_id, user_id)
        if not success:
            return make_error(404, "Document not found or already deleted")
        return JSONResponse(status_code=200, content={"success": True, "message": "Document deleted successfully"})
    except Exception as e:
        logger.exception("Delete failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats/processing")
async def get_processing_stats(request: Request, doc_service: DocumentService = Depends(get_document_service_dep), current_user: Dict = Depends(get_current_user)):
    try:
        user_id = current_user["id"]
        # Normal users see their own stats, admins could see all (future enhancement)
        # Get basic stats from list_documents
        from ..schemas.documents import DocumentSearchRequest

        # Get all user documents
        all_docs, total = await doc_service.list_documents(user_id=user_id, search_params=None)

        # Calculate stats
        stats = {
            "total_documents": total,
            "by_status": {},
            "by_category": {},
            "recent_uploads": len([d for d in all_docs[:10]]) if all_docs else 0
        }

        # Count by status and category
        for doc in all_docs:
            status = doc.status.value if hasattr(doc.status, 'value') else str(doc.status)
            stats["by_status"][status] = stats["by_status"].get(status, 0) + 1

            if doc.category:
                category = doc.category.value if hasattr(doc.category, 'value') else str(doc.category)
                stats["by_category"][category] = stats["by_category"].get(category, 0) + 1

        return JSONResponse(status_code=200, content={"success": True, "data": stats, "message": "Statistics retrieved successfully"})
    except Exception as e:
        logger.exception("Stats retrieval failed")
        raise HTTPException(status_code=500, detail=str(e))


# -------------------------
# SSE subscription endpoint
# -------------------------
@router.get("/subscribe")
async def sse_subscribe(request: Request, current_user: Dict = Depends(require_role(["user", "admin"]))):
    """
    Simple Server-Sent Events (SSE) subscription endpoint.
    Frontend can open EventSource('/api/documents/subscribe') with Authorization header.
    Notifications are kept in-memory for demo only.
    """
    user_id = current_user["id"]
    queue: asyncio.Queue = asyncio.Queue()
    _sse_connections.setdefault(user_id, []).append(queue)
    logger.info("SSE client connected for user %s", user_id)

    async def event_generator():
        try:
            while True:
                # If client closes, break
                if await request.is_disconnected():
                    break
                try:
                    event = await queue.get()
                    yield f"data: {json.dumps(event)}\n\n"
                except asyncio.CancelledError:
                    break
        finally:
            # cleanup connection
            try:
                _sse_connections[user_id].remove(queue)
            except Exception:
                pass
            logger.info("SSE client disconnected for user %s", user_id)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
