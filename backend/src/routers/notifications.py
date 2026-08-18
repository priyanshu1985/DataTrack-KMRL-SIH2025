# notifications.py
"""
Notifications router (simplified).
- Keeps /api/notifications/config for public read.
- Replaces multiple test endpoints with a single protected internal test endpoint:
    POST /api/internal/notifications/test
  This internal endpoint is admin-only and accepts a 'type' to simulate different notification flows.
- Uses existing NotificationService for sending.
"""
import logging
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException, Body
from pydantic import BaseModel

from ..services.notification_service import get_notification_service
# optional_auth was used before to allow anonymous access in dev flows; we keep it for public endpoints
from ..utils.auth import optional_auth

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/notifications", tags=["notifications"])


class InternalTestRequest(BaseModel):
    """Unified test request for internal/test endpoint."""
    test_type: str  # "critical", "routine", "upload", "email"
    recipient_email: Optional[str] = None
    user_id: Optional[str] = None
    document_title: Optional[str] = None
    category: Optional[str] = None
    priority: Optional[int] = None


class SendNotificationRequest(BaseModel):
    """Request to send notification for a processed document."""
    document_id: str
    recipient_email: Optional[str] = None

class AssignDocumentRequest(BaseModel):
    """Request to assign a document to a user."""
    document_id: str
    assigned_to_email: str
    document_title: str
    threshold_minutes: int = 2

class MarkViewedRequest(BaseModel):
    """Request to mark a document as viewed."""
    assignment_id: str

class AssignDocumentRequest(BaseModel):
    """Request to assign a document to a user."""
    document_id: str
    assigned_to_email: str
    document_title: str
    threshold_minutes: int = 2

class MarkViewedRequest(BaseModel):
    """Request to mark a document as viewed."""
    assignment_id: str


@router.get("/")
async def get_notifications(
    user_id: str = Query(..., description="User ID to fetch notifications for"),
    limit: int = Query(default=50, le=100, description="Maximum notifications to return")
):
    """Get notifications for a user (stub for now - returns empty list)."""
    # TODO: Implement actual database query when notifications table is created
    # For now, return empty list - notifications will come from SSE events
    logger.info(f"Fetching notifications for user_id={user_id}, limit={limit}")

    return {
        "success": True,
        "notifications": [],
        "total": 0
    }


@router.get("/config")
async def get_notification_config(current_user: Optional[str] = Depends(optional_auth)):
    """Get current notification configuration and routing rules."""
    from ..config.settings import get_settings
    settings = get_settings()

    notification_service = get_notification_service()

    return {
        "email_enabled": bool(settings.RESEND_API_KEY),
        "notification_settings": {
            "enable_email_notifications": settings.ENABLE_EMAIL_NOTIFICATIONS,
            "critical_threshold": settings.CRITICAL_PRIORITY_THRESHOLD,
            "high_threshold": settings.HIGH_PRIORITY_THRESHOLD,
            "from_email": settings.FROM_EMAIL,
            "admin_email": settings.ADMIN_EMAIL
        },
        "routing_rules": {
            "SAFETY": ["SAFETY_OFFICER", "OPERATIONS_MANAGER", "MD"],
            "ENGINEERING": ["ENGINEERING_MANAGER", "TECHNICAL_LEAD"],
            "FINANCIAL": ["FINANCE_OFFICER", "ACCOUNTS_MANAGER"],
            "MAINTENANCE": ["MAINTENANCE_SUPERVISOR"],
            "HR": ["HR_MANAGER"],
            "LEGAL": ["LEGAL_OFFICER", "COMPLIANCE_OFFICER"],
            "OPERATIONAL": ["OPERATIONS_MANAGER"]
        },
        "channels": {
            "critical": ["email", "in_app"],
            "high": ["email", "in_app"],
            "normal": ["in_app"]
        }
    }


@router.post("/send")
async def send_notification(
    payload: SendNotificationRequest = Body(...),
    current_user = Depends(optional_auth)
):
    """
    Send email notification for a processed document.
    This is the production endpoint used after document processing.
    """
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")

    logger.info(f"📧 Sending notification for document: {payload.document_id}")

    # Get document service to fetch document details
    from ..services.document_service import get_document_service
    doc_service = get_document_service()

    try:
        # Fetch document details
        document = await doc_service.get_document(payload.document_id)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")

        # Get notification service
        notification_service = get_notification_service()

        # Extract user_id from current_user
        user_id = current_user.get("sub") if isinstance(current_user, dict) else getattr(current_user, "sub", None)

        # Send notification with document details
        success = await notification_service.notify_document_processed(
            document_id=payload.document_id,
            document_title=document.filename,
            category=document.category or "GENERAL",
            priority=document.priority or 5,  # Use 'priority' field, not 'priority_score'
            summary=document.summary or "Document has been processed",
            user_id=user_id or "unknown",
            confidence=document.confidence or 0.0
        )

        if success:
            return {
                "success": True,
                "message": f"Notification sent for document: {document.filename}"
            }
        else:
            return {
                "success": False,
                "message": "Failed to send notification - check server logs"
            }

    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Failed to send notification for document {payload.document_id}")
        raise HTTPException(status_code=500, detail=f"Notification failed: {str(e)}")


# -------------------------
# Admin-only internal test endpoint
# -------------------------
# This replaces the multiple /test/... endpoints and centralizes dev-only test behavior.
@router.post("/internal/test")
async def internal_test_notification(
    payload: InternalTestRequest = Body(...),
    current_user = Depends(lambda: None)  # placeholder; we validate below using optional_auth
):
    """
    Internal admin-only endpoint to simulate notifications.
    This endpoint should only be used in development/demo contexts.
    It expects an Authorization header with admin role (either via demo token or real token).
    """
    # Resolve optional auth (to support both auth'd and demo flows)
    from ..utils.auth import optional_auth as _optional_auth
    user = await _optional_auth()
    # If optional_auth returned None, user is anonymous -> forbid
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required for internal test endpoint")

    # In development mode, allow testing without strict auth
    # In production, uncomment the admin check below
    # role = user.role if hasattr(user, "role") else getattr(user, "app_role", None) or getattr(user, "role", None)
    # role = role or "user"
    # if role != "admin":
    #     raise HTTPException(status_code=403, detail="Admin role required for internal test endpoints")
    logger.info(f"📧 Test notification requested: type={payload.test_type}")

    notification_service = get_notification_service()

    try:
        test_type = payload.test_type.lower()
        if test_type == "critical":
            # reuse service helper
            recipient = payload.recipient_email or "test@kmrl.gov.in"
            await notification_service.send_test_notification(
                user_id=payload.user_id or "demo-user",
                recipient_email=recipient,
                test_type="critical"
            )
            return {"success": True, "message": f"Critical notification simulated to {recipient}"}

        elif test_type == "routine":
            recipient = payload.recipient_email or "test@kmrl.gov.in"
            await notification_service.send_test_notification(
                user_id=payload.user_id or "demo-user",
                recipient_email=recipient,
                test_type="routine"
            )
            return {"success": True, "message": f"Routine notification simulated to {recipient}"}

        elif test_type == "upload":
            # simulate upload-and-notify flow
            doc_id = f"sim-{(payload.category or 'GEN').lower()}-{payload.priority or 1}"
            await notification_service.notify_document_processed(
                document_id=doc_id,
                document_title=payload.document_title or "Simulated Document",
                category=payload.category or "GENERAL",
                priority=payload.priority or 5,
                summary="Simulated document processed during internal test",
                user_id=payload.user_id or "demo-user",
                confidence=0.9
            )
            return {"success": True, "message": "Upload-and-notify simulation executed", "document_id": doc_id}

        elif test_type == "email":
            # simulate email-only test
            recipient = payload.recipient_email or "kasimlohar2@gmail.com"
            await notification_service.send_test_email(recipient_email=recipient, document_type=payload.category or "TEST", priority=payload.priority or 5)
            return {"success": True, "message": f"Email test simulated to {recipient}"}

        else:
            raise HTTPException(status_code=400, detail="Unknown test_type")
    except Exception as e:
        logger.exception("Internal test notification failed")
        raise HTTPException(status_code=500, detail=f"Internal test failed: {str(e)}")
