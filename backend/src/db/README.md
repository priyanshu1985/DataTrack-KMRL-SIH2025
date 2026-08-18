# Database Layer - SQLAlchemy ORM

This directory contains SQLAlchemy ORM models and session management for DataTrack.

## Structure

```
db/
├── __init__.py           # Package exports
├── base.py              # SQLAlchemy declarative base
├── session.py           # Database engine and session factory
└── models/              # ORM models
    ├── __init__.py      # Model exports
    ├── document.py      # Document and DocumentVersion models
    ├── entity.py        # Entity model
    ├── embedding.py     # Embedding model
    └── file_hash.py     # FileHash model
```

## Configuration

Set the `DATABASE_URL` environment variable in your `.env` file:

```env
# PostgreSQL connection string
DATABASE_URL=postgresql://username:password@localhost:5432/datatrack

# Or for Supabase
DATABASE_URL=postgresql://postgres:password@db.supabase.co:5432/postgres
```

## Usage

### In FastAPI Routes

```python
from fastapi import Depends
from sqlalchemy.orm import Session
from src.db import get_db
from src.db.models import Document

@router.get("/documents/{document_id}")
def get_document(document_id: str, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.id == document_id).first()
    return document
```

### Direct Session Usage

```python
from src.db import SessionLocal
from src.db.models import Document

# Create session
db = SessionLocal()

try:
    # Query documents
    documents = db.query(Document).filter(Document.status == "COMPLETED").all()

    # Create new document
    new_doc = Document(
        title="Test Document",
        status="UPLOADING",
        created_by=user_id
    )
    db.add(new_doc)
    db.commit()
    db.refresh(new_doc)

finally:
    db.close()
```

## Models

### Document
Main document metadata and processing status.

**Key Fields:**
- `id`: UUID primary key
- `title`, `description`: Document info
- `status`: UPLOADING, PROCESSING, COMPLETED, FAILED
- `category`, `subcategory`: Classification results
- `priority`: Priority score (1-10)
- `metadata`: JSONB flexible storage
- `created_by`: User UUID (FK to auth.users)

### DocumentVersion
File storage and version history.

**Key Fields:**
- `id`: UUID primary key
- `document_id`: FK to documents
- `storage_path`: S3/Supabase path
- `storage_provider`: "supabase", "s3"
- `mime_type`, `size_bytes`: File metadata
- `sha256`: Content hash for deduplication

### Entity
Extracted structured data (dates, amounts, people, etc.).

**Key Fields:**
- `id`: UUID primary key
- `document_id`: FK to documents
- `entity_type`: date, amount, person, org, location, deadline
- `entity_value`: Extracted value
- `value_normalized`: Normalized form (e.g., ISO date)
- `confidence`: Extraction confidence score
- `span`: JSONB with text position

### Embedding
Vector embedding metadata (vectors stored in Pinecone).

**Key Fields:**
- `id`: UUID primary key
- `document_id`: FK to documents
- `vector_id`: Reference to Pinecone vector
- `pinecone_namespace`: Pinecone namespace
- `dims`: Vector dimensions
- `segment_id`: Document segment (page-1, chunk-2)

### FileHash
File deduplication by SHA256 hash.

**Key Fields:**
- `id`: UUID primary key
- `sha256`: Unique file hash
- `document_id`: Reference to document (nullable)

## Schema Alignment

These models match the schema defined in:
```
backend/migrations/001_initial_schema.sql
```

All field names, types, and relationships are aligned with the PostgreSQL migration.

## Relationships

- `Document.versions` → List of `DocumentVersion`
- `Document.entities` → List of `Entity`
- `Document.embeddings` → List of `Embedding`
- All use CASCADE delete (deleting document removes related records)

## Fallback Behavior

If `DATABASE_URL` is not set, the system falls back to in-memory SQLite for local testing.

**Production:** Always set `DATABASE_URL` to a real PostgreSQL instance.

## Initialization

To create tables on startup:

```python
from src.db.session import init_db

# In main.py startup event
@app.on_event("startup")
async def startup():
    init_db()  # Creates tables if they don't exist
```

**Note:** In production with Supabase, tables are managed via migrations, not programmatically.
