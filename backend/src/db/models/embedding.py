"""
Embedding ORM model.
Stores vector embedding metadata (actual vectors in Pinecone).
"""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import Column, Text, Integer, ForeignKey, TIMESTAMP
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from ..base import Base


class Embedding(Base):
    """
    Embeddings table.
    Stores metadata for vector embeddings (actual vectors stored in Pinecone).
    """
    __tablename__ = "embeddings"

    # Primary key
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)

    # Foreign key to document
    document_id = Column(PG_UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)

    # Segment information
    segment_id = Column(Text, nullable=True)  # Optional segment within document (page-1, chunk-2)

    # Vector store reference
    vector_id = Column(Text, nullable=True)  # UUID or Pinecone reference id
    pinecone_namespace = Column(Text, nullable=True)
    dims = Column(Integer, nullable=True)

    # Timestamp
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

    # Flexible metadata
    metadata = Column(JSONB, nullable=False, server_default='{}')

    # Relationships
    document = relationship("Document", back_populates="embeddings")

    def __repr__(self):
        return f"<Embedding(id={self.id}, document_id={self.document_id}, vector_id={self.vector_id})>"
