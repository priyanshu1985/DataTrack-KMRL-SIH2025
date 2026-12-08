-- Single-round-trip dashboard aggregation RPC for DataTrack analytics
-- Eliminates 7+ sequential queries and full-table scans on GET /api/analytics/dashboard

CREATE OR REPLACE FUNCTION public.get_dashboard_stats()
RETURNS JSONB
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
  WITH summary AS (
    SELECT
      COUNT(*)::INT AS total_documents,
      COUNT(*) FILTER (WHERE status = 'PROCESSING')::INT AS processing_count,
      COUNT(*) FILTER (WHERE status = 'COMPLETED' AND created_at >= date_trunc('day', NOW()))::INT AS completed_today,
      COUNT(*) FILTER (WHERE status = 'FAILED')::INT AS failed_count,
      COUNT(*) FILTER (WHERE status IN ('UPLOADING', 'PROCESSING'))::INT AS pending_approvals
    FROM public.documents
  ),
  categories AS (
    SELECT
      COALESCE(NULLIF(category, ''), 'GENERAL') AS name,
      COUNT(*)::INT AS value
    FROM public.documents
    GROUP BY 1
    ORDER BY 2 DESC
  ),
  recent_docs AS (
    SELECT id, title, filename, category, status, created_at, priority
    FROM public.documents
    ORDER BY created_at DESC
    LIMIT 10
  ),
  alerts AS (
    SELECT id, title, filename, priority, category, status
    FROM public.documents
    WHERE priority >= 7
    ORDER BY priority DESC, created_at DESC
    LIMIT 10
  )
  SELECT jsonb_build_object(
    'total_documents', (SELECT total_documents FROM summary),
    'processing_count', (SELECT processing_count FROM summary),
    'completed_today', (SELECT completed_today FROM summary),
    'failed_count', (SELECT failed_count FROM summary),
    'pending_approvals', (SELECT pending_approvals FROM summary),
    'category_distribution', COALESCE((SELECT jsonb_agg(to_jsonb(c)) FROM categories c), '[]'::jsonb),
    'recent_documents', COALESCE((SELECT jsonb_agg(to_jsonb(r)) FROM recent_docs r), '[]'::jsonb),
    'priority_alerts', COALESCE((SELECT jsonb_agg(to_jsonb(a)) FROM alerts a), '[]'::jsonb)
  );
$$;
