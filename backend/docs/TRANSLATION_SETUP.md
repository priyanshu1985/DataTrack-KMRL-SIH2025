# Translation Service Setup Guide

## Overview

The translation service automatically detects Malayalam text in OCR results and translates it to English for downstream processing (classification, extraction, summarization).

## Architecture

```
OCR → Translation (Malayalam → English) → Classification → Entity Extraction → Summarization
```

### Flow

1. **OCR extracts text** from uploaded document
2. **Language detection** identifies if text is Malayalam (`ml`)
3. **Translation** (if Malayalam):
   - Text is chunked into manageable pieces (default: 3000 chars)
   - Each chunk is translated using Google Cloud Translate or self-hosted service
   - Results are cached to avoid redundant API calls
   - Metadata is tracked (engine used, timing, cache hits)
4. **Downstream processing** uses translated English text
5. **Database storage** includes translation metadata in `ocr_result` JSONB field

---

## Setup Instructions

### 1. Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

**Required packages:**
- `google-cloud-translate==3.11.0` - Google Cloud Translation API client
- `langdetect==1.0.9` - Language detection library
- `tenacity==8.2.3` - Retry logic with exponential backoff
- `requests` - HTTP client for self-hosted translation service

### 2. Google Cloud Translation Setup

#### A. Create Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Note your **Project ID** (e.g., `datatrack-kmrl-production`)

#### B. Enable Translation API

```bash
gcloud services enable translate.googleapis.com --project=YOUR_PROJECT_ID
```

Or via Console:
1. Navigate to **APIs & Services > Library**
2. Search for "Cloud Translation API"
3. Click **Enable**

#### C. Create Service Account

```bash
# Create service account
gcloud iam service-accounts create datatrack-translator \
    --display-name="DataTrack Translation Service" \
    --project=YOUR_PROJECT_ID

# Grant Translation API permissions
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
    --member="serviceAccount:datatrack-translator@YOUR_PROJECT_ID.iam.gserviceaccount.com" \
    --role="roles/cloudtranslate.user"

# Create and download key
gcloud iam service-accounts keys create translation-service-account.json \
    --iam-account=datatrack-translator@YOUR_PROJECT_ID.iam.gserviceaccount.com
```

#### D. Configure Environment

Edit `backend/.env`:

```env
# Translation Configuration
TRANSLATE_ENGINE=google
GOOGLE_PROJECT_ID=your-project-id-here  # ← Replace with actual Project ID
GOOGLE_APPLICATION_CREDENTIALS=/path/to/translation-service-account.json
TRANSLATE_MAX_CHUNK_CHARS=3000
TRANSLATE_FALLBACK_ON_ERROR=true
```

**For Windows:**
```env
GOOGLE_APPLICATION_CREDENTIALS=D:\\SIH 2025\\KMRL Project\\translation-service-account.json
```

**For Linux/Mac:**
```env
GOOGLE_APPLICATION_CREDENTIALS=/app/credentials/translation-service-account.json
```

---

### 3. Self-Hosted Translation (Optional Fallback)

If you want to use a self-hosted translation service as backup:

#### Option A: Use LibreTranslate

```bash
docker run -d -p 5000:5000 libretranslate/libretranslate
```

#### Option B: Custom Translation Server

Create a simple Flask server:

```python
from flask import Flask, request, jsonify
from googletrans import Translator  # Free alternative

app = Flask(__name__)
translator = Translator()

@app.route('/translate', methods=['POST'])
def translate():
    data = request.json
    text = data.get('text')
    source = data.get('source', 'ml')
    target = data.get('target', 'en')

    result = translator.translate(text, src=source, dest=target)
    return jsonify({"translated_text": result.text})

if __name__ == '__main__':
    app.run(port=5000)
```

#### Configure in `.env`:

```env
TRANSLATE_ENGINE=self_hosted  # ← Change to use self-hosted by default
SELF_HOSTED_TRANSLATE_URL=http://localhost:5000/translate
TRANSLATE_FALLBACK_ON_ERROR=true  # Will try Google if self-hosted fails
```

---

## Configuration Options

| Variable | Default | Description |
|----------|---------|-------------|
| `TRANSLATE_ENGINE` | `google` | Translation provider: `google` or `self_hosted` |
| `GOOGLE_PROJECT_ID` | - | Your Google Cloud Project ID (required for Google) |
| `GOOGLE_APPLICATION_CREDENTIALS` | - | Path to service account JSON key |
| `SELF_HOSTED_TRANSLATE_URL` | `http://localhost:5000/translate` | Self-hosted translation endpoint |
| `TRANSLATE_MAX_CHUNK_CHARS` | `3000` | Maximum characters per translation chunk |
| `TRANSLATE_FALLBACK_ON_ERROR` | `true` | Automatically try alternate engine on failure |

---

## How It Works

### Language Detection

Uses `langdetect` library to identify text language:

- **Malayalam** (`ml`) → translates to English
- **English** (`en`) → skips translation
- **Unknown** → skips translation (text too short or ambiguous)
- **Other languages** → skips translation (only Malayalam is translated)

### Translation Logic

```python
# 1. Detect language
detected = detect_language_of_text(ocr_text)

# 2. Decide if translation needed
should_translate = (detected == "ml")

# 3. If Malayalam, chunk and translate
if should_translate:
    chunks = chunk_text(ocr_text, max_chars=3000)
    for chunk in chunks:
        translated = translate_chunk_with_cache(chunk, engine="google")

# 4. Return translated text + metadata
return translated_text, {
    "detected_lang": "ml",
    "should_translate": True,
    "total_time_ms": 1234,
    "chunks": [...],
    "engine_preference": "google"
}
```

### Caching Strategy

**In-Memory Cache** (current):
- Caches translated chunks to avoid redundant API calls
- Cache key: `translate:{engine}:{sha256(text)}`
- Persists for application lifetime only
- Lost on server restart

**Recommended for Production:**
```python
# Use Redis for persistent caching
import redis
cache = redis.Redis(host='localhost', port=6379, decode_responses=True)

# Set with TTL (e.g., 7 days)
cache.setex(f"translate:{key}", 604800, translated_text)
```

---

## Error Handling

### Fallback Mechanism

1. **Primary engine fails** → try fallback engine (if enabled)
2. **Both engines fail** → use original OCR text
3. **User is notified** via SSE progress updates

### Example Error Flow

```
Google Translate API down
  ↓
Try self-hosted service (if FALLBACK_ON_ERROR=true)
  ↓
If self-hosted also fails:
  - Log error
  - Emit SSE notification: "Translation failed"
  - Continue with original text
  - Store error in metadata
```

---

## Monitoring & Logging

### Log Messages

```python
# Success
INFO: 🌐 Translation meta: {'detected_lang': 'ml', 'total_time_ms': 1234}
INFO: Malayalam detected - will translate to English

# Skipped
INFO: English detected - skipping translation
WARNING: Unknown language - skipping translation (text may be too short)

# Errors
ERROR: Translation step failed, proceeding with OCR text: <error>
WARNING: Google API error - trying fallback
```

### SSE Progress Updates

Users see real-time updates:

```javascript
// Frontend receives:
{
  "stage": "translation",
  "message": "Detecting language and translating if needed",
  "progress": 30
}

{
  "stage": "translation_done",
  "message": "Translated ml → English (engine=google, 1234ms)",
  "progress": 35
}
```

---

## Database Schema

Translation metadata is stored in `documents.ocr_result`:

```sql
-- Example stored data
{
  "translation_meta": {
    "detected_lang": "ml",
    "should_translate": true,
    "total_time_ms": 1234,
    "engine_preference": "google",
    "chunks": [
      {
        "index": 0,
        "chars": 2891,
        "engine": "google",
        "time_ms": 876,
        "cache_hit": false
      }
    ]
  }
}
```

---

## Testing

### Run Unit Tests

```bash
cd backend
pytest tests/test_translation_service.py -v
```

### Manual Testing

```python
from src.services.translation_service import translate_ocr_blocks

# Test Malayalam text
blocks = [{"text": "ഇത് ഒരു മലയാളം പരീക്ഷണമാണ്"}]
result, meta = translate_ocr_blocks(blocks)

print(f"Detected: {meta['detected_lang']}")
print(f"Translated: {meta['should_translate']}")
print(f"Result: {result}")
```

### Test Document Upload

1. Upload a PDF with Malayalam text
2. Check SSE notifications in browser DevTools
3. Verify document shows English text in `extracted_text`
4. Check `ocr_result` JSONB for translation metadata

---

## Performance Optimization

### Current Implementation

- ✅ Chunking for large documents
- ✅ In-memory caching
- ✅ Retry with exponential backoff
- ✅ Async execution via `asyncio.to_thread()`
- ✅ Fallback engine support

### Recommended Improvements

1. **Parallel chunk translation**:
   ```python
   # Instead of sequential:
   for chunk in chunks:
       translate(chunk)

   # Use concurrent:
   results = await asyncio.gather(*[
       asyncio.to_thread(translate_chunk, chunk)
       for chunk in chunks
   ])
   ```

2. **Redis caching**:
   ```python
   # Persistent cache across restarts
   # Shared cache across multiple workers
   ```

3. **Batch translation API**:
   ```python
   # Google Cloud Translate supports batch requests
   client.translate_text(contents=[chunk1, chunk2, ...])
   ```

4. **Pre-translation detection**:
   ```python
   # Check cache before calling detection
   # Save API calls for repeated documents
   ```

---

## Cost Estimation

### Google Cloud Translation Pricing (as of 2024)

- **Standard Edition**: $20 per 1M characters
- **Advanced Edition**: $40 per 1M characters

### Example Costs

| Scenario | Monthly Volume | Estimated Cost |
|----------|----------------|----------------|
| Small deployment | 100K chars/month | $2/month |
| Medium deployment | 1M chars/month | $20/month |
| Large deployment | 10M chars/month | $200/month |

**Cost Optimization:**
- Use caching aggressively (reduces API calls by 70-90%)
- Only translate Malayalam (not all non-English text)
- Consider self-hosted for high volume

---

## Troubleshooting

### "Google API not available"

**Cause**: `google-cloud-translate` package not installed

**Fix**:
```bash
pip install google-cloud-translate==3.11.0
```

### "GOOGLE_PROJECT_ID not set"

**Cause**: Missing project ID in `.env`

**Fix**: Add to `.env`:
```env
GOOGLE_PROJECT_ID=your-actual-project-id
```

### "Could not load credentials"

**Cause**: `GOOGLE_APPLICATION_CREDENTIALS` path incorrect or file missing

**Fix**:
1. Verify file exists: `ls /path/to/translation-service-account.json`
2. Check path in `.env` uses absolute path
3. For Windows, use double backslashes: `D:\\path\\to\\file.json`

### "Text too short for reliable language detection"

**Cause**: OCR extracted very little text (< 20 characters)

**Fix**: This is a warning, not an error. Translation will be skipped for safety.

### Translation not happening for Malayalam text

**Debug steps**:
1. Check logs for language detection result
2. Verify `should_translate` in metadata
3. Confirm Google credentials are valid
4. Test translation service independently

---

## Production Deployment

### Docker Setup

```dockerfile
# Dockerfile
FROM python:3.11-slim

# Install dependencies
COPY requirements.txt .
RUN pip install -r requirements.txt

# Copy service account
COPY translation-service-account.json /app/credentials/
ENV GOOGLE_APPLICATION_CREDENTIALS=/app/credentials/translation-service-account.json

# Copy application
COPY . /app
WORKDIR /app

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Environment Variables

```yaml
# docker-compose.yml or Kubernetes ConfigMap
environment:
  - TRANSLATE_ENGINE=google
  - GOOGLE_PROJECT_ID=datatrack-production
  - GOOGLE_APPLICATION_CREDENTIALS=/app/credentials/translation-service-account.json
  - TRANSLATE_MAX_CHUNK_CHARS=3000
  - TRANSLATE_FALLBACK_ON_ERROR=true
```

### Security Best Practices

1. **Never commit service account keys** to version control
2. Use **secret management** (AWS Secrets Manager, Google Secret Manager, Kubernetes Secrets)
3. **Rotate credentials** regularly (every 90 days)
4. **Limit service account permissions** (only Translation API access)
5. **Monitor API usage** for anomalies

---

## Future Enhancements

- [ ] Support for more Indian languages (Hindi, Tamil, Telugu)
- [ ] Neural machine translation for better quality
- [ ] Custom translation models for domain-specific terms (metro/railway terminology)
- [ ] Translation quality scoring
- [ ] A/B testing between translation engines
- [ ] Real-time translation streaming for large documents

---

## Support

For issues or questions:
- Check logs: `backend/logs/app.log`
- Review SSE notifications in browser
- Test translation service independently
- Verify Google Cloud credentials and quota

**Common Issues**:
- API quota exceeded → increase quota or enable billing
- Authentication errors → regenerate service account key
- Slow translation → enable caching, reduce chunk size
- Wrong language detected → text may be too short or mixed languages
