"""
Document ORM models.
Matches the schema from 001_initial_schema.sql
"""

from datetime import datetime
from typing import Optional
from uuid import uuid4

from sqlalchemy import (
    Column, String, Text, Integer, Numeric, ForeignKey,
    DateTime, UUID, TIMESTAMP, Boolean, JSON
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from ..base import Base


class Document(Base):
    """
    Main documents table.
    Stores document metadata and processing status.
    """
    __tablename__ = "documents"

    # Primary key
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)

    # Tenant support
    tenant_id = Column(PG_UUID(as_uuid=True), nullable=True)

    # Basic metadata
    title = Column(Text, nullable=True)
    description = Column(Text, nullable=True)

    # Ownership and timestamps
    created_by = Column(PG_UUID(as_uuid=True), nullable=True)  # FK to auth.users
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    # Processing status
    status = Column(Text, nullable=False, default="UPLOADING")

    # Classification and metadata
    language = Column(Text, nullable=True)
    category = Column(Text, nullable=True)
    subcategory = Column(Text, nullable=True)
    priority = Column(Integer, nullable=True)
    confidence = Column(Numeric, nullable=True)
    summary = Column(Text, nullable=True)

    # Flexible metadata storage
    metadata = Column(JSONB, nullable=False, server_default='{}')

    # Current version reference
    current_version_id = Column(PG_UUID(as_uuid=True), nullable=True)

    # Relationships
    versions = relationship("DocumentVersion", back_populates="document", cascade="all, delete-orphan")
    entities = relationship("Entity", back_populates="document", cascade="all, delete-orphan")
    embeddings = relationship("Embedding", back_populates="document", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Document(id={self.id}, title={self.title}, status={self.status})>"


class DocumentVersion(Base):
    """
    Document versions table.
    Stores file storage information and version history.
    """
    __tablename__ = "document_versions"

    # Primary key
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)

    # Foreign key to document
    document_id = Column(PG_UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)

    # Storage information
    storage_path = Column(Text, nullable=False)
    storage_provider = Column(Text, nullable=False, default="supabase")
    sha256 = Column(Text, nullable=True)
    mime_type = Column(Text, nullable=True)
    size_bytes = Column(Integer, nullable=True)

    # Upload metadata
    uploaded_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())
    uploader_id = Column(PG_UUID(as_uuid=True), nullable=True)  # FK to auth.users

    # Flexible metadata
    metadata = Column(JSONB, nullable=False, server_default='{}')

    # Relationships
    document = relationship("Document", back_populates="versions")

    def __repr__(self):
        return f"<DocumentVersion(id={self.id}, document_id={self.document_id}, storage_path={self.storage_path})>"
