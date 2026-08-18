"""
Email and in-app notification service for DataTrack.
Handles multi-channel notifications based on priority and document type.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass
from enum import Enum
from uuid import uuid4

import resend
from ..config.settings import get_settings
from .sse_service import emit_notification

logger = logging.getLogger(__name__)


class NotificationType(str, Enum):
    """Notification types."""
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class NotificationChannel(str, Enum):
    """Notification delivery channels."""
    EMAIL = "email"
    IN_APP = "in_app"
    SMS = "sms"  # For future implementation


@dataclass
class NotificationRecipient:
    """Notification recipient information."""
    user_id: str
    email: str
    name: str
    department: str
    role: str


@dataclass
class NotificationTemplate:
    """Email notification template."""
    subject: str
    html_content: str
    text_content: str


class NotificationService:
    """
    Handles email and in-app notifications for document processing.
    Routes notifications based on document category, priority, and KMRL business rules.
    """

    def __init__(self):
        self.settings = get_settings()
        self.resend_enabled = False

        # Parse email test mapping for development
        self.email_mapping = {}
        if self.settings.EMAIL_TEST_MAPPING:
            try:
                pairs = self.settings.EMAIL_TEST_MAPPING.split(',')
                for pair in pairs:
                    if ':' in pair:
                        mock_email, real_email = pair.split(':', 1)
                        self.email_mapping[mock_email.strip()] = real_email.strip()
                logger.info(f"📧 Email mapping loaded: {len(self.email_mapping)} mappings")
            except Exception as e:
                logger.warning(f"⚠️ Failed to parse EMAIL_TEST_MAPPING: {e}")

        # Initialize Resend API key if available
        if self.settings.RESEND_API_KEY:
            resend.api_key = self.settings.RESEND_API_KEY
            self.resend_enabled = True
            logger.info("✅ Resend API initialized")
        else:
            logger.warning("⚠️ RESEND_API_KEY not configured - email notifications disabled")

    async def notify_document_processed(
        self,
        document_id: str,
        document_title: str,
        category: str,
        priority: int,
        summary: str,
        user_id: Optional[str] = None,
        confidence: float = 0.0
    ) -> bool:
        """
        Send notifications for a processed document based on priority and routing rules.

        Args:
            document_id: Document ID
            document_title: Document filename/title
            category: Document category (SAFETY, ENGINEERING, etc.)
            priority: Priority score (1-10)
            summary: AI-generated summary
            user_id: Uploader user ID
            confidence: AI confidence score

        Returns:
            bool: True if notifications sent successfully
        """
        try:
            logger.info(f"🔔 Processing notifications for document {document_id}, priority: {priority}")

            # Determine notification urgency and channels based on priority
            notification_config = self._get_notification_config(priority)

            # Get recipients based on category and priority
            recipients = self._get_recipients_for_document(category, priority)

            # Create notification data
            notification_data = {
                "document_id": document_id,
                "title": document_title,
                "category": category,
                "priority": priority,
                "summary": summary,
                "confidence": confidence,
                "processed_at": datetime.utcnow().isoformat(),
                "action_url": f"/documents/{document_id}"
            }

            success = True

            # Send in-app notifications via SSE (always)
            if user_id:
                await self._send_in_app_notification(user_id, notification_data, notification_config)

            # Send to all relevant recipients
            for recipient in recipients:
                await self._send_in_app_notification(recipient.user_id, notification_data, notification_config)

            # Send email notifications for high priority documents
            if (notification_config["send_email"] and
                self.settings.ENABLE_EMAIL_NOTIFICATIONS and
                self.resend_enabled):

                email_success = await self._send_email_notifications(
                    recipients, notification_data, notification_config
                )
                success = success and email_success

            logger.info(f"✅ Notifications sent for document {document_id} - Success: {success}")
            return success

        except Exception as e:
            logger.error(f"❌ Failed to send notifications for document {document_id}: {e}")
            return False

    async def assign_document_to_user(
        self,
        document_id: str,
        assigned_to_email: str,
        assigned_by_email: str,
        document_title: str,
        threshold_minutes: int = 2
    ) -> bool:
        """
        Assign a document to a user and create notifications with threshold-based email alerts.
        """
        try:
            from ..clients.supabase_client import get_supabase_admin
            supabase = get_supabase_admin()
            
            # Get user IDs from emails
            assigned_to_response = supabase.table('users').select('id, name').eq('email', assigned_to_email).execute()
            assigned_by_response = supabase.table('users').select('id, name').eq('email', assigned_by_email).execute()
            
            if not assigned_to_response.data or not assigned_by_response.data:
                logger.error(f"Users not found: {assigned_to_email} or {assigned_by_email}")
                return False
            
            assigned_to_user = assigned_to_response.data[0]
            assigned_by_user = assigned_by_response.data[0]
            
            # Create document assignment record
            assignment_data = {
                'id': str(uuid4()),
                'document_id': document_id,
                'assigned_to': assigned_to_user['id'],
                'assigned_by': assigned_by_user['id'],
                'status': 'pending',
                'assigned_at': datetime.utcnow().isoformat(),
                'threshold_minutes': threshold_minutes
            }
            
            # Insert assignment (this will trigger notification via database trigger)
            assignment_response = supabase.table('document_assignments').insert(assignment_data).execute()
            
            if assignment_response.data:
                assignment_id = assignment_response.data[0]['id']
                
                # Send immediate notification to assigned user
                await self._send_assignment_notification(
                    assigned_to_user['id'],
                    document_id,
                    document_title,
                    assigned_by_user['name'],
                    assignment_id
                )
                
                # Schedule threshold check
                await self._schedule_threshold_check(assignment_id, threshold_minutes)
                
                logger.info(f"✅ Document {document_id} assigned to {assigned_to_email}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"❌ Failed to assign document {document_id}: {e}")
            return False
    
    async def _send_assignment_notification(
        self,
        user_id: str,
        document_id: str,
        document_title: str,
        assigned_by_name: str,
        assignment_id: str
    ):
        """Send in-app notification for document assignment."""
        notification_data = {
            "id": str(uuid4()),
            "type": "assignment",
            "title": "New Document Assignment",
            "message": f"You have been assigned to review '{document_title}' by {assigned_by_name}",
            "priority": "high",
            "document_id": document_id,
            "assignment_id": assignment_id,
            "action_url": f"/documents/{document_id}",
            "created_at": datetime.utcnow().isoformat()
        }
        
        # Send via SSE
        await emit_notification(user_id, "document_assigned", notification_data)
    
    async def _schedule_threshold_check(self, assignment_id: str, threshold_minutes: int):
        """Schedule a background task to check if document was viewed within threshold."""
        async def check_threshold():
            await asyncio.sleep(threshold_minutes * 60)  # Wait for threshold period
            await self._check_and_send_threshold_alert(assignment_id)
        
        # Schedule the task
        asyncio.create_task(check_threshold())
    
    async def _check_and_send_threshold_alert(self, assignment_id: str):
        """Check if document was viewed and send email alerts if not."""
        try:
            from ..clients.supabase_client import get_supabase_admin
            supabase = get_supabase_admin()
            
            # Get assignment details
            assignment_response = supabase.table('document_assignments').select(
                'id, document_id, assigned_to, assigned_by, viewed_at, email_sent, '
                'documents(title, filename), '
                'assigned_to_user:users!document_assignments_assigned_to_fkey(email, name), '
                'assigned_by_user:users!document_assignments_assigned_by_fkey(email, name)'
            ).eq('id', assignment_id).execute()
            
            if not assignment_response.data:
                return
            
            assignment = assignment_response.data[0]
            
            # If document was viewed or email already sent, skip
            if assignment['viewed_at'] or assignment['email_sent']:
                return
            
            # Send threshold alert emails
            await self._send_threshold_email_alerts(assignment)
            
            # Mark email as sent
            supabase.table('document_assignments').update(
                {'email_sent': True}
            ).eq('id', assignment_id).execute()
            
            logger.info(f"✅ Threshold alert sent for assignment {assignment_id}")
            
        except Exception as e:
            logger.error(f"❌ Failed to send threshold alert: {e}")
    
    async def _send_threshold_email_alerts(self, assignment: Dict[str, Any]):
        """Send email alerts to assigned user and admin when threshold is exceeded."""
        if not self.resend_enabled:
            logger.warning("⚠️ Email notifications disabled - RESEND_API_KEY not configured")
            return
        
        document = assignment['documents']
        assigned_to = assignment['assigned_to_user']
        assigned_by = assignment['assigned_by_user']
        
        document_title = document['title'] or document['filename']
        
        # Email to assigned user (kasimlohar)
        assigned_user_email = self._get_real_email(assigned_to['email'])
        
        # Email to admin (mankepriyanshu)
        admin_email = self._get_real_email(assigned_by['email'])
        
        try:
            # Send to assigned user
            await self._send_threshold_email(
                recipient_email=assigned_user_email,
                recipient_name=assigned_to['name'],
                document_title=document_title,
                assignment_id=assignment['id'],
                email_type="reminder"
            )
            
            # Send to admin
            await self._send_threshold_email(
                recipient_email=admin_email,
                recipient_name=assigned_by['name'],
                document_title=document_title,
                assignment_id=assignment['id'],
                email_type="escalation",
                assigned_user_name=assigned_to['name']
            )
            
        except Exception as e:
            logger.error(f"❌ Failed to send threshold emails: {e}")
    
    async def _send_threshold_email(
        self,
        recipient_email: str,
        recipient_name: str,
        document_title: str,
        assignment_id: str,
        email_type: str,
        assigned_user_name: str = None
    ):
        """Send individual threshold email."""
        try:
            if email_type == "reminder":
                subject = f"⏰ Reminder: Document Review Required - {document_title}"
                html_content = f"""
                <html>
                <body>
                    <h2>Document Review Reminder</h2>
                    <p>Dear {recipient_name},</p>
                    <p>This is a reminder that you have been assigned to review the document:</p>
                    <p><strong>{document_title}</strong></p>
                    <p>The 2-minute threshold has been exceeded. Please review this document as soon as possible.</p>
                    <p><a href="{self.settings.FRONTEND_URL}/documents/{assignment_id}" style="background-color: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">Review Document</a></p>
                    <p>Best regards,<br>KMRL DataTrack System</p>
                </body>
                </html>
                """
            else:  # escalation
                subject = f"🚨 Alert: Document Not Reviewed - {document_title}"
                html_content = f"""
                <html>
                <body>
                    <h2>Document Review Alert</h2>
                    <p>Dear {recipient_name},</p>
                    <p>The document <strong>{document_title}</strong> assigned to <strong>{assigned_user_name}</strong> has not been reviewed within the 2-minute threshold.</p>
                    <p>Please follow up on this assignment or take necessary action.</p>
                    <p><a href="{self.settings.FRONTEND_URL}/documents/{assignment_id}" style="background-color: #dc3545; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">View Assignment</a></p>
                    <p>Best regards,<br>KMRL DataTrack System</p>
                </body>
                </html>
                """
            
            # Send email via Resend
            params = {
                "from": self.settings.FROM_EMAIL,
                "to": [recipient_email],
                "subject": subject,
                "html": html_content
            }
            
            email_response = resend.Emails.send(params)
            
            # Log email notification
            from ..clients.supabase_client import get_supabase_admin
            supabase = get_supabase_admin()
            
            supabase.table('email_notifications').insert({
                'id': str(uuid4()),
                'assignment_id': assignment_id,
                'recipient_email': recipient_email,
                'email_type': 'threshold_alert' if email_type == 'reminder' else 'escalation_alert',
                'subject': subject,
                'body': html_content,
                'status': 'sent',
                'sent_at': datetime.utcnow().isoformat()
            }).execute()
            
            logger.info(f"📧 {email_type.title()} email sent to {recipient_email}")
            
        except Exception as e:
            logger.error(f"❌ Failed to send {email_type} email to {recipient_email}: {e}")
    
    async def mark_document_viewed(self, assignment_id: str, user_id: str):
        """Mark a document assignment as viewed to prevent email alerts."""
        try:
            from ..clients.supabase_client import get_supabase_admin
            supabase = get_supabase_admin()
            
            # Update assignment with viewed timestamp
            update_data = {
                'viewed_at': datetime.utcnow().isoformat(),
                'status': 'viewed'
            }
            
            response = supabase.table('document_assignments').update(update_data).eq(
                'id', assignment_id
            ).eq('assigned_to', user_id).execute()
            
            if response.data:
                logger.info(f"✅ Document assignment {assignment_id} marked as viewed")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"❌ Failed to mark assignment as viewed: {e}")
            return False
    
    def _get_real_email(self, email: str) -> str:
        """Get real email from mapping or return original email."""
        return self.email_mapping.get(email, email)

    def _get_notification_config(self, priority: int) -> Dict[str, Any]:
        """Get notification configuration based on priority level."""
        if priority >= self.settings.CRITICAL_PRIORITY_THRESHOLD:
            return {
                "urgency": "critical",
                "send_email": True,
                "channels": ["email", "in_app", "sms"],
                "retry_interval": 5 * 60,  # 5 minutes
                "notification_type": NotificationType.CRITICAL
            }
        elif priority >= self.settings.HIGH_PRIORITY_THRESHOLD:
            return {
                "urgency": "high",
                "send_email": True,
                "channels": ["email", "in_app"],
                "retry_interval": 30 * 60,  # 30 minutes
                "notification_type": NotificationType.WARNING
            }
        else:
            return {
                "urgency": "normal",
                "send_email": False,
                "channels": ["in_app"],
                "retry_interval": None,
                "notification_type": NotificationType.INFO
            }

    def _get_recipients_for_document(self, category: str, priority: int) -> List[NotificationRecipient]:
        """
        Get notification recipients based on document category and KMRL routing rules.
        Queries real users from database.
        """
        recipients = []

        try:
            from ..clients.supabase_client import get_supabase_admin
            supabase = get_supabase_admin()

            # Map document category to department
            department_map = {
                "SAFETY": ["SAFETY", "OPERATIONS"],
                "ENGINEERING": ["ENGINEERING"],
                "FINANCIAL": ["FINANCE"],
                "MAINTENANCE": ["MAINTENANCE"],
                "HR": ["HR"],
                "LEGAL": ["LEGAL"],
                "OPERATIONAL": ["OPERATIONS"],
            }

            # Get departments for this category
            target_departments = department_map.get(category, [])

            if target_departments:
                # Query users from these departments
                response = supabase.table("users").select(
                    "id, email, name, employee_id, department, designation, role"
                ).in_("department", target_departments).eq("status", "active").execute()

                if response.data:
                    for user in response.data:
                        recipients.append(NotificationRecipient(
                            user_id=user["id"],
                            email=user["email"],
                            name=user.get("name", "Unknown"),
                            department=user.get("department", "UNKNOWN"),
                            role=user.get("role", "user")
                        ))
                    logger.info(f"📧 Found {len(recipients)} recipients in departments: {target_departments}")

            # Critical priority - add MD and all managers
            if priority >= 9:
                md_response = supabase.table("users").select(
                    "id, email, name, employee_id, department, designation, role"
                ).or_("designation.ilike.%Managing Director%,designation.ilike.%MD%").eq("status", "active").execute()

                if md_response.data:
                    for user in md_response.data:
                        # Avoid duplicates
                        if not any(r.user_id == user["id"] for r in recipients):
                            recipients.append(NotificationRecipient(
                                user_id=user["id"],
                                email=user["email"],
                                name=user.get("name", "Unknown"),
                                department=user.get("department", "UNKNOWN"),
                                role=user.get("role", "manager")
                            ))

            # Always include admin for high priority documents
            if priority >= self.settings.HIGH_PRIORITY_THRESHOLD:
                admin_response = supabase.table("users").select(
                    "id, email, name, employee_id, department, designation, role"
                ).eq("role", "admin").eq("status", "active").execute()

                if admin_response.data:
                    for user in admin_response.data:
                        # Avoid duplicates
                        if not any(r.user_id == user["id"] for r in recipients):
                            recipients.append(NotificationRecipient(
                                user_id=user["id"],
                                email=user["email"],
                                name=user.get("name", "Admin"),
                                department=user.get("department", "IT"),
                                role="admin"
                            ))

        except Exception as e:
            logger.error(f"❌ Failed to fetch recipients from database: {e}")
            # Fallback to admin only
            recipients = [NotificationRecipient(
                user_id="admin-fallback",
                email=self.settings.ADMIN_EMAIL,
                name="System Administrator",
                department="IT",
                role="ADMIN"
            )]

        logger.info(f"📧 Total recipients for {category} (priority {priority}): {len(recipients)}")
        return recipients

    async def _send_in_app_notification(
        self,
        user_id: str,
        notification_data: Dict[str, Any],
        config: Dict[str, Any]
    ):
        """Send in-app notification via SSE."""
        try:
            priority_label = self._get_priority_label(notification_data["priority"])

            await emit_notification(user_id, {
                "title": f"[{priority_label}] Document Processed",
                "message": f"{notification_data['title']} ({notification_data['category']}) - Priority: {notification_data['priority']}/10",
                "type": config["notification_type"].value,
                "action_url": notification_data["action_url"],
                "document_id": notification_data["document_id"],
                "priority": notification_data["priority"],
                "category": notification_data["category"]
            })

            logger.info(f"📱 In-app notification sent to user {user_id}")

        except Exception as e:
            logger.error(f"❌ Failed to send in-app notification to {user_id}: {e}")

    async def _send_email_notifications(
        self,
        recipients: List[NotificationRecipient],
        notification_data: Dict[str, Any],
        config: Dict[str, Any]
    ) -> bool:
        """Send email notifications to all recipients using Resend SDK."""
        if not self.resend_enabled:
            logger.warning("⚠️ Resend not configured - skipping email notifications")
            return False

        try:
            # Generate email template
            template = self._generate_email_template(notification_data, config)

            # Send emails (Resend SDK handles this synchronously)
            results = []
            for i, recipient in enumerate(recipients):
                if i > 0:  # Add delay between emails to respect rate limits
                    await asyncio.sleep(self.settings.EMAIL_BATCH_DELAY)

                result = await self._send_single_email(recipient, template, notification_data)
                results.append(result)

            # Check results
            success_count = sum(1 for result in results if result is True)
            total_count = len(results)

            logger.info(f"📧 Email notifications: {success_count}/{total_count} sent successfully")

            # Return True if at least some emails were sent (graceful degradation)
            return success_count > 0

        except Exception as e:
            logger.error(f"❌ Failed to send email notifications: {e}")
            return False

    async def _send_single_email(
        self,
        recipient: NotificationRecipient,
        template: NotificationTemplate,
        notification_data: Dict[str, Any]
    ) -> bool:
        """Send email to a single recipient using Resend SDK."""
        # Map mock email to real email for testing (declare at function scope)
        actual_email = self.email_mapping.get(recipient.email, recipient.email)

        try:
            if actual_email != recipient.email:
                logger.info(f"📧 Email mapping: {recipient.email} → {actual_email}")

            # Use official Resend SDK
            params: resend.Emails.SendParams = {
                "from": f"DataTrack Notifications <{self.settings.FROM_EMAIL}>",
                "to": [actual_email],
                "subject": template.subject,
                "html": template.html_content,
                "text": template.text_content,
                "tags": [
                    {"name": "category", "value": notification_data["category"]},
                    {"name": "priority", "value": str(notification_data["priority"])},
                    {"name": "document_id", "value": notification_data["document_id"]}
                ]
            }

            # Send email using Resend SDK (runs in thread pool to avoid blocking)
            email = await asyncio.to_thread(resend.Emails.send, params)

            logger.info(f"✅ Email sent to {actual_email} (ID: {email.get('id', 'N/A')})")
            return True

        except resend.exceptions.ResendError as e:
            error_msg = str(e)
            if "domain" in error_msg.lower() or "403" in error_msg:
                logger.warning(f"⚠️ Domain not verified for {actual_email} - email skipped")
            elif "rate" in error_msg.lower() or "429" in error_msg:
                logger.warning(f"⚠️ Rate limit exceeded for {actual_email} - will retry later")
            else:
                logger.error(f"❌ Resend error for {actual_email}: {error_msg}")
            return False
        except Exception as e:
            logger.error(f"❌ Exception sending email to {recipient.email}: {e}")
            return False

    def _generate_email_template(
        self,
        notification_data: Dict[str, Any],
        config: Dict[str, Any]
    ) -> NotificationTemplate:
        """Generate email template based on notification data."""
        priority_label = self._get_priority_label(notification_data["priority"])
        priority_color = self._get_priority_color(notification_data["priority"])

        subject = f"[KMRL DataTrack] {priority_label} Document: {notification_data['title']}"

        # HTML email template
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>DataTrack Notification</title>
        </head>
        <body style="margin: 0; padding: 0; font-family: Arial, sans-serif; background-color: #f5f5f5;">
            <div style="max-width: 600px; margin: 0 auto; background-color: white; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">

                <!-- Header -->
                <div style="background: linear-gradient(135deg, #1e40af 0%, #3b82f6 100%); color: white; padding: 24px; text-align: center;">
                    <h1 style="margin: 0; font-size: 24px; font-weight: bold;">DataTrack</h1>
                    <p style="margin: 8px 0 0 0; opacity: 0.9;">Kochi Metro Rail Limited</p>
                </div>

                <!-- Priority Badge -->
                <div style="padding: 20px 24px 0 24px;">
                    <div style="display: inline-block; background-color: {priority_color}; color: white; padding: 6px 12px; border-radius: 16px; font-size: 12px; font-weight: bold; text-transform: uppercase;">
                        {priority_label} PRIORITY
                    </div>
                </div>

                <!-- Content -->
                <div style="padding: 20px 24px;">
                    <h2 style="color: #1f2937; margin: 0 0 16px 0; font-size: 20px;">Document Processed Successfully</h2>

                    <div style="background-color: #f8fafc; border-left: 4px solid {priority_color}; padding: 16px; margin: 16px 0; border-radius: 4px;">
                        <p style="margin: 0 0 8px 0; font-weight: bold; color: #374151;">Document Details:</p>
                        <p style="margin: 4px 0; color: #6b7280;"><strong>Title:</strong> {notification_data['title']}</p>
                        <p style="margin: 4px 0; color: #6b7280;"><strong>Category:</strong> {notification_data['category']}</p>
                        <p style="margin: 4px 0; color: #6b7280;"><strong>Priority Score:</strong> {notification_data['priority']}/10</p>
                        <p style="margin: 4px 0; color: #6b7280;"><strong>Confidence:</strong> {notification_data['confidence']:.1%}</p>
                    </div>

                    <div style="background-color: #f0f9ff; border: 1px solid #e0f2fe; padding: 16px; margin: 16px 0; border-radius: 6px;">
                        <p style="margin: 0 0 8px 0; font-weight: bold; color: #0c4a6e;">AI Summary:</p>
                        <p style="margin: 0; color: #374151; line-height: 1.5;">{notification_data['summary']}</p>
                    </div>

                    <div style="margin: 24px 0; text-align: center;">
                        <a href="{self.settings.FRONTEND_URL or 'http://localhost:8080'}{notification_data['action_url']}"
                           style="display: inline-block; background-color: #1e40af; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; font-weight: bold;">
                            View Document
                        </a>
                    </div>

                    <hr style="border: 0; height: 1px; background-color: #e5e7eb; margin: 24px 0;">

                    <p style="margin: 0; color: #6b7280; font-size: 12px; text-align: center;">
                        This is an automated notification from DataTrack AI Document Processing System.<br>
                        Processed at: {notification_data['processed_at']}<br>
                        Document ID: {notification_data['document_id']}
                    </p>
                </div>
            </div>
        </body>
        </html>
        """

        # Plain text version
        text_content = f"""
DataTrack Notification - KMRL

{priority_label} PRIORITY DOCUMENT PROCESSED

Document Details:
- Title: {notification_data['title']}
- Category: {notification_data['category']}
- Priority: {notification_data['priority']}/10
- Confidence: {notification_data['confidence']:.1%}

Summary:
{notification_data['summary']}

View Document: {self.settings.FRONTEND_URL or 'http://localhost:8080'}{notification_data['action_url']}

---
This is an automated notification from DataTrack AI Document Processing System.
Processed at: {notification_data['processed_at']}
Document ID: {notification_data['document_id']}
        """.strip()

        return NotificationTemplate(
            subject=subject,
            html_content=html_content,
            text_content=text_content
        )

    def _get_priority_label(self, priority: int) -> str:
        """Get priority label for given priority score."""
        if priority >= 9:
            return "CRITICAL"
        elif priority >= 7:
            return "HIGH"
        elif priority >= 5:
            return "MEDIUM"
        elif priority >= 3:
            return "LOW"
        else:
            return "ROUTINE"

    def _get_priority_color(self, priority: int) -> str:
        """Get color code for priority level."""
        if priority >= 9:
            return "#dc2626"  # red-600
        elif priority >= 7:
            return "#ea580c"  # orange-600
        elif priority >= 5:
            return "#d97706"  # amber-600
        elif priority >= 3:
            return "#059669"  # emerald-600
        else:
            return "#6b7280"  # gray-500

    async def send_test_notification(
        self,
        user_id: str,
        recipient_email: str,
        test_type: str = "critical"
    ) -> bool:
        """Send a test notification for demonstration purposes."""
        logger.info(f"🧪 Sending test notification to {user_id} ({recipient_email})")

        # Create test document data based on type
        if test_type == "critical":
            test_data = {
                "document_id": "test-critical-001",
                "title": "URGENT: Safety Incident Report - Platform Emergency",
                "category": "SAFETY",
                "priority": 9,
                "summary": "Critical safety incident at Aluva Station requires immediate attention. Platform emergency protocols activated. Multiple departments need immediate coordination.",
                "confidence": 0.96,
                "processed_at": datetime.utcnow().isoformat(),
                "action_url": "/documents/test-critical-001"
            }
        else:
            test_data = {
                "document_id": "test-routine-001",
                "title": "Monthly Engineering Maintenance Report",
                "category": "ENGINEERING",
                "priority": 4,
                "summary": "Routine monthly maintenance activities completed successfully. All systems operational within normal parameters.",
                "confidence": 0.88,
                "processed_at": datetime.utcnow().isoformat(),
                "action_url": "/documents/test-routine-001"
            }

        # Send notifications
        return await self.notify_document_processed(
            document_id=test_data["document_id"],
            document_title=test_data["title"],
            category=test_data["category"],
            priority=test_data["priority"],
            summary=test_data["summary"],
            user_id=user_id,
            confidence=test_data["confidence"]
        )

    async def send_test_email(
        self,
        recipient_email: str,
        document_type: str = "TEST",
        priority: int = 8
    ) -> bool:
        """Send a simple test email directly using Resend SDK."""
        logger.info(f"📧 Sending test email to {recipient_email}")

        if not self.resend_enabled:
            logger.warning("⚠️ Resend not configured")
            return False

        try:
            # Create simple test recipient
            test_recipient = NotificationRecipient(
                user_id="test-user",
                email=recipient_email,
                name="Test User",
                department="Testing",
                role="admin"
            )

            # Create test notification data
            notification_data = {
                "document_id": "test-email-001",
                "title": f"Test Email - {document_type} Document",
                "category": document_type,
                "priority": priority,
                "summary": "This is a test email from DataTrack notification system. If you received this, the email service is working correctly!",
                "confidence": 1.0,
                "processed_at": datetime.utcnow().isoformat(),
                "action_url": "/test"
            }

            # Generate template and send
            config = self._get_notification_config(priority)
            template = self._generate_email_template(notification_data, config)
            result = await self._send_single_email(test_recipient, template, notification_data)

            return result

        except Exception as e:
            logger.error(f"❌ Failed to send test email: {e}")
            return False


# Singleton instance
_notification_service: Optional[NotificationService] = None


def get_notification_service() -> NotificationService:
    """Get notification service singleton."""
    global _notification_service
    if _notification_service is None:
        _notification_service = NotificationService()
    return _notification_service
