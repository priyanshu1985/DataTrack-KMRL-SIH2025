"""
Configuration settings for DataTrack AI Service.
Updated for synchronous document processing.
"""

import os
from pathlib import Path
from functools import lru_cache
from typing import Dict, List, Optional, Any
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator
from dotenv import load_dotenv

# Get the directory where this settings.py file is located
CONFIG_DIR = Path(__file__).resolve().parent
# Navigate up to backend directory (src/config -> src -> backend)
BACKEND_DIR = CONFIG_DIR.parent.parent
# Path to .env file in backend directory
DOTENV_PATH = BACKEND_DIR / ".env"

# Explicitly load .env file BEFORE Settings class is instantiated
if DOTENV_PATH.exists():
    load_dotenv(dotenv_path=DOTENV_PATH, override=True)
    print(f"[OK] Loaded .env from: {DOTENV_PATH}")
else:
    print(f"[WARN] .env file not found at: {DOTENV_PATH}")


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    # Application Info
    APP_NAME: str = "DataTrack AI Service"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Gemini AI Configuration
    GEMINI_API_KEY: str
    GEMINI_MODEL: str = "gemini-flash-latest"
    GEMINI_VISION_MODEL: str = "gemini-flash-latest"
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"
    GEMINI_MAX_RETRIES: int = 3
    GEMINI_TIMEOUT: float = 90.0
    GEMINI_RPM_LIMIT: int = 60  # Requests per minute
    GEMINI_TPM_LIMIT: int = 100000  # Tokens per minute

    # AWS S3 Configuration - Support both naming conventions
    S3_ACCESS_KEY: Optional[str] = None
    S3_SECRET_KEY: Optional[str] = None
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    S3_BUCKET: str = Field(default="datatrack-docs")
    S3_REGION: str = Field(default="ap-south-1")
    S3_ENDPOINT_URL: Optional[str] = Field(default=None)  # None for AWS S3

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8001
    SECRET_KEY: str = Field(
        default="datatrack-secret-key-change-in-production",
        description="Secret key for JWT signing (SSE tokens, etc.)"
    )
    SSE_TOKEN_EXPIRY: int = Field(
        default=300,
        description="SSE token expiry time in seconds (default: 5 minutes)"
    )

    # Google Cloud Vision (OCR)
    GOOGLE_CLOUD_PROJECT: Optional[str] = None
    GOOGLE_APPLICATION_CREDENTIALS: Optional[str] = None
    GOOGLE_APPLICATION_CREDENTIALS_BASE64: Optional[str] = None  # For Azure deployment
    VISION_API_ENABLED: bool = True

    @field_validator("GOOGLE_APPLICATION_CREDENTIALS", mode="before")
    @classmethod
    def set_google_credentials_env(cls, v: Optional[str]) -> Optional[str]:
        """
        Set GOOGLE_APPLICATION_CREDENTIALS as OS environment variable.
        Supports both local file path and Azure base64 deployment.
        """
        # Priority 1: Try Azure base64 credentials first
        from ..utils.azure_gcp_setup import setup_google_credentials_azure
        azure_creds = setup_google_credentials_azure()

        if azure_creds:
            return azure_creds

        # Priority 2: Use provided path (local development)
        if v and v.strip():
            v = v.strip()
            if Path(v).exists():
                os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = v
                print(f"[OK] Set GOOGLE_APPLICATION_CREDENTIALS: {v}")
                return v
            else:
                print(f"[WARN] GOOGLE_APPLICATION_CREDENTIALS path not found: {v}")

        return v

    # Caching disabled - no external cache service
    CACHE_TTL: int = 3600  # 1 hour default
    CACHE_ENABLED: bool = False  # No external caching

    # Vector Store (Pinecone)
    PINECONE_API_KEY: Optional[str] = None
    PINECONE_ENVIRONMENT: str = "us-east-1"
    PINECONE_INDEX_NAME: str = "datatrack-documents"

    # Processing
    MAX_DOCUMENT_SIZE_MB: int = 50
    OCR_CONFIDENCE_THRESHOLD: float = 0.7
    CLASSIFICATION_CONFIDENCE_THRESHOLD: float = 0.85
    AUTO_APPROVAL_THRESHOLD: float = 0.95
    MAX_CONCURRENT_REQUESTS: int = 10
    BATCH_SIZE: int = 10

    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 60  # seconds

    # CORS
    ALLOWED_ORIGINS: List[str] = ["http://localhost:8080", "http://localhost:8080", "http://localhost:8001"]

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"

    # Supabase (server-only)
    SUPABASE_URL: Optional[str] = None
    SUPABASE_ANON_KEY: Optional[str] = None
    SUPABASE_SERVICE_ROLE_KEY: Optional[str] = None

    # Database (SQLAlchemy connection string)
    DATABASE_URL: Optional[str] = Field(
        default=None,
        description="PostgreSQL connection URL for SQLAlchemy (e.g., postgresql://user:pass@host:port/db)"
    )

    # Email Notifications (Resend)
    RESEND_API_KEY: Optional[str] = Field(default=None)
    FROM_EMAIL: str = Field(default="", description="Sender email address for notifications (required for email features)")
    ADMIN_EMAIL: str = Field(default="", description="Admin email address for critical alerts (required for email features)")

    # Email Testing Mapping (mock emails -> real emails for testing)
    EMAIL_TEST_MAPPING: Optional[str] = Field(default=None, description="Comma-separated pairs of mock:real emails")

    # Email Rate Limiting
    EMAIL_RATE_LIMIT: int = Field(default=1)
    EMAIL_BATCH_DELAY: float = Field(default=1.5)

    # Notification Settings
    ENABLE_EMAIL_NOTIFICATIONS: bool = Field(default=True)
    CRITICAL_PRIORITY_THRESHOLD: int = 8
    HIGH_PRIORITY_THRESHOLD: int = 6
    FRONTEND_URL: Optional[str] = Field(default="http://localhost:8080")

    @field_validator('S3_ENDPOINT_URL')
    @classmethod
    def validate_s3_endpoint(cls, v: Optional[str]) -> Optional[str]:
        """Validate S3 endpoint URL - should be None for AWS S3."""
        if v == "":
            return None  # Empty string -> None
        if v and v.startswith("https://") and ".s3." in v:
            # Strip bucket name if accidentally included
            if v.count(".s3.") == 1:
                parts = v.split(".s3.")
                # Extract region endpoint only
                region_part = parts[1].split("/")[0]
                return f"https://s3.{region_part}"
        return v

    @property
    def s3_config(self) -> Dict[str, Any]:
        """Get S3 client configuration."""
        config = {
            "aws_access_key_id": self.AWS_ACCESS_KEY_ID,
            "aws_secret_access_key": self.AWS_SECRET_ACCESS_KEY,
            "region_name": self.S3_REGION,
        }

        # Only add endpoint_url for MinIO/custom S3
        if self.S3_ENDPOINT_URL:
            config["endpoint_url"] = self.S3_ENDPOINT_URL

        return config

    # TEMP_SYNC: Feature flags for queue system
    QUEUE_ENABLED: bool = Field(default=True)
    FORCE_SYNC_PROCESSING: bool = Field(default=False)

    # Classification settings
    USE_NATURAL_LANGUAGE_PRIMARY: bool = Field(default=True)

    # Fallback settings
    ENABLE_GEMINI_FALLBACK: bool = Field(default=True)
    ENABLE_KEYWORD_FALLBACK: bool = Field(default=True)

    @property
    def is_queue_enabled(self) -> bool:
        """TEMP_SYNC: Check if queue system should be used."""
        if self.FORCE_SYNC_PROCESSING:
            return False
        return self.QUEUE_ENABLED

    @field_validator("GEMINI_API_KEY", mode="before")
    @classmethod
    def validate_gemini_api_key(cls, v: str) -> str:
        """Validate Gemini API key - warn if missing but don't raise to allow running with AI disabled."""
        # Try to get from environment directly as fallback
        if not v or v == "":
            v = os.environ.get("GEMINI_API_KEY", "")

        # FIX: Warn instead of raise to allow running without AI features
        if not v or v.strip() == "":
            print(
                "\n" + "="*60 + "\n"
                "[WARN] WARNING: GEMINI_API_KEY is not configured!\n"
                "="*60 + "\n"
                "AI features (classification, extraction, summarization) will be disabled.\n"
                "To enable AI features:\n"
                "  1. Create/update .env file in backend/ directory\n"
                "  2. Add: GEMINI_API_KEY=your_api_key_here\n"
                "  3. Get key from: https://aistudio.google.com/app/apikey\n"
                "="*60 + "\n"
            )
            return ""  # Return empty string instead of raising

        return v.strip()

    # Add AWS credential helper methods
    def get_aws_access_key(self) -> str:
        """
        Get AWS access key from either naming convention.
        Supports both S3_ACCESS_KEY and AWS_ACCESS_KEY_ID.

        Returns:
            str: AWS access key ID

        Raises:
            ValueError: If no access key is configured
        """
        key = self.S3_ACCESS_KEY or self.AWS_ACCESS_KEY_ID
        if not key:
            raise ValueError(
                "AWS credentials not configured. "
                "Set S3_ACCESS_KEY or AWS_ACCESS_KEY_ID in .env file.\n"
                "Example:\n"
                "  S3_ACCESS_KEY=AKIAIOSFODNN7EXAMPLE\n"
                "  S3_SECRET_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
            )
        return key

    def get_aws_secret_key(self) -> str:
        """
        Get AWS secret key from either naming convention.
        Supports both S3_SECRET_KEY and AWS_SECRET_ACCESS_KEY.

        Returns:
            str: AWS secret access key

        Raises:
            ValueError: If no secret key is configured
        """
        secret = self.S3_SECRET_KEY or self.AWS_SECRET_ACCESS_KEY
        if not secret:
            raise ValueError(
                "AWS credentials not configured. "
                "Set S3_SECRET_KEY or AWS_SECRET_ACCESS_KEY in .env file.\n"
                "Example:\n"
                "  S3_ACCESS_KEY=AKIAIOSFODNN7EXAMPLE\n"
                "  S3_SECRET_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
            )
        return secret


# Singleton settings instance
_settings_instance: Optional[Settings] = None


def get_settings() -> Settings:
    """
    Get settings instance (singleton pattern).
    """
    global _settings_instance
    if _settings_instance is None:
        _settings_instance = Settings()
        # FIX: Don't log API keys in production
        if _settings_instance.GEMINI_API_KEY:
            print(f"[OK] Settings loaded with AI features enabled")
        else:
            print(f"[WARN] Settings loaded with AI features DISABLED (no API key)")
        print(f"   Model: {_settings_instance.GEMINI_MODEL}")
    return _settings_instance


# KMRL-specific constants
class KMRLConstants:
    """Domain-specific constants for KMRL document processing."""

    DEPARTMENTS = [
        "ENGINEERING",
        "OPERATIONS",
        "FINANCE",
        "SAFETY",
        "HR",
        "IT",
        "LEGAL",
        "ADMINISTRATION"
    ]

    DOCUMENT_CATEGORIES = [
        "ENGINEERING",
        "MAINTENANCE",
        "SAFETY",
        "FINANCIAL",
        "REGULATORY",
        "HR",
        "LEGAL",
        "OPERATIONAL"
    ]

    PRIORITY_LEVELS = {
        "CRITICAL": 10,
        "HIGH": 8,
        "MEDIUM": 5,
        "LOW": 3,
        "ROUTINE": 1
    }

    HIGH_URGENCY_KEYWORDS = [
        "urgent", "critical", "emergency", "immediate", "asap",
        "deadline", "priority", "important", "attention", "alert"
    ]

    SAFETY_KEYWORDS = [
        "safety", "incident", "accident", "hazard", "risk",
        "compliance", "violation", "inspection", "audit"
    ]

    SUPPORTED_LANGUAGES = ["en", "ml"]  # English and Malayalam

    MAX_TEXT_LENGTH = 100000  # Characters for processing
