# DataTrack AI Service – Architecture

This document describes the architecture of the `ai-service` FastAPI application that powers KMRL document processing.

## 1. High-Level System Overview

The AI Service is a stateless FastAPI application that exposes HTTP APIs for document processing. It orchestrates multiple external AI and data services:

- **Gemini AI** – text generation, classification, extraction, priority scoring, summarization
- **Gemini Vision** – OCR fallback and enhancement
- **Google Cloud Vision API** – primary OCR for images/PDFs (if enabled)
- **Pinecone** – vector store for semantic search and similarity (optional)

### 1.1 Text Architecture Diagram (ASCII)

```text
+-------------------------------+            +-------------------+
|      Client Applications      |            |   Admin/Dev Tools |
|  (Next.js frontend, scripts)  |            | (curl, pytest, ..)|
+---------------+---------------+            +---------+---------+
                | HTTP (JSON)                         |
                v                                     |
        +---------------------------+                 |
        |     DataTrack AI Service  |  FastAPI        |
        |         (main.py)        |  Uvicorn        |
        +------------+-------------+                 |
                     |
        +------------+-------------+------------------------------+
        |            |             |              |               |
        v            v             v              v               v
+---------------+ +-----------+ +-----------+ +-----------+ +-------------+
| Vision OCR    | |Classifier | |Extractor  | |Scorer     | |Summarizer   |
| (vision_ocr)  | |Service    | |Service    | |Service    | |Service      |
+-------+-------+ +-----+-----+ +-----+-----+ +-----+-----+ +------+------+
        |               |             |             |              |
        v               v             v             v              v
+----------------+  +------------------------------+         +-----------+
| Google Vision  |  | Gemini Client (gemini_client)|         | Gemini AI |
|  (optional)    |  |  - text model                |<------->| (text &   |
+----------------+  |  - vision model              |         |  vision)  |
                    +------------------------------+         +-----------+
                        +----------------+ <------> +--------------+
                        | Embeddings     |          | Pinecone     |
                        | Service        |          | Vector Index |
                        | (embeddings.py)|          +--------------+
                        +----------------+
```

## 2. Components

### 2.1 FastAPI Application (`src/main.py`)

Responsible for:
- App lifecycle (`lifespan` context manager) – initializing Gemini client, cache, metrics
- Middleware – CORS, GZip compression, process-time header
- Dependency injection for services
- HTTP endpoints for all AI operations

Key modules used:
- `config.settings.get_settings()` – typed configuration
- `utils.monitoring.MetricsCollector` – metrics holder (future extension)
- Service classes from `src/services/*` and `src/models/*`

### 2.2 Configuration (`src/config/settings.py`)

- Uses `pydantic-settings` to load env vars from `.env` and OS environment.
- Central `Settings` class exposes:
  - Application & server config (host, port, workers)
  - Gemini configuration & rate limits
  - Google Vision configuration
  - Pinecone vector store configuration
  - Processing thresholds and rate limiting parameters
- Enforces presence of `GEMINI_API_KEY` at startup (raises if missing).
- Sets `GOOGLE_APPLICATION_CREDENTIALS` environment variable when configured.
- Exposes domain-specific constants via `KMRLConstants` (departments, categories, keywords).

### 2.3 Prompt Templates (`src/config/prompts.py`)

- Centralizes all Gemini prompt templates for:
  - Classification
  - Entity extraction
  - Priority scoring
  - Summarization
  - OCR enhancement
- `get_prompt(prompt_type, **kwargs)` performs template selection and interpolation.

### 2.4 Gemini Client (`src/models/gemini_client.py`)

Core abstraction over Google Gemini APIs with:

- **Singleton pattern** via `get_gemini_client()` (shared across app)
- **RateLimiter** for requests-per-minute (RPM) and tokens-per-minute (TPM)
- **Retry logic** using `tenacity` with exponential backoff
- Shared `GenerativeModel` instances for text and vision models

Capabilities:
- `generate_text(...)` – structured JSON text generation
  - Handles markdown JSON blocks
  - Supports system instructions and temperature overrides
- `generate_with_image(...)` – prompt + image (for OCR, analysis)
- Embedding helpers (used by some parts, though primary embedding logic is in `embeddings.py`)
- `get_metrics()` – Gemini usage and rate limiter status

### 2.5 OCR Service (`src/models/vision_ocr.py`)

`VisionOCRService` encapsulates OCR logic:

- Uses `get_settings()` and `get_gemini_client()`
- Lazy loads Google Cloud Vision client when `VISION_API_ENABLED = true`
- Supports:
  - **PDF** processing by converting pages to images via `pdf2image` or `PyMuPDF` (fitz)
  - **Image** processing for `png`, `jpg`, `jpeg`, `tiff` etc.
- Processing pipeline:
  1. Decode base64 or download from `image_url`
  2. Determine MIME type from `file_type`
  3. For PDFs, convert pages to images and OCR page-by-page
  4. Use Google Vision (if available) as primary OCR for images
  5. Fallback to Gemini Vision (`generate_with_image`) when needed
  6. Optionally enhance text with a Gemini-based OCR enhancement prompt
  7. Detect language (simple heuristic for Malayalam Unicode range)

Outputs an `OCRResult` Pydantic model consumed by `/api/ocr` and `/api/process`.

### 2.6 Document Classification (`src/services/classifier.py`)

`ClassifierService`:

- Uses `get_gemini_client()` and `get_prompt("classification", ...)`
- Truncates long text to ~8000 chars for context budgeting
- Adds optional language hint into context
- Expects JSON output and normalizes category to KMRL categories
- Returns `ClassificationResult` model
- Exposes a `batch_classify` helper for concurrent classification of multiple documents

### 2.7 Entity Extraction (`src/services/extractor.py`)

`ExtractorService`:

- Uses Gemini with an entity extraction prompt
- Handles inconsistent LLM output formats by:
  - Normalizing entity types and aliases (PERSON/ORG/AMOUNT/etc.)
  - Parsing structured JSON or attempting regex-based recovery from `raw_text`
- Supports:
  - Filtering by specific `entity_types`
  - Enriching with `KeyInformation` fields (primary subject, deadline, responsible party)
  - Optional inline summary from the same response

Outputs `ExtractionResult` with `Entity[]` and key information.

### 2.8 Priority Scoring (`src/services/scorer.py`)

`ScorerService` combines:

- Rule-based scoring (urgency keywords, safety keywords, deadline patterns, category weights)
- AI-based scoring using Gemini with a structured priority-scoring prompt

Pipeline:
- `_rule_based_scoring(...)` → base score and `UrgencyFactor[]`
- `_ai_scoring(...)` → AI recommendation (JSON)
- Combine (60% AI, 40% rules) into final `priority_score` (1–10)
- Map score to `priority_level` (CRITICAL/HIGH/MEDIUM/LOW/ROUTINE)
- Determine routing recommendations based on category and criticality

Outputs `PriorityResult` consumed by `/api/priority` and `/api/process`.

### 2.9 Summarization (`src/services/summarizer.py`)

`SummarizerService`:

- Uses Gemini with a summarization prompt
- Produces structured `SummaryResult` containing:
  - `executive_summary`
  - `key_points[]`
  - `action_items[]`
  - `important_dates[]`
  - `document_language`
- Provides convenience methods:
  - `quick_summary(text, sentences)` – short summary string
  - `extract_action_items_only(text)` – only action items

### 2.10 Embeddings & Vector Store (`src/models/embeddings.py`)

`EmbeddingsService` (singleton via `get_embeddings_service()`):

- Manages text embeddings using `google-generativeai.embed_content` with `text-embedding-004`
- Features:
  - Single and batch embedding generation with retry + truncation
  - In-memory caching for repeated requests
  - Task types for different use cases: `retrieval_document`, `retrieval_query`, `semantic_similarity` etc.
- Pinecone integration:
  - Lazy-initializes Pinecone client/index from env vars
  - `upsert_document` and `upsert_documents_batch` for indexing
  - `search` for semantic search with filters and metadata
  - `find_similar` for similar-doc retrieval
  - `delete_document` and `delete_documents_batch`
- Additional utilities:
  - `compute_similarity(text1, text2)` – cosine similarity between two embeddings
  - `get_metrics()` – embedding and cache statistics

### 2.11 Monitoring (`src/utils/monitoring.py`)

`MetricsCollector`:

- Collects request-level metrics and can summarize:
  - Total and recent requests
  - Error rate
  - Average and P95 latencies
  - Counts per status group (2xx/4xx/5xx)
  - Breakdown by endpoint
  - Service-level health snapshots
- Can emit Prometheus-style metrics text via `get_prometheus_metrics()`

Current wiring:
- Instance is created and stored on `app.state.metrics` in `lifespan` but not yet wired to every endpoint; ready for future instrumentation.

`/metrics` endpoint in `main.py` currently returns metrics from the Gemini client or embeddings service (configured there), not the Prometheus string. This can be extended in future.

## 3. Data Flow – Document Processing Pipeline

### 3.1 Full Pipeline (`POST /api/process`)

1. **Input Validation**
   - Accepts `DocumentProcessRequest` with `document_id`, and some combination of `text`, `image_base64`, or `file_url`.

2. **OCR (if needed)**
   - If `image_base64` or `file_url` provided:
     - `VisionOCRService.process(...)` is called.
     - PDF → images via `pdf2image`/`PyMuPDF`, or direct image handling.
     - Uses Google Vision (if enabled), otherwise Gemini Vision.
   - If OCR returns non-empty text, pipeline uses that as `text`.
   - OCR errors are recorded in `errors[]` but do not abort the whole pipeline unless there is no text at all.

3. **Text Availability Check**
   - If after OCR there is no non-empty text, raises `HTTPException(400)` with `"No text provided or extracted"`.

4. **Classification**
   - `ClassifierService.classify(text)`
   - On success, `steps_completed` includes `"classification"`.
   - On failure, error is appended to `errors[]`, pipeline continues.

5. **Entity Extraction**
   - `ExtractorService.extract(text, category=classification.category?)`
   - On success, `steps_completed` includes `"extraction"`.
   - On failure, error appended, pipeline continues.

6. **Priority Scoring**
   - `ScorerService.score(text, category, entities=extraction.model_dump()?)`
   - On success, `steps_completed` includes `"priority"`.
   - On failure, error appended, pipeline continues.

7. **Summarization**
   - `SummarizerService.summarize(text, category, priority=priority.priority_score?)`
   - On success, `steps_completed` includes `"summarization"`.
   - On failure, error appended, pipeline continues.

8. **Status Resolution**
   - If any step succeeded → `status = PARTIAL` or `SUCCESS` depending on errors
   - If all steps failed → `status = FAILED`

9. **Webhook Callback (optional)**
   - If `callback_url` set, a background task (`send_webhook`) posts the full result JSON to the callback.

10. **Response**
    - Returns `DocumentProcessResponse` with `FullProcessingResult` including `steps_completed`, `errors`, and total time.

### 3.2 OCR-Only Flow (`POST /api/ocr`)

- Bypasses classification/extraction/scoring/summarization; returns `OCRResult` only.

### 3.3 Vector Search Flow

- Indexing (`POST /api/index`)
  - `EmbeddingsService.upsert_document(id, text, metadata)`
  - Generates document embedding
  - Upserts vector into Pinecone with metadata (text preview, length, model)

- Search (`POST /api/search`)
  - `EmbeddingsService.search(query, top_k, filters, include_metadata)`
  - Generates query embedding and queries Pinecone

- Similar documents (`GET /api/similar/{id}`)
  - Fetches source vector from Pinecone
  - Queries for similar vectors, optionally excluding self

- Text similarity (`POST /api/similarity`)
  - Embeds both input texts with similarity task type
  - Computes cosine similarity on the two vectors

## 4. Integration Points

### 4.1 Gemini AI (Text, Vision, Embeddings)

- **Text** – classification, extraction, priority scoring, summarization, OCR enhancement
- **Vision** – OCR fallback and direct PDF/image processing
- **Embeddings** – semantic search and similarity via `google-generativeai.embed_content`

Configuration via env:
- `GEMINI_API_KEY`
- `GEMINI_MODEL`
- `GEMINI_VISION_MODEL`
- `GEMINI_EMBEDDING_MODEL`
- `GEMINI_RPM_LIMIT`, `GEMINI_TPM_LIMIT`

### 4.2 Google Cloud Vision API

- Used from `VisionOCRService` for high-quality OCR when:
  - `VISION_API_ENABLED = true`
  - `GOOGLE_APPLICATION_CREDENTIALS` points to a valid service account JSON
- Primary OCR for images (non-PDF) when available; otherwise, Gemini Vision is used.

### 4.3 Pinecone Vector Database

- Used only when `PINECONE_API_KEY` and `PINECONE_INDEX_NAME` are configured
- `EmbeddingsService.pinecone_index` lazy-creates a client and index handle
- Endpoints depending on Pinecone:
  - `/api/index`
  - `/api/search`
  - `/api/similar/{document_id}`
- If not configured:
  - Indexing returns `success: false`
  - Search/similar endpoints return empty results but do not crash

## 5. Non-Functional Considerations

### 5.1 Performance & Scalability

- Asynchronous FastAPI endpoints using `async`/`await`
- Gemini and embedding calls offloaded to threads via `asyncio.to_thread`
- Rate limiting and batching to stay within Gemini and Pinecone quotas
- GZip middleware reduces payload size for large responses

### 5.2 Resilience

- Tenacity-based retries for Gemini calls
- External services (Pinecone, Google Vision) are optional where possible:
  - Fallbacks: Gemini Vision, no-op vector search
- Errors are captured per step in the full processing pipeline, enabling partial success.

### 5.3 Observability

- `X-Process-Time-Ms` header added by HTTP middleware for every request
- Internal `MetricsCollector` ready to be wired to endpoints
- `/metrics` endpoint exposes AI usage metrics (and can be extended for Prometheus)

---

This architecture is optimized for the hackathon context: quick to deploy, easy to extend, and resilient to missing optional infrastructure (Pinecone, Vision API) while still supporting a rich demo of KMRL document intelligence.
