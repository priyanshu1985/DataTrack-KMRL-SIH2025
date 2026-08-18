-- ============================================
-- SQL Verification Queries for Search/Filter Fixes
-- Run these queries against your Supabase PostgreSQL database
-- to verify that documents are properly indexed and searchable
-- ============================================

-- ============================================
-- 1. VERIFY DOCUMENT LISTING COLUMNS POPULATED
-- ============================================
-- Check that all top-level columns are populated after processing

SELECT
    id,
    filename,
    title,
    language,
    category,
    subcategory,
    priority,
    confidence,
    status,
    LENGTH(summary) as summary_length,
    LENGTH(extracted_text) as text_length,
    created_at,
    updated_at,
    created_by
FROM public.documents
WHERE status = 'COMPLETED'
ORDER BY created_at DESC
LIMIT 20;

-- Expected: All COMPLETED documents should have:
-- - title (copied from filename)
-- - language (from ocr_result.translation_meta.detected_lang)
-- - category (from classification_result.category)
-- - priority (from priority_result.priority_score)
-- - summary (from summary_result.executive_summary)


-- ============================================
-- 2. VERIFY ENTITIES PERSISTED
-- ============================================
-- Count entities created in the last 24 hours

SELECT
    COUNT(*) as total_entities,
    COUNT(DISTINCT document_id) as documents_with_entities,
    COUNT(DISTINCT entity_type) as unique_entity_types
FROM public.entities
WHERE created_at > NOW() - INTERVAL '1 day';

-- Expected: Entities should exist for processed documents
-- Common entity types: DATE, AMOUNT, PERSON, ORGANIZATION, LOCATION, DEADLINE


-- ============================================
-- 3. VERIFY FULL-TEXT SEARCH INDEX
-- ============================================
-- Test full-text search performance using the GIN index

EXPLAIN ANALYZE
SELECT
    id,
    filename,
    title,
    ts_rank(to_tsvector('simple', COALESCE(extracted_text, '')), plainto_tsquery('simple', 'safety')) AS rank
FROM public.documents
WHERE to_tsvector('simple', COALESCE(extracted_text, '')) @@ plainto_tsquery('simple', 'safety')
ORDER BY rank DESC
LIMIT 10;

-- Expected: Query plan should show "Index Scan using idx_documents_extracted_text"
-- Execution time should be < 50ms for typical document counts


-- ============================================
-- 4. VERIFY CATEGORY AND STATUS DISTRIBUTION
-- ============================================
-- Check document distribution across categories and statuses

SELECT
    category,
    status,
    COUNT(*) as count,
    AVG(priority) as avg_priority,
    COUNT(CASE WHEN language = 'en' THEN 1 END) as english_docs,
    COUNT(CASE WHEN language = 'ml' THEN 1 END) as malayalam_docs
FROM public.documents
GROUP BY category, status
ORDER BY category, status;

-- Expected: Documents distributed across categories with appropriate statuses


-- ============================================
-- 5. VERIFY PRIORITY FILTERING WORKS
-- ============================================
-- Test priority range queries

SELECT
    id,
    filename,
    category,
    priority,
    status
FROM public.documents
WHERE priority >= 7 AND priority <= 10
ORDER BY priority DESC, created_at DESC
LIMIT 10;

-- Expected: Only high-priority documents (7-10 range)


-- ============================================
-- 6. VERIFY LANGUAGE FILTERING WORKS
-- ============================================
-- Test language distribution

SELECT
    language,
    COUNT(*) as document_count,
    COUNT(CASE WHEN status = 'COMPLETED' THEN 1 END) as completed_count
FROM public.documents
GROUP BY language
ORDER BY document_count DESC;

-- Expected: Languages properly detected and stored (en, ml, etc.)


-- ============================================
-- 7. VERIFY SORTING OPTIONS
-- ============================================
-- Test different sort fields

-- Sort by created_at DESC (default)
SELECT id, filename, created_at
FROM public.documents
ORDER BY created_at DESC
LIMIT 5;

-- Sort by priority DESC
SELECT id, filename, priority, created_at
FROM public.documents
WHERE priority IS NOT NULL
ORDER BY priority DESC, created_at DESC
LIMIT 5;

-- Sort by filename ASC
SELECT id, filename, created_at
FROM public.documents
ORDER BY filename ASC
LIMIT 5;


-- ============================================
-- 8. VERIFY DATE RANGE FILTERING
-- ============================================
-- Test date range queries

-- Documents from last 7 days
SELECT
    id,
    filename,
    created_at,
    DATE_PART('day', NOW() - created_at) as days_ago
FROM public.documents
WHERE created_at >= NOW() - INTERVAL '7 days'
ORDER BY created_at DESC;

-- Expected: Only recent documents within the date range


-- ============================================
-- 9. VERIFY PAGINATION CONSISTENCY
-- ============================================
-- Test pagination with consistent ordering

-- Page 1 (first 20 documents)
SELECT id, filename, created_at
FROM public.documents
ORDER BY created_at DESC
LIMIT 20 OFFSET 0;

-- Page 2 (next 20 documents)
SELECT id, filename, created_at
FROM public.documents
ORDER BY created_at DESC
LIMIT 20 OFFSET 20;

-- Expected: No overlapping documents between pages


-- ============================================
-- 10. VERIFY COMBINED FILTERS
-- ============================================
-- Test complex filter combination

SELECT
    d.id,
    d.filename,
    d.category,
    d.status,
    d.priority,
    d.language,
    d.created_at,
    COUNT(e.id) as entity_count
FROM public.documents d
LEFT JOIN public.entities e ON e.document_id = d.id
WHERE
    d.category IN ('SAFETY', 'ENGINEERING')
    AND d.status = 'COMPLETED'
    AND d.priority >= 5
    AND d.language = 'en'
    AND d.created_at >= NOW() - INTERVAL '30 days'
GROUP BY d.id
ORDER BY d.priority DESC, d.created_at DESC
LIMIT 10;

-- Expected: Documents matching all filter criteria


-- ============================================
-- 11. VERIFY INDEX USAGE AND PERFORMANCE
-- ============================================
-- Check that indexes are being used

SELECT
    schemaname,
    tablename,
    indexname,
    idx_scan as index_scans,
    idx_tup_read as tuples_read,
    idx_tup_fetch as tuples_fetched
FROM pg_stat_user_indexes
WHERE tablename = 'documents'
ORDER BY idx_scan DESC;

-- Expected: Indexes should show non-zero scan counts after queries


-- ============================================
-- 12. VERIFY JSONB FIELDS POPULATED
-- ============================================
-- Check that processing result JSONB columns contain data

SELECT
    id,
    filename,
    (ocr_result IS NOT NULL AND ocr_result::text != '{}') as has_ocr,
    (classification_result IS NOT NULL AND classification_result::text != '{}') as has_classification,
    (extraction_result IS NOT NULL AND extraction_result::text != '{}') as has_extraction,
    (priority_result IS NOT NULL AND priority_result::text != '{}') as has_priority,
    (summary_result IS NOT NULL AND summary_result::text != '{}') as has_summary,
    status
FROM public.documents
WHERE status = 'COMPLETED'
LIMIT 10;

-- Expected: COMPLETED documents should have all processing results populated


-- ============================================
-- 13. PERFORMANCE BENCHMARK: COMPLEX SEARCH
-- ============================================
-- Measure performance of a realistic search query

EXPLAIN (ANALYZE, BUFFERS)
SELECT
    d.id,
    d.filename,
    d.title,
    d.category,
    d.priority,
    d.status,
    d.created_at,
    ts_rank(to_tsvector('simple', COALESCE(d.extracted_text, '')), plainto_tsquery('simple', 'report')) AS search_rank
FROM public.documents d
WHERE
    d.created_by = 'test-user-id'  -- Replace with actual user ID
    AND d.status = 'COMPLETED'
    AND (
        to_tsvector('simple', COALESCE(d.extracted_text, '')) @@ plainto_tsquery('simple', 'report')
        OR d.filename ILIKE '%report%'
        OR d.title ILIKE '%report%'
    )
ORDER BY search_rank DESC, d.created_at DESC
LIMIT 20;

-- Expected:
-- - Execution time < 100ms for typical document counts
-- - Should use idx_documents_extracted_text for full-text portion
-- - Should use idx_documents_created_by for user filter


-- ============================================
-- 14. VERIFY RLS POLICIES WORKING
-- ============================================
-- Test that users can only see their own documents

-- Set user context (simulates authenticated user)
SET LOCAL request.jwt.claims = '{"sub": "test-user-id"}';

-- Query should only return documents created by this user
SELECT
    id,
    filename,
    created_by,
    status
FROM public.documents
LIMIT 10;

-- Reset user context
RESET request.jwt.claims;

-- Expected: Only documents where created_by matches the JWT sub claim


-- ============================================
-- 15. DATA QUALITY CHECK
-- ============================================
-- Identify documents with missing or incomplete data

SELECT
    'Missing title' as issue,
    COUNT(*) as count
FROM public.documents
WHERE title IS NULL OR title = ''
UNION ALL
SELECT
    'Missing category' as issue,
    COUNT(*) as count
FROM public.documents
WHERE category IS NULL AND status = 'COMPLETED'
UNION ALL
SELECT
    'Missing language' as issue,
    COUNT(*) as count
FROM public.documents
WHERE language IS NULL AND status = 'COMPLETED'
UNION ALL
SELECT
    'Missing priority' as issue,
    COUNT(*) as count
FROM public.documents
WHERE priority IS NULL AND status = 'COMPLETED'
UNION ALL
SELECT
    'Missing summary' as issue,
    COUNT(*) as count
FROM public.documents
WHERE summary IS NULL AND status = 'COMPLETED';

-- Expected: Counts should be zero or minimal for COMPLETED documents
