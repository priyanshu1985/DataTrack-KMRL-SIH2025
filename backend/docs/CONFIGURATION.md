# DataTrack AI Service – Configuration Guide

This guide documents all environment variables and external API configuration required to run the `ai-service` FastAPI application.

The primary configuration source is `src/config/settings.py` (Pydantic `Settings` class) and `.env` (see `.env.example`).

## 1. Environment File

Base `.env` template (simplified from `.env.example`):

```dotenv
# Application
APP_NAME=DataTrack AI Service
APP_VERSION=1.0.0
DEBUG=true
ENVIRONMENT=development

# Server
HOST=0.0.0.0
PORT=8001
WORKERS=4

# Gemini AI (Required)
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
GEMINI_VISION_MODEL=gemini-2.5-flash
GEMINI_EMBEDDING_MODEL=text-embedding-004
GEMINI_MAX_RETRIES=3
GEMINI_TIMEOUT=30.0
GEMINI_RPM_LIMIT=60
GEMINI_TPM_LIMIT=100000

# Google Cloud Vision (Optional)
GOOGLE_CLOUD_PROJECT=your_project_id
GOOGLE_APPLICATION_CREDENTIALS=/absolute/path/to/credentials.json
VISION_API_ENABLED=true

# Pinecone Vector Store (Optional)
PINECONE_API_KEY=your_pinecone_key
PINECONE_ENVIRONMENT=us-east-1
PINECONE_INDEX_NAME=datatrack-documents

# Processing
MAX_DOCUMENT_SIZE_MB=50
OCR_CONFIDENCE_THRESHOLD=0.7
CLASSIFICATION_CONFIDENCE_THRESHOLD=0.85
AUTO_APPROVAL_THRESHOLD=0.95
MAX_CONCURRENT_REQUESTS=10
BATCH_SIZE=10

# Rate Limiting
RATE_LIMIT_REQUESTS=100
RATE_LIMIT_WINDOW=60

# CORS
ALLOWED_ORIGINS=["http://localhost:8080","http://localhost:8001", "http://localhost:8080"]

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json
```

## 2. Environment Variables Reference

### 2.1 Application & Server

| Variable              | Required | Default                 | Description |
|-----------------------|----------|-------------------------|-------------|
| `APP_NAME`           | No       | `DataTrack AI Service`  | Display name returned by `/` root endpoint. |
| `APP_VERSION`        | No       | `1.0.0`                 | API version reported in `/health`. |
| `DEBUG`              | No       | `false`                 | Enables debug mode and uvicorn reload in `__main__`. |
| `ENVIRONMENT`        | No       | `development`           | Environment label (development/staging/production). |
| `HOST`               | No       | `0.0.0.0`               | Bind address for Uvicorn. |
| `PORT`               | No       | `8001`                  | Port for HTTP server. |
| `WORKERS`            | No       | `4`                     | Number of Uvicorn workers in `__main__` block. |

### 2.2 Gemini AI (REQUIRED)

These must be set for the service to start. `Settings.validate_gemini_api_key` enforces presence of a non-empty key.

| Variable               | Required | Default              | Description |
|------------------------|----------|----------------------|-------------|
| `GEMINI_API_KEY`       | **Yes**  | *(none)*            | Google Gemini API key from Google AI Studio. |
| `GEMINI_MODEL`         | No       | `gemini-2.5-flash`   | Text model used for classification, extraction, scoring, summarization. |
| `GEMINI_VISION_MODEL`  | No       | `gemini-2.5-flash`   | Vision-capable model for image/PDF OCR fallback. |
| `GEMINI_EMBEDDING_MODEL` | No    | `text-embedding-004` | Embedding model used for vector generation. |
| `GEMINI_MAX_RETRIES`   | No       | `3`                  | Max retries for Gemini API calls. |
| `GEMINI_TIMEOUT`       | No       | `30.0`               | Request timeout in seconds (used in prompts/config). |
| `GEMINI_RPM_LIMIT`     | No       | `60`                 | Approximate requests per minute allowed (for internal rate limiter). |
| `GEMINI_TPM_LIMIT`     | No       | `100000`             | Approximate tokens per minute allowed. |

**API Key Validation**

If `GEMINI_API_KEY` is missing or empty, the service will fail fast with an error message suggesting how to configure the key and where to obtain it.

### 2.3 Google Cloud Vision (OCR)

Optional; used when `VISION_API_ENABLED=true` and credentials are valid.

| Variable                     | Required | Default | Description |
|------------------------------|----------|---------|-------------|
| `GOOGLE_CLOUD_PROJECT`       | No       | `None`  | GCP project ID (informational, used by Vision client). |
| `GOOGLE_APPLICATION_CREDENTIALS` | No   | `None`  | ABSOLUTE path to a service account JSON key. When set, `settings` will also set `os.environ["GOOGLE_APPLICATION_CREDENTIALS"]`. |
| `VISION_API_ENABLED`         | No       | `False` | Enables Google Vision client. When false, OCR relies on Gemini Vision only. |

**Setup Steps**

1. In Google Cloud Console:
   - Enable **Vision API**.
   - Create a **Service Account** with `roles/vision.user`.
   - Create and download a JSON key.
2. Place the JSON on disk on the server (e.g. `/secrets/kmrl-vision-sa.json`).
3. Set in `.env`:

```dotenv
GOOGLE_APPLICATION_CREDENTIALS=/secrets/kmrl-vision-sa.json
VISION_API_ENABLED=true
```

### 2.4 Pinecone Vector Store

Optional; required only for semantic search and similar-document features.

| Variable              | Required | Default               | Description |
|-----------------------|----------|-----------------------|-------------|
| `PINECONE_API_KEY`    | No       | `None`                | Pinecone API key. If not set, vector operations become no-ops. |
| `PINECONE_ENVIRONMENT`| No       | `us-east-1`           | Pinecone deployment environment/region. |
| `PINECONE_INDEX_NAME` | No       | `datatrack-documents` | Name of the vector index used for documents. |

**Setup Steps**

1. Sign up at [Pinecone](https://www.pinecone.io/) and get an API key.
2. Create an index (dimension should match embedding dimensions – `768` for `text-embedding-004`).
3. Set in `.env`:

```dotenv
PINECONE_API_KEY=your_pinecone_key
PINECONE_ENVIRONMENT=us-east-1
PINECONE_INDEX_NAME=datatrack-documents
```

If `PINECONE_API_KEY` is missing:
- `/api/index` will log a warning and return `success: false`.
- `/api/search` and `/api/similar/{id}` will return empty results but keep the service running.

### 2.5 Processing & Rate Limiting

| Variable                          | Required | Default | Description |
|-----------------------------------|----------|---------|-------------|
| `MAX_DOCUMENT_SIZE_MB`            | No       | `50`    | Soft limit used by business logic to guard against huge inputs. |
| `OCR_CONFIDENCE_THRESHOLD`        | No       | `0.7`   | Confidence level below which OCR results may be flagged. |
| `CLASSIFICATION_CONFIDENCE_THRESHOLD` | No   | `0.85`  | Threshold for considering classification reliable. |
| `AUTO_APPROVAL_THRESHOLD`         | No       | `0.95`  | Example threshold for potential auto-approval (domain-specific). |
| `MAX_CONCURRENT_REQUESTS`         | No       | `10`    | Intended concurrency limit; enforced via deployment/infra. |
| `BATCH_SIZE`                      | No       | `10`    | Batch size for embedding generation and vector upserts. |

| Variable            | Required | Default | Description |
|---------------------|----------|---------|-------------|
| `RATE_LIMIT_REQUESTS` | No     | `100`   | Logical max requests per `RATE_LIMIT_WINDOW`. Used for planning/proxy rules. |
| `RATE_LIMIT_WINDOW` | No       | `60`    | Window size in seconds for rate limiting. |

Internal Gemini `RateLimiter` uses `GEMINI_RPM_LIMIT` and `GEMINI_TPM_LIMIT` rather than these two, but they are available for API gateway/CDN configuration.

### 2.6 CORS & Logging

| Variable          | Required | Default                                        | Description |
|-------------------|----------|------------------------------------------------|-------------|
| `ALLOWED_ORIGINS` | No       | `["http://localhost:8080","http://localhost:8001"]` | List of allowed origins for CORS middleware. |
| `LOG_LEVEL`       | No       | `INFO`                                         | Logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`). |
| `LOG_FORMAT`      | No       | `json`                                         | Log format indicator (used by infra/logging stack). |

CORS is configured once in `main.py` at app startup using `settings.ALLOWED_ORIGINS`.

## 3. External API Key Setup

### 3.1 Gemini AI (Google AI Studio)

1. Go to [Google AI Studio](https://aistudio.google.com/app/apikey).
2. Create an API key.
3. Copy the key and set in `.env`:

```dotenv
GEMINI_API_KEY=your_api_key_here
```

4. (Optional) Adjust model names if you have access to different versions:

```dotenv
GEMINI_MODEL=gemini-2.5-flash
GEMINI_VISION_MODEL=gemini-2.5-flash
GEMINI_EMBEDDING_MODEL=text-embedding-004
```

The application validates this key at startup and will not run without it.

### 3.2 Google Cloud Vision

1. In Google Cloud Console:
   - Enable the **Vision API**.
   - Create a **service account** and grant `roles/vision.user`.
   - Generate and download a JSON key.
2. Place it on the server (e.g. `D:\secrets\kmrl-vision.json` on Windows or `/secrets/kmrl-vision.json` on Linux).
3. Set in `.env`:

```dotenv
GOOGLE_APPLICATION_CREDENTIALS=D:\secrets\kmrl-vision.json
VISION_API_ENABLED=true
```

4. Optionally set `GOOGLE_CLOUD_PROJECT` for clarity.

When enabled, `VisionOCRService` will prefer Google Vision for images. If anything fails, it logs a warning and falls back to Gemini Vision.

### 3.3 Pinecone

1. Sign up and create a project and index in Pinecone.
2. Note the **API key**, environment (e.g. `us-east-1`), and index name.
3. Configure `.env`:

```dotenv
PINECONE_API_KEY=your_pinecone_key
PINECONE_ENVIRONMENT=us-east-1
PINECONE_INDEX_NAME=datatrack-documents
```

4. Ensure the index dimension is `768` to match `text-embedding-004`.

If Pinecone is down or misconfigured, the embeddings API will still work; only index/search features will degrade gracefully.

## 4. Required vs Optional Summary

| Category          | Variable(s)                           | Required | Impact if Missing |
|-------------------|----------------------------------------|----------|-------------------|
| Gemini Core       | `GEMINI_API_KEY`                       | **Yes**  | Service will not start. |
| Gemini Models     | `GEMINI_MODEL`, `GEMINI_VISION_MODEL`, `GEMINI_EMBEDDING_MODEL` | No | Defaults used. |
| Google Vision     | `GOOGLE_APPLICATION_CREDENTIALS`, `VISION_API_ENABLED` | No | OCR still works via Gemini Vision, but Google Vision is disabled. |
| Pinecone          | `PINECONE_API_KEY`, `PINECONE_INDEX_NAME` | No   | `/index`, `/search`, `/similar` degrade gracefully (no vector DB). |
| Server/App        | `HOST`, `PORT`, `WORKERS`, `DEBUG`    | No       | Defaults used; suitable for local dev. |
| Rate Limits       | `GEMINI_RPM_LIMIT`, `GEMINI_TPM_LIMIT`| No       | Defaults used; important for production quotas. |

## 5. Local Development Quick Start

1. Copy `.env.example` to `.env`:

```powershell
cd "D:\SIH 2025\KMRL Project\DataTrack-KMRL-SIH2025\ai-service"
Copy-Item .env.example .env
```

2. Edit `.env` and at minimum set:

```dotenv
GEMINI_API_KEY=your_real_key_here
CACHE_ENABLED=false
VISION_API_ENABLED=false
PINECONE_API_KEY=
```

3. Run the service:

```powershell
python -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8001
```

With this minimal configuration, you still get:
- OCR via **Gemini Vision**
- Classification, extraction, priority, summarization via Gemini
- Embeddings and similarity via Gemini

Vector search remains optional and can be enabled later without code changes.
