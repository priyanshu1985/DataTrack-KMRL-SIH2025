# Translation Service Integration - Complete Guide

## Overview

The translation service has been fully integrated into the DataTrack document processing pipeline. It automatically detects Malayalam (and other languages) in OCR-extracted text and translates it to English before passing it to downstream services (classification, extraction, summarization).

## Changes Made

### 1. Backend Integration (`document_processor.py`)

#### New Processing Flow
```
Document Upload
    ↓
OCR Extraction (Google Vision API)
    ↓
Language Detection (langdetect) ← NEW STEP
    ↓
Translation (Malayalam → English) ← NEW STEP
    ↓
Classification (using translated text)
    ↓
Entity Extraction (using translated text)
    ↓
Priority Scoring (using translated text)
    ↓
Summarization (using translated text)
    ↓
Save Results (both original & translated text stored)
```

#### Key Changes

**1. Added Translation Import**
```python
from ..services.translation_service import translate_ocr_blocks
```

**2. Updated Pipeline Steps**
- Step 1: OCR (20% progress)
- Step 2: **Translation (30-35% progress)** ← NEW
- Step 3: Classification (40% progress)
- Step 4: Entity Extraction (60% progress)
- Step 5: Priority Assessment (80% progress)
- Step 6: Summarization (90% progress)
- Step 7: Save Results (95% progress)

**3. Translation Logic**
```python
# After OCR extraction
original_text = extracted_text  # Keep original
translate_meta = None
translated_text = None

# Translate if Malayalam detected
blocks = [{"text": extracted_text}]
translated_text, translate_meta = await asyncio.to_thread(translate_ocr_blocks, blocks)

# Use translated text for downstream processing
if translate_meta.get("should_translate", False):
    text_for_downstream = translated_text
else:
    text_for_downstream = extracted_text
```

**4. Data Storage**
```python
ocr_result_data = {
    "original_text": original_text,        # Original OCR text
    "translated_text": translated_text,    # Translated English text
    "translation_meta": translate_meta     # Metadata (language, time, engine)
}

# Store both original and translated
await doc_service.update_processing_results(
    extracted_text=text_for_downstream,  # For search/display
    ocr_result=ocr_result_data          # For audit/reference
)
```

**5. User Notifications (SSE)**

Users receive real-time progress updates:

- **Translation Starting:**
  ```
  Progress: 30%
  Stage: "translation"
  Message: "Detecting language and translating if needed"
  ```

- **Translation Completed:**
  ```
  Progress: 35%
  Stage: "translation_done"
  Message: "Translated ml → English (engine=google, 1234ms)"
  ```

- **Translation Skipped:**
  ```
  Progress: 35%
  Stage: "translation_skipped"
  Message: "Translation skipped - detected language: en"
  ```

- **Translation Error:**
  ```
  Progress: 35%
  Stage: "translation_error"
  Message: "Translation failed: <error>. Using original text."
  ```

---

### 2. Frontend Integration (`upload-service.ts` & `page.tsx`)

#### Updated Data Structures

**UploadedFile Interface**
```typescript
interface UploadedFile {
  ocrResults?: {
    extractedText: string;          // Original OCR text
    translatedText?: string;        // NEW: Translated English text
    wasTranslated?: boolean;        // NEW: Translation flag
    detectedLanguage?: string;      // NEW: Detected language code
    // ... other fields
  };
}
```

#### UI Changes

**Before:**
```
┌─────────────────────────────────┐
│ Extracted Text                  │
│ ┌─────────────────────────────┐ │
│ │ [OCR Text]                  │ │
│ └─────────────────────────────┘ │
└─────────────────────────────────┘
```

**After:**
```
┌─────────────────────────────────────────────────┐
│ 🌐 Translation Applied                          │
│ Original language: ML → Translated to English   │
├─────────────────────────────────────────────────┤
│ ORIGINAL OCR TEXT                    [Copy]     │
│ ┌─────────────────────────────────────────────┐ │
│ │ ഇത് ഒരു മലയാളം ഡോക്യുമെന്റ് ആണ്         │ │
│ └─────────────────────────────────────────────┘ │
│ 156 characters • 8 words                        │
├─────────────────────────────────────────────────┤
│ 🌐 TRANSLATED TEXT (English)         [Copy]     │
│ ┌─────────────────────────────────────────────┐ │
│ │ This is a Malayalam document              │ │
│ └─────────────────────────────────────────────┘ │
│ 29 characters • 5 words                         │
└─────────────────────────────────────────────────┘
```

**New Features:**

1. **Translation Status Banner**
   - Shows when translation occurred
   - Displays detected language
   - Visual indicator (blue background)

2. **Dual Text Display**
   - Original OCR text (always shown)
   - Translated text (shown only if translation occurred)
   - Separate copy buttons for each

3. **Visual Distinction**
   - Original text: Standard background
   - Translated text: Green-tinted background
   - Language icon (🌐) for translated section

4. **Character & Word Counts**
   - Both texts show separate statistics

---

## Usage Examples

### Example 1: Malayalam Document

**Input Document:** Malayalam safety report

**Processing:**
```
1. OCR extracts: "കൊച്ചി മെട്രോയിൽ സുരക്ഷാ പ്രശ്നം..."
2. Language detected: "ml" (Malayalam)
3. Translation: "Safety issue at Kochi Metro..."
4. Classification: Uses English text
5. Extraction: Uses English text
```

**Database Storage:**
```json
{
  "extracted_text": "Safety issue at Kochi Metro...",
  "ocr_result": {
    "original_text": "കൊച്ചി മെട്രോയിൽ സുരക്ഷാ പ്രശ്നം...",
    "translated_text": "Safety issue at Kochi Metro...",
    "translation_meta": {
      "detected_lang": "ml",
      "should_translate": true,
      "total_time_ms": 1234,
      "engine_preference": "google"
    }
  }
}
```

**Frontend Display:**
```
┌────────────────────────────────────┐
│ 🌐 Translation Applied             │
│ ML → English                       │
├────────────────────────────────────┤
│ ORIGINAL: കൊച്ചി മെട്രോയിൽ...    │
│ TRANSLATED: Safety issue at...    │
└────────────────────────────────────┘
```

---

### Example 2: English Document

**Input Document:** English invoice

**Processing:**
```
1. OCR extracts: "Invoice #INV-2024-001..."
2. Language detected: "en" (English)
3. Translation: SKIPPED
4. Classification: Uses original text
5. Extraction: Uses original text
```

**Database Storage:**
```json
{
  "extracted_text": "Invoice #INV-2024-001...",
  "ocr_result": {
    "original_text": "Invoice #INV-2024-001...",
    "translated_text": null,
    "translation_meta": {
      "detected_lang": "en",
      "should_translate": false
    }
  }
}
```

**Frontend Display:**
```
┌────────────────────────────────────┐
│ EXTRACTED TEXT                     │
│ Invoice #INV-2024-001...          │
└────────────────────────────────────┘
(No translation banner shown)
```

---

### Example 3: Mixed Language Document

**Input Document:** Invoice with English + Malayalam

**Processing:**
```
1. OCR extracts: "Invoice / ഇൻവോയ്സ് #001..."
2. Language detected: "ml" (majority Malayalam)
3. Translation: "Invoice / Invoice #001..."
4. Classification: Uses translated text
```

---

## Testing the Integration

### 1. Backend Test

```bash
cd backend

# Test language detection
python -c "
from src.services.translation_service import detect_language_of_text
print(detect_language_of_text('കൊച്ചി മെട്രോ'))  # Should print 'ml'
print(detect_language_of_text('Kochi Metro'))   # Should print 'en'
"

# Test translation
python -c "
from src.services.translation_service import translate_ocr_blocks
blocks = [{'text': 'ഇത് ഒരു ടെസ്റ്റ് ആണ്'}]
result, meta = translate_ocr_blocks(blocks)
print(f'Translated: {result}')
print(f'Metadata: {meta}')
"
```

### 2. Frontend Test

1. **Upload Malayalam PDF:**
   - Go to `/upload` page
   - Upload a Malayalam document
   - Watch SSE notifications for translation progress
   - Check "Text" tab for both original and translated text

2. **Upload English PDF:**
   - Upload an English document
   - Verify translation is skipped
   - Only one text box should appear

3. **Check Browser Console:**
   ```javascript
   // Should see translation metadata
   console.log(uploadedFile.ocrResults.wasTranslated);
   console.log(uploadedFile.ocrResults.detectedLanguage);
   console.log(uploadedFile.ocrResults.translatedText);
   ```

---

## Configuration

### Required Environment Variables

```env
# Translation Engine
TRANSLATE_ENGINE=google  # or "self_hosted"

# Google Cloud Translation (if using google)
GOOGLE_PROJECT_ID=your-project-id
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json

# Self-hosted (optional fallback)
SELF_HOSTED_TRANSLATE_URL=http://localhost:5000/translate

# Settings
TRANSLATE_MAX_CHUNK_CHARS=3000
TRANSLATE_FALLBACK_ON_ERROR=true
```

### Dependencies Installed

```txt
# Backend
google-cloud-translate==3.11.0
langdetect>=1.0.9
```

---

## Error Handling

### Scenario 1: Translation API Down

```
1. Primary Google API fails
2. Try fallback engine (if enabled)
3. If both fail: use original text
4. Notify user via SSE
5. Continue processing with original text
6. Store error in metadata
```

### Scenario 2: Language Detection Fails

```
1. Text too short or ambiguous
2. Returns "unknown"
3. Translation skipped (safe default)
4. Uses original text
5. Metadata records detection failure
```

### Scenario 3: Invalid Translation Result

```
1. Translation returns empty/null
2. Fallback to original text
3. Log error
4. Continue pipeline
5. Mark as translation_error in metadata
```

---

## Performance Impact

### Processing Time

**Without Translation:**
```
OCR: 2-3s
Classification: 1-2s
Extraction: 1-2s
Total: ~5-7s
```

**With Translation (Malayalam):**
```
OCR: 2-3s
Translation: 1-2s  ← NEW
Classification: 1-2s
Extraction: 1-2s
Total: ~6-9s
```

**Optimization Strategies:**

1. **Caching:** Repeated documents skip translation
2. **Chunking:** Large documents split efficiently
3. **Async:** Non-blocking translation execution
4. **Fallback:** Self-hosted for high volume

---

## Database Schema Impact

### documents Table

**New/Updated Columns:**

```sql
-- extracted_text now stores translated text (if translation occurred)
extracted_text TEXT

-- ocr_result now contains both texts + metadata
ocr_result JSONB

-- Example ocr_result structure:
{
  "original_text": "കൊച്ചി മെട്രോ...",
  "translated_text": "Kochi Metro...",
  "translation_meta": {
    "detected_lang": "ml",
    "should_translate": true,
    "total_time_ms": 1234,
    "engine_preference": "google",
    "chunks": [...]
  }
}
```

### Query Examples

```sql
-- Find all Malayalam documents
SELECT id, filename
FROM documents
WHERE ocr_result->>'translation_meta'->>'detected_lang' = 'ml';

-- Find documents that were translated
SELECT id, filename,
       ocr_result->'translation_meta'->>'detected_lang' as lang
FROM documents
WHERE ocr_result->'translation_meta'->>'should_translate' = 'true';

-- Get translation performance stats
SELECT
  AVG((ocr_result->'translation_meta'->>'total_time_ms')::int) as avg_time,
  COUNT(*) as total_translations
FROM documents
WHERE ocr_result->'translation_meta'->>'should_translate' = 'true';
```

---

## Troubleshooting

### Issue: "langdetect module not found"

**Solution:**
```bash
pip install langdetect>=1.0.9
```

### Issue: "Google translation failed"

**Check:**
1. `GOOGLE_PROJECT_ID` is set
2. `GOOGLE_APPLICATION_CREDENTIALS` points to valid JSON
3. Translation API is enabled in Google Cloud
4. Service account has `roles/cloudtranslate.user`

### Issue: Translation not showing in frontend

**Debug:**
1. Check browser console for `ocrResults.wasTranslated`
2. Verify backend response includes `ocr_result.translation_meta`
3. Check SSE notifications for translation stage
4. Inspect network tab for upload response

### Issue: Wrong language detected

**Causes:**
- Text too short (< 20 chars)
- Mixed language content
- Poor OCR quality

**Solutions:**
- Improve OCR quality settings
- Use language hints in OCR
- Manual language override option

---

## Future Enhancements

### Phase 2 (Planned)

- [ ] Support additional Indian languages (Hindi, Tamil, Telugu)
- [ ] Manual language selection override
- [ ] Translation confidence scoring
- [ ] Parallel chunk translation (faster)
- [ ] Custom terminology dictionary
- [ ] Translation quality feedback loop

### Phase 3 (Proposed)

- [ ] Real-time translation streaming
- [ ] Multi-language document support
- [ ] Translation history/versioning
- [ ] A/B testing different engines
- [ ] Neural MT for domain-specific terms

---

## Support

For issues or questions:
- Review logs: `backend/logs/app.log`
- Check SSE notifications in browser DevTools
- Test translation service independently
- Verify Google Cloud credentials

**Common Issues:**
- API quota exceeded → increase quota
- Slow translation → enable caching
- Wrong detection → text too short or mixed languages
