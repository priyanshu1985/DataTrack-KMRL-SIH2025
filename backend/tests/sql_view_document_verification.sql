-- SQL Verification Queries for View Document Page Fixes
-- Run these queries to verify data integrity and completeness

-- ==============================================
-- 1. VERIFY DOCUMENT FIELDS POPULATED
-- ==============================================

-- Check that processed documents have all extracted fields populated
SELECT
    id,
    filename,
    title,                 -- ✅ Should not be NULL for processed docs
    language,              -- ✅ Should not be NULL after OCR
    category,
    subcategory,           -- ✅ Should not be NULL after classification
    priority,              -- ✅ Should be 1-10 after scoring
    confidence,            -- ✅ Should be 0.0-1.0 after classification
    summary,               -- ✅ Should not be NULL after summarization
    current_version_id,    -- ✅ Should reference version after processing
    status,
    created_at,
    updated_at
FROM public.documents
WHERE status = 'COMPLETED'
ORDER BY created_at DESC
LIMIT 10;

-- ==============================================
-- 2. CHECK FOR MISSING EXTRACTED FIELDS
-- ==============================================

-- Find completed documents missing critical extracted fields
SELECT
    id,
    filename,
    CASE WHEN title IS NULL THEN '❌ Missing title' ELSE '✅ Has title' END as title_status,
    CASE WHEN language IS NULL THEN '❌ Missing language' ELSE '✅ Has language' END as language_status,
    CASE WHEN subcategory IS NULL THEN '⚠️ Missing subcategory' ELSE '✅ Has subcategory' END as subcategory_status,
    CASE WHEN priority IS NULL THEN '❌ Missing priority' ELSE '✅ Has priority' END as priority_status,
    CASE WHEN confidence IS NULL THEN '❌ Missing confidence' ELSE '✅ Has confidence' END as confidence_status,
    CASE WHEN summary IS NULL THEN '❌ Missing summary' ELSE '✅ Has summary' END as summary_status
FROM public.documents
WHERE status = 'COMPLETED'
AND (
    title IS NULL OR
    language IS NULL OR
    priority IS NULL OR
    confidence IS NULL OR
    summary IS NULL
)
ORDER BY created_at DESC;

-- ==============================================
-- 3. VERIFY ENTITIES TABLE POPULATION
-- ==============================================

-- Check entities exist for processed documents
SELECT
    d.id as document_id,
    d.filename,
    d.status,
    COUNT(e.id) as entity_count,
    CASE
        WHEN COUNT(e.id) = 0 THEN '⚠️ No entities'
        WHEN COUNT(e.id) < 3 THEN '✅ Few entities'
        ELSE '✅ Many entities'
    END as entity_status
FROM public.documents d
LEFT JOIN public.entities e ON e.document_id = d.id
WHERE d.status = 'COMPLETED'
GROUP BY d.id, d.filename, d.status
ORDER BY d.created_at DESC
LIMIT 20;

-- ==============================================
-- 4. DETAILED ENTITY INSPECTION
-- ==============================================

-- View sample entities for a specific document
-- Replace {document_id} with actual UUID
SELECT
    id,
    entity_type,
    entity_value,
    value_normalized,
    confidence,
    span,
    created_at
FROM public.entities
WHERE document_id = '{document_id}'
ORDER BY confidence DESC, entity_type;

-- ==============================================
-- 5. VERIFY JSONB PROCESSING RESULTS
-- ==============================================

-- Check that JSONB columns contain expected data
SELECT
    id,
    filename,
    CASE
        WHEN ocr_result IS NOT NULL AND ocr_result::text != '{}'::text
        THEN '✅ Has OCR result'
        ELSE '❌ Missing OCR'
    END as ocr_status,
    CASE
        WHEN classification_result IS NOT NULL AND classification_result::text != '{}'::text
        THEN '✅ Has classification'
        ELSE '❌ Missing classification'
    END as classification_status,
    CASE
        WHEN extraction_result IS NOT NULL AND extraction_result::text != '{}'::text
        THEN '✅ Has extraction'
        ELSE '❌ Missing extraction'
    END as extraction_status,
    CASE
        WHEN priority_result IS NOT NULL AND priority_result::text != '{}'::text
        THEN '✅ Has priority result'
        ELSE '❌ Missing priority result'
    END as priority_status,
    CASE
        WHEN summary_result IS NOT NULL AND summary_result::text != '{}'::text
        THEN '✅ Has summary result'
        ELSE '❌ Missing summary result'
    END as summary_status
FROM public.documents
WHERE status = 'COMPLETED'
ORDER BY created_at DESC
LIMIT 10;

-- ==============================================
-- 6. EXTRACT JSONB FIELD VALUES
-- ==============================================

-- View classification result details
SELECT
    id,
    filename,
    category,  -- Top-level extracted field
    subcategory,  -- Top-level extracted field
    confidence,  -- Top-level extracted field
    classification_result->>'category' as jsonb_category,
    classification_result->>'subcategory' as jsonb_subcategory,
    (classification_result->>'confidence')::numeric as jsonb_confidence,
    classification_result->>'language' as jsonb_language,
    classification_result->>'reasoning' as reasoning
FROM public.documents
WHERE classification_result IS NOT NULL
AND status = 'COMPLETED'
ORDER BY created_at DESC
LIMIT 5;

-- View priority result details
SELECT
    id,
    filename,
    priority,  -- Top-level extracted field
    priority_result->>'priority' as jsonb_priority_level,
    (priority_result->>'priority_score')::integer as jsonb_priority_score,
    priority_result->>'reasoning' as priority_reasoning
FROM public.documents
WHERE priority_result IS NOT NULL
AND status = 'COMPLETED'
ORDER BY priority DESC
LIMIT 10;

-- View summary result details
SELECT
    id,
    filename,
    summary,  -- Top-level extracted field (should match executive_summary)
    summary_result->>'executive_summary' as jsonb_executive_summary,
    summary_result->>'summary' as jsonb_summary,
    jsonb_array_length((summary_result->'key_points')::jsonb) as key_points_count
FROM public.documents
WHERE summary_result IS NOT NULL
AND status = 'COMPLETED'
ORDER BY created_at DESC
LIMIT 5;

-- ==============================================
-- 7. CHECK DOCUMENT VERSIONS
-- ==============================================

-- Verify document versions are being created
SELECT
    d.id as document_id,
    d.filename,
    d.current_version_id,
    COUNT(v.id) as version_count,
    MAX(v.uploaded_at) as latest_version_date
FROM public.documents d
LEFT JOIN public.document_versions v ON v.document_id = d.id
WHERE d.status = 'COMPLETED'
GROUP BY d.id, d.filename, d.current_version_id
HAVING COUNT(v.id) > 0
ORDER BY d.created_at DESC
LIMIT 20;

-- View version history for a specific document
SELECT
    id,
    storage_path,
    s3_key,
    mime_type,
    size_bytes,
    uploaded_at,
    uploader_id
FROM public.document_versions
WHERE document_id = '{document_id}'
ORDER BY uploaded_at DESC;

-- ==============================================
-- 8. DATA QUALITY CHECKS
-- ==============================================

-- Check for invalid priority values (should be 1-10)
SELECT id, filename, priority
FROM public.documents
WHERE priority IS NOT NULL
AND (priority < 1 OR priority > 10)
ORDER BY created_at DESC;

-- Check for invalid confidence values (should be 0.0-1.0)
SELECT id, filename, confidence
FROM public.documents
WHERE confidence IS NOT NULL
AND (confidence < 0.0 OR confidence > 1.0)
ORDER BY created_at DESC;

-- Check for documents with status=COMPLETED but missing processing results
SELECT
    id,
    filename,
    status,
    created_at,
    updated_at
FROM public.documents
WHERE status = 'COMPLETED'
AND (
    extracted_text IS NULL OR
    classification_result IS NULL OR
    extraction_result IS NULL OR
    priority_result IS NULL OR
    summary_result IS NULL
)
ORDER BY created_at DESC;

-- ==============================================
-- 9. TITLE EXTRACTION VERIFICATION
-- ==============================================

-- Compare filenames to extracted titles
SELECT
    id,
    filename,
    title,
    CASE
        WHEN title IS NULL THEN '❌ No title extracted'
        WHEN title = filename THEN '⚠️ Title same as filename (not cleaned)'
        WHEN title != filename THEN '✅ Title cleaned from filename'
        ELSE '❓ Unknown'
    END as title_extraction_status
FROM public.documents
WHERE status = 'COMPLETED'
ORDER BY created_at DESC
LIMIT 20;

-- ==============================================
-- 10. COMPLETE DOCUMENT VIEW (API RESPONSE SIMULATION)
-- ==============================================

-- Simulate what API returns for View Document page
SELECT
    d.id,
    d.filename,
    d.title,
    d.content_type,
    d.file_size,
    d.s3_key,
    d.status,
    d.category,
    d.subcategory,
    d.created_by,
    d.created_at,
    d.updated_at,
    d.language,
    d.priority,
    d.confidence,
    d.summary,
    d.current_version_id,
    d.extracted_text,
    d.classification_result,
    d.extraction_result,
    d.priority_result,
    d.summary_result,
    d.metadata,
    d.error_message,
    COUNT(e.id) as entity_count,
    COUNT(v.id) as version_count
FROM public.documents d
LEFT JOIN public.entities e ON e.document_id = d.id
LEFT JOIN public.document_versions v ON v.document_id = d.id
WHERE d.id = '{document_id}'
GROUP BY d.id;

-- ==============================================
-- USAGE INSTRUCTIONS
-- ==============================================

/*
1. Replace {document_id} with actual document UUID in queries 4, 7, 10

2. Run queries in order to verify:
   ✅ All extracted fields populated (Query 1)
   ✅ No missing critical fields (Query 2)
   ✅ Entities saved to database (Query 3, 4)
   ✅ JSONB results stored (Query 5)
   ✅ Top-level fields match JSONB (Query 6)
   ✅ Versions created (Query 7)
   ✅ Data quality valid (Query 8)
   ✅ Title extraction working (Query 9)
   ✅ Complete API response (Query 10)

3. Expected results:
   - COMPLETED documents should have all extracted fields non-NULL
   - Entity count should be > 0 for most documents
   - Version count should be >= 1 for processed documents
   - Priority should be 1-10
   - Confidence should be 0.0-1.0
   - Title should be cleaned version of filename
*/
