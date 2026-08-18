"""
FileHash ORM model.
Stores file hashes for deduplication.
"""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import Column, Text, ForeignKey, TIMESTAMP
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.sql import func

from ..base import Base


class FileHash(Base):
    """
    File hashes table.
    Stores SHA256 hashes for file deduplication.
    """
    __tablename__ = "file_hashes"

    # Primary key
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)

    # Hash value (unique)
    sha256 = Column(Text, unique=True, nullable=False)

    # Reference to document (nullable for orphaned hashes)
    document_id = Column(PG_UUID(as_uuid=True), nullable=True)

    # Timestamp
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

    def __repr__(self):
        return f"<FileHash(id={self.id}, sha256={self.sha256[:16]}...)>"
