"""
Entity ORM model.
Stores extracted structured data from documents.
"""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import Column, Text, Numeric, ForeignKey, TIMESTAMP
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from ..base import Base


class Entity(Base):
    """
    Entities table.
    Stores extracted structured data (dates, amounts, people, etc.).
    """
    __tablename__ = "entities"

    # Primary key
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)

    # Foreign key to document
    document_id = Column(PG_UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)

    # Entity data
    entity_type = Column(Text, nullable=False)  # date, amount, person, org, location, deadline, etc.
    entity_value = Column(Text, nullable=False)
    value_normalized = Column(Text, nullable=True)  # Normalized value (e.g., ISO date)
    confidence = Column(Numeric, nullable=True)

    # Position and context
    span = Column(JSONB, nullable=True)  # { "start": 123, "end": 145, "text": "..." }
    raw = Column(JSONB, nullable=True)  # Raw LLM response snippet

    # Timestamp
    created_at = Column(TIMESTAMP(timezone=True), nullable=False, server_default=func.now())

    # Relationships
    document = relationship("Document", back_populates="entities")

    def __repr__(self):
        return f"<Entity(id={self.id}, type={self.entity_type}, value={self.entity_value})>"
