from pydantic import BaseModel, UUID4
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum

class NotificationType(str, Enum):
    ASSIGNMENT = "assignment"
    REMINDER = "reminder"
    ESCALATION = "escalation"
    COMPLETION = "completion"

class NotificationPriority(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"

class AssignmentStatus(str, Enum):
    PENDING = "pending"
    VIEWED = "viewed"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ESCALATED = "escalated"

class EmailType(str, Enum):
    THRESHOLD_ALERT = "threshold_alert"
    ESCALATION_ALERT = "escalation_alert"
    ASSIGNMENT_NOTIFICATION = "assignment_notification"

class NotificationBase(BaseModel):
    user_id: UUID4
    document_id: UUID4
    type: NotificationType = NotificationType.ASSIGNMENT
    title: str
    message: str
    priority: NotificationPriority = NotificationPriority.NORMAL
    metadata: Optional[Dict[str, Any]] = {}

class NotificationCreate(NotificationBase):
    pass

class NotificationUpdate(BaseModel):
    is_read: Optional[bool] = None
    read_at: Optional[datetime] = None

class Notification(NotificationBase):
    id: UUID4
    is_read: bool = False
    created_at: datetime
    read_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class DocumentAssignmentBase(BaseModel):
    document_id: UUID4
    assigned_to: UUID4
    assigned_by: UUID4
    threshold_minutes: int = 2
    due_date: Optional[datetime] = None
    notes: Optional[str] = None

class DocumentAssignmentCreate(DocumentAssignmentBase):
    pass

class DocumentAssignmentUpdate(BaseModel):
    status: Optional[AssignmentStatus] = None
    viewed_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    notes: Optional[str] = None

class DocumentAssignment(DocumentAssignmentBase):
    id: UUID4
    status: AssignmentStatus = AssignmentStatus.PENDING
    assigned_at: datetime
    viewed_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    email_sent: bool = False
    escalation_sent: bool = False

    class Config:
        from_attributes = True

class EmailNotificationBase(BaseModel):
    assignment_id: UUID4
    recipient_email: str
    email_type: EmailType
    subject: str
    body: str

class EmailNotificationCreate(EmailNotificationBase):
    pass

class EmailNotification(EmailNotificationBase):
    id: UUID4
    sent_at: datetime
    status: str = "sent"
    error_message: Optional[str] = None

    class Config:
        from_attributes = True

class NotificationSummary(BaseModel):
    id: UUID4
    user_id: UUID4
    email: str
    role: str
    document_id: UUID4
    filename: str
    type: NotificationType
    title: str
    message: str
    is_read: bool
    priority: NotificationPriority
    created_at: datetime
    read_at: Optional[datetime] = None
    assigned_at: Optional[datetime] = None
    viewed_at: Optional[datetime] = None
    assignment_status: Optional[AssignmentStatus] = None
    threshold_minutes: Optional[int] = None
    email_sent: Optional[bool] = None
    escalation_sent: Optional[bool] = None
    minutes_since_assignment: Optional[float] = None
    threshold_exceeded: Optional[bool] = None

    class Config:
        from_attributes = True

class NotificationStats(BaseModel):
    total_unread: int
    urgent_count: int
    assignment_count: int
    escalation_count: int
    threshold_exceeded_count: int

class BulkNotificationUpdate(BaseModel):
    notification_ids: List[UUID4]
    is_read: bool = True