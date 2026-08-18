"""
Database session management for DataTrack.
Provides SQLAlchemy engine and session factory.
"""

import logging
from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session, Session
from sqlalchemy.pool import NullPool

from ..config.settings import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()

# Database URL configuration
DATABASE_URL = settings.DATABASE_URL

# Create engine with appropriate settings
if DATABASE_URL:
    # Production/development with real database
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,  # Verify connections before using
        pool_size=5,
        max_overflow=10,
        echo=settings.DEBUG,  # Log SQL queries in debug mode
    )
    logger.info("✅ SQLAlchemy engine created with DATABASE_URL")
else:
    # Fallback for local dev without database (using NullPool)
    logger.warning("⚠️ DATABASE_URL not set - using in-memory SQLite for local dev")
    DATABASE_URL = "sqlite:///:memory:"
    engine = create_engine(
        DATABASE_URL,
        poolclass=NullPool,
        echo=settings.DEBUG,
    )

# Session factory
SessionLocal = scoped_session(
    sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )
)


def get_db() -> Generator[Session, None, None]:
    """
    Dependency function for FastAPI to get database session.

    Usage:
        @router.get("/endpoint")
        def endpoint(db: Session = Depends(get_db)):
            # Use db session
            pass

    Yields:
        Session: SQLAlchemy database session
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """
    Initialize database tables.
    Call this on application startup if needed.
    """
    from .base import Base
    from .models import document, entity, embedding, file_hash

    logger.info("🔨 Creating database tables...")
    Base.metadata.create_all(bind=engine)
    logger.info("✅ Database tables created successfully")
