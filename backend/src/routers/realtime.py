# realtime.py
"""
Real-time SSE endpoints for document processing updates (simplified).
- Keeps public SSE subscription: GET /api/realtime/updates
- Keeps status endpoint: GET /api/realtime/status
- Replaces multiple test endpoints with a single admin-only:
    POST /api/internal/realtime/test-event
  which can emit a document_processed or notification event to a target user.
"""
import logging
import jwt
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from fastapi.responses import StreamingResponse
from typing import Optional, Dict, Any

from ..utils.auth import optional_auth, AuthUser
from ..services.sse_service import sse_manager, create_sse_response, emit_document_processed, emit_notification
from ..config.settings import get_settings

logger = logging.getLogger(__name__)


async def validate_sse_token(token: Optional[str]) -> Optional[Dict[str, Any]]:
    """
    Validate SSE token from query parameter.
    Returns user info if valid, None if invalid/missing.
    """
    if not token:
        return None

    try:
        settings = get_settings()
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=["HS256"],
            options={"verify_exp": True}
        )

        # Verify it's an SSE token
        if payload.get("purpose") != "sse":
            logger.warning("Token is not an SSE token")
            return None

        return {
            "id": payload.get("sub"),
            "email": payload.get("email"),
            "auth_method": payload.get("auth_method", "sse_token")
        }
    except jwt.ExpiredSignatureError:
        logger.warning("SSE token has expired")
        return None
    except jwt.InvalidTokenError as e:
        logger.warning(f"Invalid SSE token: {e}")
        return None
    except Exception as e:
        logger.error(f"SSE token validation error: {e}")
        return None


router = APIRouter(prefix="/api/realtime", tags=["realtime"])

# Simple test endpoint (add at module level for easy access)
@router.post("/test-notification")
async def test_notification(
    user_id: str = Query(..., description="User ID to send notification to"),
    message: str = Query("Test notification", description="Notification message"),
    user: Optional[AuthUser] = Depends(optional_auth)
):
    """
    Test endpoint to manually trigger a notification.
    Usage: POST /api/realtime/test-notification?user_id=USER_ID&message=Hello
    """
    logger.info(f"🧪 Test notification triggered for user {user_id}: {message}")

    # Send both types of events for testing
    doc_sent = await emit_document_processed(user_id, {
        "id": "test-doc-123",
        "title": "Test Document",
        "category": "SAFETY",
        "status": "COMPLETED",
        "priority": 8,
        "summary": "This is a test document notification",
        "confidence": 0.95
    })

    notif_sent = await emit_notification(user_id, {
        "title": "Test Notification",
        "message": message,
        "type": "info",
        "priority": 5,
        "action_url": "/test"
    })

    return {
        "success": True,
        "user_id": user_id,
        "document_processed_sent": doc_sent,
        "notification_sent": notif_sent,
        "message": f"Sent events to {doc_sent + notif_sent} connections"
    }


@router.get("/updates")
async def realtime_updates(
    token: Optional[str] = Query(None, description="SSE authentication token"),
    user: Optional[AuthUser] = Depends(optional_auth),
    client_id: Optional[str] = Query(None, description="Optional client identifier")
) -> StreamingResponse:
    """
    Subscribe to real-time updates via Server-Sent Events (SSE).

    Authentication priority:
    1. token query parameter (from /auth/sse-token)
    2. Authorization header (if provided)
    3. client_id for anonymous/demo access
    """
    # Priority 1: Validate token query param
    token_user = await validate_sse_token(token) if token else None

    # Determine effective user ID
    if token_user:
        effective_user_id = token_user["id"]
        logger.info(f"SSE connection via token auth: {effective_user_id}")
    elif user:
        effective_user_id = user.id
        logger.info(f"SSE connection via header auth: {effective_user_id}")
    else:
        effective_user_id = client_id or "anonymous"
        logger.info(f"SSE connection anonymous: {effective_user_id}")

    try:
        connection = sse_manager.add_connection(effective_user_id)
        logger.info(f"New SSE subscription user={effective_user_id} connection={connection.connection_id}")
        return await create_sse_response(connection)
    except Exception as e:
        logger.exception("Failed to establish SSE connection")
        raise HTTPException(status_code=500, detail="Failed to establish real-time connection")


@router.get("/status")
async def realtime_status(user: Optional[AuthUser] = Depends(optional_auth)):
    """Return basic statistics about SSE connections (safe, lightweight)."""
    total = sse_manager.get_connection_count()
    user_connections = sse_manager.get_user_connection_count(user.id) if user else 0
    return {"total_connections": total, "user_connections": user_connections, "user_id": user.id if user else "anonymous"}


# -------------------------
# Admin-only internal test event endpoint
# -------------------------
class TestEventRequest(Dict[str, Any]):
    """
    Expected JSON body:
      {
        "event_type": "document_processed" | "notification",
        "user_id": "target-user-id",
        "payload": { ... event payload ... }
      }
    """
    pass

@router.post("/internal/test-event")
async def internal_test_event(
    body: Dict[str, Any] = Body(..., description="Test event payload"),
    current_user = Depends(lambda: None)  # we'll resolve optional_auth inside
):
    """
    Admin-only endpoint to emit test SSE events.
    Use only in dev/demo. Requires an admin-authenticated user.
    """
    # resolve optional auth
    user = await optional_auth()
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    # require admin role
    role = getattr(user, "role", None) or getattr(user, "app_role", None) or "user"
    if role != "admin":
        raise HTTPException(status_code=403, detail="Admin role required for internal test endpoint")

    event_type = body.get("event_type")
    target_user = body.get("user_id")
    payload = body.get("payload", {})

    if not event_type or not target_user:
        raise HTTPException(status_code=400, detail="Both 'event_type' and 'user_id' are required")

    try:
        if event_type == "document_processed":
            # payload should be a document dict — service will broadcast
            await emit_document_processed(target_user, payload)
            return {"success": True, "message": "document_processed event emitted", "user_id": target_user}
        elif event_type == "notification":
            await emit_notification(target_user, payload)
            return {"success": True, "message": "notification event emitted", "user_id": target_user}
        else:
            raise HTTPException(status_code=400, detail="Unsupported event_type")
    except Exception as e:
        logger.exception("Failed to emit test event")
        raise HTTPException(status_code=500, detail=f"Failed to emit test event: {str(e)}")
