# PHASE 1: FULL ANALYSIS - Database Synchronization Issues

**Date:** December 3, 2025
**Status:** Analysis Complete - Ready for Implementation

---

## 🔍 STEP 1: SCHEMA ANALYSIS

### **Documents Table Structure** (`001_full_schema_for_datatrack.sql`)

#### **Top-Level Columns That Must Be Populated:**

| Column | Type | Source | Currently Populated? |
|--------|------|--------|---------------------|
| `tenant_id` | uuid | User/Organization context | ❌ Never set |
| `filename` | text | File upload metadata | ✅ Set on create |
| `title` | text | Should copy from filename | ❌ **MISSING** |
| `description` | text | User-provided or auto-generated | ❌ Never set |
| `content_type` | text | File MIME type | ✅ Set on create |
| `file_size` | bigint | File size in bytes | ✅ Set on create |
| `s3_key` | text | S3 storage path | ✅ Set on upload |
| `created_by` | uuid | User ID | ✅ Set on create |
| `created_at` | timestamptz | Auto via DEFAULT now() | ✅ Trigger-managed |
| `updated_at` | timestamptz | Auto via trigger | ✅ Trigger-managed |
| `status` | text | Processing status enum | ✅ Updated |
| **`language`** | text | **From OCR detection** | ❌ **MISSING** |
| **`category`** | text | **From classification** | ⚠️ Partially set |
| **`subcategory`** | text | **From classification** | ❌ **MISSING** |
| **`priority`** | integer | **From priority scoring** | ❌ **MISSING** |
| **`confidence`** | numeric | **From classification** | ❌ **MISSING** |
| `extracted_text` | text | Full text after OCR+translation | ✅ Set |
| `ocr_result` | jsonb | Raw OCR output | ✅ Set |
| `classification_result` | jsonb | Classification details | ✅ Set |
| `extraction_result` | jsonb | Entities extracted | ✅ Set |
| `priority_result` | jsonb | Priority calculation | ✅ Set |
| `summary_result` | jsonb | Summary generation | ✅ Set |
| `error_message` | text | Processing errors | ✅ Set on failure |
| **`summary`** | text | **Executive summary** | ❌ **MISSING** |
| `metadata` | jsonb | General metadata | ✅ Set |
| `current_version_id` | uuid | Latest document version | ✅ Trigger-managed |

**Summary:** 8 critical columns are empty despite data being available in JSONB fields.

---

### **JSONB → Top-Level Column Mapping**

#### **1. OCR Result → Language**
```json
{
  "ocr_result": {
    "original_text": "...",
    "translated_text": "...",
    "translation_meta": {
      "detected_lang": "ml"  ← Should populate: language = 'ml'
    }
  }
}
```
**Expected:** `language` column = `translation_meta.detected_lang`

---

#### **2. Classification Result → Category, Subcategory, Confidence**
```json
{
  "classification_result": {
    "category": "ENGINEERING",      ← Should populate: category
    "subcategory": "Track Maintenance",  ← Should populate: subcategory
    "confidence": 0.95,              ← Should populate: confidence
    "reasoning": "...",
    "keywords_found": [...]
  }
}
```
**Expected:**
- `category` column = `classification_result.category`
- `subcategory` column = `classification_result.subcategory`
- `confidence` column = `classification_result.confidence`

---

#### **3. Priority Result → Priority**
```json
{
  "priority_result": {
    "priority_score": 8,  ← Should populate: priority = 8
    "priority_level": "HIGH",
    "urgency_factors": [...],
    "reasoning": "..."
  }
}
```
**Expected:** `priority` column = `priority_result.priority_score`

---

#### **4. Summary Result → Summary**
```json
{
  "summary_result": {
    "executive_summary": "Track maintenance report...",  ← Should populate: summary
    "key_points": [...],
    "action_items": [...]
  }
}
```
**Expected:** `summary` column = `summary_result.executive_summary`

---

#### **5. Extraction Result → Entities Table**
```json
{
  "extraction_result": {
    "entities": [  ← Should save to entities table
      {
        "type": "PERSON",
        "value": "R. SHAJI",
        "confidence": 0.95,
        "context": "Report by R. SHAJI"
      },
      {
        "type": "DATE",
        "value": "14/09/2024",
        "confidence": 0.98
      }
    ],
    "summary": "...",
    "key_information": {...}
  }
}
```
**Expected:** Each entity should create a row in `public.entities` table

---

### **Timestamp Handling**

**Trigger:** `trg_documents_updated_at`
```sql
CREATE TRIGGER trg_documents_updated_at
BEFORE UPDATE ON public.documents
FOR EACH ROW
EXECUTE FUNCTION public.update_modified_column();
```

**Function:**
```sql
CREATE OR REPLACE FUNCTION public.update_modified_column()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$;
```

**Analysis:** ✅ Timestamps should auto-update. If not working, check:
- Trigger is enabled: `SELECT * FROM pg_trigger WHERE tgname = 'trg_documents_updated_at';`
- Timezone setting: `SHOW timezone;` (should be UTC)

---

### **Foreign Key Relationships**

```sql
-- Documents → Document Versions (1:N)
document_versions.document_id → documents.id (CASCADE DELETE)

-- Documents → Entities (1:N)
entities.document_id → documents.id (CASCADE DELETE)

-- Documents → Embeddings (1:N)
embeddings.document_id → documents.id (CASCADE DELETE)
```

**Current Pointer:**
```sql
documents.current_version_id → document_versions.id
```

**Trigger:** `trg_set_current_version` auto-updates `current_version_id` when new version inserted.

---

## 🔍 STEP 2: SERVICE LAYER ANALYSIS

### **File:** `backend/src/services/document_service.py`

### **2.1 `create_document()` Analysis (Lines 129-199)**

**Current Code:**
```python
insert_data = {
    "id": document_id,
    "filename": filename,  # ✅ Set
    # ❌ MISSING: "title": filename
    "content_type": content_type,
    "file_size": file_size,
    "status": DocumentStatus.UPLOADING.value,
    "category": category.value if category else None,
    "created_by": created_by,
    "metadata": metadata or {}
}
```

**Issue:** `title` column not populated despite `filename` being available.

**Fix Required:**
```python
"title": filename  # ✅ ADD THIS LINE
```

---

### **2.2 `update_processing_results()` Analysis (Lines 338-427)**

**Current Code:**
```python
async def update_processing_results(
    self,
    document_id: str,
    ocr_result: Optional[Dict[str, Any]] = None,
    classification_result: Optional[Dict[str, Any]] = None,
    extraction_result: Optional[Dict[str, Any]] = None,
    priority_result: Optional[Dict[str, Any]] = None,
    summary_result: Optional[Dict[str, Any]] = None,
    extracted_text: Optional[str] = None,
    status: Optional[DocumentStatus] = None,
    error_message: Optional[str] = None
) -> bool:
    try:
        update_data = {
            "updated_at": datetime.utcnow().isoformat()
        }

        if ocr_result:
            update_data["ocr_result"] = _to_plain(ocr_result)  # ✅ JSONB saved
            # ❌ MISSING: Extract language from translation_meta.detected_lang

        if classification_result:
            update_data["classification_result"] = _to_plain(classification_result)  # ✅ JSONB saved
            classification_plain = _to_plain(classification_result)
            if isinstance(classification_plain, dict) and "category" in classification_plain:
                update_data["category"] = classification_plain["category"]  # ✅ Category saved
            # ❌ MISSING: subcategory extraction
            # ❌ MISSING: confidence extraction

        if extraction_result:
            update_data["extraction_result"] = _to_plain(extraction_result)  # ✅ JSONB saved
            # ❌ MISSING: entities table persistence

        if priority_result:
            update_data["priority_result"] = _to_plain(priority_result)  # ✅ JSONB saved
            # ❌ MISSING: priority column extraction

        if summary_result:
            update_data["summary_result"] = _to_plain(summary_result)  # ✅ JSONB saved
            # ❌ MISSING: summary column extraction

        # ... rest of code
```

**Issues Found:**

1. **Language Not Extracted:** OCR result has `translation_meta.detected_lang` but `language` column not populated
2. **Subcategory Not Extracted:** Classification has `subcategory` but column not populated
3. **Confidence Not Extracted:** Classification has `confidence` but column not populated
4. **Priority Not Extracted:** Priority result has `priority_score` but `priority` column not populated
5. **Summary Not Extracted:** Summary result has `executive_summary` but `summary` column not populated
6. **Entities Not Saved:** `save_entities()` never called even when entities exist

---

### **2.3 `_to_plain()` Usage Analysis**

**Current Implementation:**
```python
def _to_plain(obj):
    """Convert Pydantic models to JSON-serializable primitives."""
    try:
        if obj is None:
            return None
        if hasattr(obj, "model_dump"):
            return obj.model_dump()
        if hasattr(obj, "dict"):
            return obj.dict()
        return obj
    except Exception as e:
        logger.warning(f"Failed to serialize: {e}")
        return str(obj)
```

**Analysis:** ✅ Correctly applied to all JSONB writes. No issues here.

---

### **2.4 `save_entities()` Call Analysis**

**Current State:** ❌ **NEVER CALLED** from `update_processing_results()`

**Function Exists:** Lines 674-722
```python
async def save_entities(
    self,
    document_id: str,
    entities: List[Dict[str, Any]]
) -> bool:
    # ... implementation exists and works
```

**Root Cause:** Missing invocation in `update_processing_results()`.

---

## 🔍 STEP 3: PROCESSING PIPELINE ANALYSIS

### **File:** `backend/src/services/document_processor.py`

### **Pipeline Flow:**

```
1. OCR (perform_ocr)
   ↓
2. Translation (translate_ocr_blocks)
   ↓
3. Classification (perform_classification)
   ↓
4. Entity Extraction (perform_entity_extraction)
   ↓
5. Priority Scoring (calculate_priority)
   ↓
6. Summarization (generate_summary)
   ↓
7. update_processing_results()  ← Critical point
```

### **Actual Call to `update_processing_results()` (Lines 165-175):**

```python
# Prepare OCR result with translation metadata
ocr_result_data = {
    "original_text": original_text,
    "translated_text": translated_text if translated_text else None,
    "translation_meta": translate_meta  # ✅ Contains detected_lang
}

await doc_service.update_processing_results(
    document_id=document_id,
    status=DocumentStatus.COMPLETED,
    extracted_text=text_for_downstream,  # ✅ Saved
    ocr_result=ocr_result_data,  # ✅ JSONB saved (contains language)
    classification_result=classification_result,  # ✅ JSONB saved (contains subcategory, confidence)
    extraction_result=extraction_result,  # ✅ JSONB saved (contains entities)
    priority_result=priority_result,  # ✅ JSONB saved (contains priority_score)
    summary_result=summary_result  # ✅ JSONB saved (contains executive_summary)
)
```

**Analysis:**
- ✅ All JSONB data properly passed to `update_processing_results()`
- ✅ Correct structure with nested values
- ❌ But `update_processing_results()` doesn't extract these nested values to top-level columns
- ❌ Entities never extracted and saved to `entities` table

---

### **Error Handling:**

```python
except ProcessingError as e:
    # Structured error with stage information
    error_message = f"{e.stage}: {e.message}"
    await doc_service.update_processing_results(
        document_id=document_id,
        status=DocumentStatus.FAILED,
        error_message=error_message  # ✅ Error properly saved
    )
```

**Analysis:** ✅ Error messages properly propagated to database.

---

## 🔍 STEP 4: DATA FLOW MAPPING

### **CURRENT (BROKEN) DATA FLOW:**

```
┌─────────────────┐
│  OCR Pipeline   │
└────────┬────────┘
         │
         ▼
   ocr_result JSONB:
   {
     "translation_meta": {
       "detected_lang": "ml"  ← Available but NOT extracted
     }
   }
         │
         ▼
   ❌ language column = NULL
```

```
┌─────────────────────┐
│ Classification      │
└──────────┬──────────┘
           │
           ▼
   classification_result JSONB:
   {
     "category": "ENGINEERING",    ← Extracted ✅
     "subcategory": "Track Maint", ← NOT extracted ❌
     "confidence": 0.95            ← NOT extracted ❌
   }
           │
           ▼
   ✅ category = "ENGINEERING"
   ❌ subcategory = NULL
   ❌ confidence = NULL
```

```
┌─────────────────────┐
│ Entity Extraction   │
└──────────┬──────────┘
           │
           ▼
   extraction_result JSONB:
   {
     "entities": [
       {"type": "PERSON", "value": "R. SHAJI"},
       {"type": "DATE", "value": "14/09/2024"}
     ]
   }
           │
           ▼
   ❌ entities table = EMPTY
   ❌ save_entities() never called
```

```
┌─────────────────────┐
│ Priority Scoring    │
└──────────┬──────────┘
           │
           ▼
   priority_result JSONB:
   {
     "priority_score": 8  ← Available but NOT extracted
   }
           │
           ▼
   ❌ priority column = NULL
```

```
┌─────────────────────┐
│ Summarization       │
└──────────┬──────────┘
           │
           ▼
   summary_result JSONB:
   {
     "executive_summary": "Track maintenance..."  ← Available but NOT extracted
   }
           │
           ▼
   ❌ summary column = NULL
```

```
┌─────────────────────┐
│ Document Creation   │
└──────────┬──────────┘
           │
           ▼
   filename = "report.pdf"  ← Available
           │
           ▼
   ❌ title column = NULL
```

---

### **EXPECTED (CORRECT) DATA FLOW:**

```
┌─────────────────┐
│  OCR Pipeline   │
└────────┬────────┘
         │
         ▼
   ocr_result JSONB:
   {
     "translation_meta": {
       "detected_lang": "ml"
     }
   }
         │
         ├─── ✅ Saved to JSONB
         └─── ✅ Extract language = "ml"
```

```
┌─────────────────────┐
│ Classification      │
└──────────┬──────────┘
           │
           ▼
   classification_result JSONB:
   {
     "category": "ENGINEERING",
     "subcategory": "Track Maint",
     "confidence": 0.95
   }
           │
           ├─── ✅ Saved to JSONB
           ├─── ✅ Extract category
           ├─── ✅ Extract subcategory
           └─── ✅ Extract confidence
```

```
┌─────────────────────┐
│ Entity Extraction   │
└──────────┬──────────┘
           │
           ▼
   extraction_result JSONB:
   {
     "entities": [...]
   }
           │
           ├─── ✅ Saved to JSONB
           └─── ✅ Call save_entities()
                      │
                      ▼
                INSERT INTO entities (
                  document_id,
                  entity_type,
                  entity_value,
                  confidence,
                  ...
                )
```

```
┌─────────────────────┐
│ Priority Scoring    │
└──────────┬──────────┘
           │
           ▼
   priority_result JSONB:
   {
     "priority_score": 8
   }
           │
           ├─── ✅ Saved to JSONB
           └─── ✅ Extract priority = 8
```

```
┌─────────────────────┐
│ Summarization       │
└──────────┬──────────┘
           │
           ▼
   summary_result JSONB:
   {
     "executive_summary": "..."
   }
           │
           ├─── ✅ Saved to JSONB
           └─── ✅ Extract summary
```

```
┌─────────────────────┐
│ Document Creation   │
└──────────┬──────────┘
           │
           ▼
   filename = "report.pdf"
           │
           ├─── ✅ Save filename
           └─── ✅ Copy to title
```

---

## **ANALYSIS COMPLETE**

### **Ready for PHASE 2: ROOT CAUSE IDENTIFICATION**

All issues documented. Proceeding to root cause summary...
