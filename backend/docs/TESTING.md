# DataTrack AI Service – Testing Guide

This guide explains how to manually test the `ai-service` using the provided Python scripts and basic curl calls.

The goal is to quickly verify that the full document-processing pipeline and embeddings APIs work end-to-end.

## 1. Prerequisites

- Python 3.11+
- Dependencies installed:

```powershell
cd "D:\SIH 2025\KMRL Project\DataTrack-KMRL-SIH2025\ai-service"
pip install -r requirements.txt
```

- `.env` configured with at least a valid `GEMINI_API_KEY`.
- AI service running locally on `http://localhost:8001`:

```powershell
cd "D:\SIH 2025\KMRL Project\DataTrack-KMRL-SIH2025\ai-service"
python -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8001
```

## 2. Health Check

Before running any tests, confirm the service is up:

```powershell
curl http://localhost:8001/health
```

Expected:
- HTTP `200 OK`
- JSON with `success: true` and `status: "healthy"` or `"degraded"`.

## 3. Full Document Processing Test – `test-full-process.py`

Script: `ai-service/test/test-full-process.py`

This script exercises the **entire pipeline** via `POST /api/process`:

1. Reads a PDF file.
2. Encodes it as base64.
3. Sends it to `/api/process` as `image_base64` with `file_type="pdf"`.
4. Prints the full JSON response and a human-readable summary of each step.

### 3.1 Usage

From the `ai-service/test` directory:

```powershell
cd "D:\SIH 2025\KMRL Project\DataTrack-KMRL-SIH2025\ai-service\test"

# Option A: Let the script auto-pick the smallest sample PDF
python test-full-process.py

# Option B: Provide a specific PDF path
python test-full-process.py "D:\SIH 2025\KMRL Project\DataTrack-KMRL-SIH2025\data\sample-documents\safety\saction_order.pdf"
```

### 3.2 What It Does

- Discovers sample PDFs in `data/sample-documents/**` if no path is given.
- Prepares a `DocumentProcessRequest` payload and sends it to:
  - `http://localhost:8001/api/process`
- Waits up to 180 seconds (for large or slow OCR/LLM calls).
- Prints:
  - Full JSON response
  - High-level summary:
    - `status`, `document_id`, total processing time
    - Steps completed and per-step errors
    - OCR word count and confidence
    - Classification result (category, confidence)
    - Extraction sample entities
    - Priority (score/level)
    - Summary preview

### 3.3 Manual Test Checklist

Use the script’s output to verify:

- [ ] OCR extracted non-empty text (`word_count > 0`).
- [ ] Classification category matches the sample document type (e.g. `SAFETY` for safety reports).
- [ ] Some entities are extracted (e.g. dates, locations, amounts).
- [ ] Priority score is reasonable (higher for urgent/safety documents).
- [ ] Summary is non-empty and coherent.

### 3.4 Common Issues

- **ConnectionError**:
  - Service not running on `:8001`.
  - Fix: Start Uvicorn with the command above.

- **Timeout**:
  - Very large or complex documents can take time.
  - Fix: Ensure network to Gemini/Google is stable; try a smaller sample.

- **Invalid JSON response**:
  - Check server logs for Python tracebacks.

## 4. Embeddings & Search Tests – `test-embeddings-api.py`

Script: `ai-service/test/test-embeddings-api.py`

This script tests vector-related endpoints:

- `GET /health`
- `POST /api/embed`
- `POST /api/similarity`
- `POST /api/index`
- `POST /api/search`
- `GET /api/similar/{document_id}`

### 4.1 Usage

From the `ai-service/test` directory:

```powershell
cd "D:\SIH 2025\KMRL Project\DataTrack-KMRL-SIH2025\ai-service\test"
python test-embeddings-api.py
```

### 4.2 What Each Test Does

1. **Health Check**
   - Calls `GET /health`.
   - Fails early if service not reachable.

2. **Test 1: Generate Embeddings (`/api/embed`)**
   - Sends 3 sample KMRL-related sentences.
   - Expects a list of embeddings and correct dimensions (e.g. `768`).

3. **Test 2: Text Similarity – Similar Texts (`/api/similarity`)**
   - Compares two maintenance-related sentences.
   - Expects a relatively **high** similarity score (e.g. > 0.6).

4. **Test 3: Text Similarity – Dissimilar Texts**
   - Compares a maintenance sentence vs. a random weather sentence.
   - Expects a **low** similarity score (< 0.5) and prints a note if correctly identified as dissimilar.

5. **Test 4: Index Document (`/api/index`)**
   - Attempts to index a test document `test-doc-001`.
   - If Pinecone is **not** configured, this may fail gracefully, and the script treats “Pinecone not configured” as acceptable.

6. **Test 5: Semantic Search (`/api/search`)**
   - Searches for `"metro rail safety inspection"`.
   - If Pinecone has indexed docs, returns matching documents.
   - If not configured or empty, prints a warning but not a hard failure.

7. **Test 6: Similar Documents (`/api/similar/{document_id}`)**
   - Searches for documents similar to `test-doc-001`.
   - If Pinecone has records, returns a list; otherwise warns.

### 4.3 Expected Outcomes

Minimal acceptable outcome:

- [ ] Health check passes.
- [ ] Embeddings test passes (`/api/embed`).
- [ ] Similarity tests pass for both similar and dissimilar pairs.
- [ ] Index/search/similar tests:
  - Either succeed (if Pinecone configured), or
  - Soft-fail with clear "Pinecone not configured" warnings but do not crash.

## 5. Ad-hoc Endpoint Testing (curl)

### 5.1 Classification

```powershell
curl -X POST http://localhost:8001/api/classify `
  -H "Content-Type: application/json" `
  -d '{
    "text": "Safety inspection report for Aluva metro station...",
    "include_reasoning": true
  }'
```

Check that category is `SAFETY` (for safety docs) and confidence is reasonable.

### 5.2 OCR

```powershell
curl -X POST http://localhost:8001/api/ocr `
  -H "Content-Type: application/json" `
  -d '{
    "image_url": "https://example.com/kmrl/safety_notice.pdf",
    "file_type": "pdf",
    "enhance_text": true,
    "language_hints": ["en", "ml"]
  }'
```

Verify `extracted_text`, `word_count`, and `language_detected`.

### 5.3 Priority Scoring

```powershell
curl -X POST http://localhost:8001/api/priority `
  -H "Content-Type: application/json" `
  -d '{
    "text": "URGENT: Safety incident at Aluva station requires immediate action.",
    "category": "SAFETY"
  }'
```

Expect a high priority score (e.g. 8–10) and routing including `SAFETY_OFFICER` and `OPERATIONS_MANAGER`.

## 6. Notes on Automated Tests (`pytest`)

Although this project primarily uses manual test scripts for hackathon speed, the dependencies include `pytest` and `pytest-asyncio`. You can add unit/integration tests under `ai-service/test` or a new `tests/` directory and run:

```powershell
cd "D:\SIH 2025\KMRL Project\DataTrack-KMRL-SIH2025\ai-service"
pytest
```

For the hackathon scope, prioritize:

- Manual pipeline tests using `test-full-process.py`.
- Embeddings/similarity tests using `test-embeddings-api.py`.
- Quick curl checks for individual endpoints as needed.

## 7. Troubleshooting Checklist

- [ ] `.env` has a valid `GEMINI_API_KEY`.
- [ ] `python -m uvicorn src.main:app ...` shows no startup errors.
- [ ] `GET /health` responds with `success: true`.
- [ ] For OCR issues, confirm `VISION_API_ENABLED` and credentials path if using Google Vision.
- [ ] For Pinecone issues, verify API key, index name, and environment.


With these scripts and checks, you can validate that the AI Service is demo-ready end-to-end for KMRL document processing.
