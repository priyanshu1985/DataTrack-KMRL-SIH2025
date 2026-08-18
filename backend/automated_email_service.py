"""
Automated Email Service - Gmail SMTP Integration for DataTrack.
Sends automated email notifications when documents exceed 2-minute threshold.
"""

import json
import logging
import smtplib
from email.mime.text import MimeText
from email.mime.multipart import MimeMultipart
from typing import Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class AutomatedEmailService:
    """Automated Gmail SMTP service for document threshold notifications."""
    
    def __init__(self, config_path: Optional[str] = None):
        """Initialize email service with Gmail SMTP configuration."""
        self.config_path = config_path or "email_config.json"
        self.config = self._load_config()
        
    def _load_config(self) -> Dict[str, Any]:
        """Load email configuration from JSON file."""
        try:
            config_file = Path(self.config_path)
            if not config_file.exists():
                logger.error(f"Email config file not found: {self.config_path}")
                return self._get_default_config()
                
            with open(config_file, 'r') as f:
                config = json.load(f)
                
            # Validate required keys
            required_keys = ['smtp', 'gmail_credentials', 'recipients']
            for key in required_keys:
                if key not in config:
                    logger.error(f"Missing required config key: {key}")
                    return self._get_default_config()
                    
            logger.info("✅ Email configuration loaded successfully")
            return config
            
        except Exception as e:
            logger.error(f"Failed to load email config: {e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Return default configuration template."""
        return {
            "smtp": {
                "server": "smtp.gmail.com",
                "port": 587,
                "use_tls": True
            },
            "gmail_credentials": {
                "email": "your-email@gmail.com",
                "app_password": "your-16-char-app-password"
            },
            "recipients": {
                "admin": ["admin@kmrl.org"],
                "staff": ["operations@kmrl.org"]
            },
            "settings": {
                "timeout": 30,
                "retry_attempts": 3
            }
        }
    
    def _create_email_content(
        self,
        document_id: str,
        filename: str,
        upload_time: str,
        threshold_minutes: int = 2
    ) -> tuple[str, str]:
        """Create professional email subject and HTML body."""
        
        subject = f"🚨 DataTrack Alert: Document Processing Delayed - {filename}"
        
        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 8px;">
                <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 8px; text-align: center; margin-bottom: 20px;">
                    <h1 style="margin: 0; font-size: 24px;">⚠️ Document Processing Alert</h1>
                    <p style="margin: 5px 0 0 0; opacity: 0.9;">KMRL DataTrack System</p>
                </div>
                
                <div style="background-color: #fff3cd; border: 1px solid #ffeeba; border-radius: 4px; padding: 15px; margin-bottom: 20px;">
                    <h3 style="color: #856404; margin-top: 0;">⏰ Processing Threshold Exceeded</h3>
                    <p style="margin-bottom: 0; color: #856404;">A document has exceeded the {threshold_minutes}-minute processing threshold and requires attention.</p>
                </div>
                
                <h3 style="color: #495057; border-bottom: 2px solid #e9ecef; padding-bottom: 10px;">📋 Document Details</h3>
                <table style="width: 100%; border-collapse: collapse; margin-bottom: 20px;">
                    <tr>
                        <td style="padding: 8px; border-bottom: 1px solid #dee2e6; font-weight: bold;">Document ID:</td>
                        <td style="padding: 8px; border-bottom: 1px solid #dee2e6;">{document_id}</td>
                    </tr>
                    <tr>
                        <td style="padding: 8px; border-bottom: 1px solid #dee2e6; font-weight: bold;">Filename:</td>
                        <td style="padding: 8px; border-bottom: 1px solid #dee2e6;">{filename}</td>
                    </tr>
                    <tr>
                        <td style="padding: 8px; border-bottom: 1px solid #dee2e6; font-weight: bold;">Upload Time:</td>
                        <td style="padding: 8px; border-bottom: 1px solid #dee2e6;">{upload_time}</td>
                    </tr>
                    <tr>
                        <td style="padding: 8px; border-bottom: 1px solid #dee2e6; font-weight: bold;">Threshold:</td>
                        <td style="padding: 8px; border-bottom: 1px solid #dee2e6; color: #dc3545; font-weight: bold;">{threshold_minutes} minutes exceeded</td>
                    </tr>
                </table>
                
                <h3 style="color: #495057; border-bottom: 2px solid #e9ecef; padding-bottom: 10px;">🔧 Recommended Actions</h3>
                <ul style="background-color: #f8f9fa; padding: 15px 15px 15px 30px; border-left: 4px solid #007bff; margin-bottom: 20px;">
                    <li style="margin-bottom: 8px;">Check system logs for processing errors</li>
                    <li style="margin-bottom: 8px;">Verify document format and content quality</li>
                    <li style="margin-bottom: 8px;">Monitor system performance and resource usage</li>
                    <li style="margin-bottom: 0;">Consider manual intervention if needed</li>
                </ul>
                
                <div style="text-align: center; margin-top: 30px; padding-top: 20px; border-top: 1px solid #e9ecef;">
                    <a href="#" style="display: inline-block; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px; font-weight: bold;">View Document in DataTrack</a>
                </div>
                
                <div style="margin-top: 30px; padding: 15px; background-color: #f8f9fa; border-radius: 4px; text-align: center; font-size: 12px; color: #6c757d;">
                    <p style="margin: 0;">This is an automated message from KMRL DataTrack System.</p>
                    <p style="margin: 5px 0 0 0;">For support, contact: datatrack-support@kmrl.org</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        return subject, html_body
    
    async def send_email(
        self,
        document_id: str,
        filename: str,
        upload_time: str,
        threshold_minutes: int = 2
    ) -> bool:
        """Send automated email notification using Gmail SMTP."""
        
        try:
            # Create email content
            subject, html_body = self._create_email_content(
                document_id, filename, upload_time, threshold_minutes
            )
            
            # Get recipients
            all_recipients = []
            all_recipients.extend(self.config['recipients'].get('admin', []))
            all_recipients.extend(self.config['recipients'].get('staff', []))
            
            if not all_recipients:
                logger.error("No email recipients configured")
                return False
            
            # Create message
            msg = MimeMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.config['gmail_credentials']['email']
            msg['To'] = ', '.join(all_recipients)
            
            # Add HTML content
            html_part = MimeText(html_body, 'html')
            msg.attach(html_part)
            
            # Send email via Gmail SMTP
            smtp_config = self.config['smtp']
            
            with smtplib.SMTP(smtp_config['server'], smtp_config['port']) as server:
                if smtp_config.get('use_tls', True):
                    server.starttls()
                
                server.login(
                    self.config['gmail_credentials']['email'],
                    self.config['gmail_credentials']['app_password']
                )
                
                server.send_message(msg)
            
            logger.info(f"✅ Email sent successfully for document {document_id}")
            logger.info(f"📧 Recipients: {', '.join(all_recipients)}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to send email for document {document_id}: {e}")
            return False


# Singleton instance
_email_service: Optional[AutomatedEmailService] = None

def get_automated_email_service() -> AutomatedEmailService:
    """Get automated email service singleton."""
    global _email_service
    if not _email_service:
        _email_service = AutomatedEmailService()
    return _email_service