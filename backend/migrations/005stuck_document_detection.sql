-- File: backend/migrations/003_stuck_document_detection.sql
-- Description: Stuck Document Detection System - Database Schema
-- Date: 2025-12-09
-- Purpose: Add tables and columns for detecting and managing stuck documents in workflow

BEGIN;

-- =========================
-- 1. EXTEND DOCUMENTS TABLE
-- =========================

-- Add stuck document tracking columns to existing documents table
ALTER TABLE public.documents
ADD COLUMN IF NOT EXISTS last_status_update timestamptz DEFAULT now(),
ADD COLUMN IF NOT EXISTS last_user_activity timestamptz DEFAULT now(),
ADD COLUMN IF NOT EXISTS stuck_flag boolean DEFAULT FALSE,
ADD COLUMN IF NOT EXISTS stuck_reason text,
ADD COLUMN IF NOT EXISTS stuck_detected_at timestamptz,
ADD COLUMN IF NOT EXISTS assigned_to uuid REFERENCES auth.users(id) ON DELETE SET NULL,
ADD COLUMN IF NOT EXISTS department text,
ADD COLUMN IF NOT EXISTS deadline timestamptz;

-- Create index for stuck document queries
CREATE INDEX IF NOT EXISTS idx_documents_stuck_flag ON public.documents (stuck_flag);
CREATE INDEX IF NOT EXISTS idx_documents_last_status_update ON public.documents (last_status_update);
CREATE INDEX IF NOT EXISTS idx_documents_last_user_activity ON public.documents (last_user_activity);
CREATE INDEX IF NOT EXISTS idx_documents_assigned_to ON public.documents (assigned_to);
CREATE INDEX IF NOT EXISTS idx_documents_deadline ON public.documents (deadline);

-- =========================
-- 2. WORKFLOW THRESHOLDS TABLE
-- =========================

CREATE TABLE IF NOT EXISTS public.workflow_thresholds (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    category text NOT NULL,
    department text,
    priority_level integer DEFAULT 5, -- 1-10 scale
    from_status text NOT NULL,
    to_status text NOT NULL,
    max_hours integer NOT NULL DEFAULT 48,
    inactivity_hours integer DEFAULT 24, -- hours without user activity
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    
    -- Compound unique constraint
    UNIQUE (category, department, priority_level, from_status, to_status)
);

-- Insert default thresholds for common workflows
INSERT INTO public.workflow_thresholds (category, department, from_status, to_status, max_hours, inactivity_hours) VALUES
-- General workflow thresholds
('OPERATIONAL', NULL, 'UPLOADING', 'PROCESSING', 2, 1),
('OPERATIONAL', NULL, 'PROCESSING', 'COMPLETED', 24, 8),
('ADMINISTRATIVE', NULL, 'UPLOADING', 'PROCESSING', 4, 2),
('ADMINISTRATIVE', NULL, 'PROCESSING', 'COMPLETED', 48, 12),
('SAFETY', NULL, 'UPLOADING', 'PROCESSING', 1, 0.5), -- High priority for safety
('SAFETY', NULL, 'PROCESSING', 'COMPLETED', 12, 4),
('MAINTENANCE', NULL, 'UPLOADING', 'PROCESSING', 6, 2),
('MAINTENANCE', NULL, 'PROCESSING', 'COMPLETED', 72, 24),
('ENGINEERING', NULL, 'UPLOADING', 'PROCESSING', 8, 4),
('ENGINEERING', NULL, 'PROCESSING', 'COMPLETED', 96, 24)
ON CONFLICT (category, department, priority_level, from_status, to_status) DO NOTHING;

-- Create indexes for workflow thresholds
CREATE INDEX IF NOT EXISTS idx_workflow_thresholds_category ON public.workflow_thresholds (category);
CREATE INDEX IF NOT EXISTS idx_workflow_thresholds_department ON public.workflow_thresholds (department);

-- =========================
-- 3. ACTIVITY LOG TABLE
-- =========================

CREATE TABLE IF NOT EXISTS public.activity_log (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    doc_id uuid REFERENCES public.documents(id) ON DELETE CASCADE,
    user_id uuid REFERENCES auth.users(id) ON DELETE SET NULL,
    action text NOT NULL, -- 'view', 'update', 'comment', 'assign', 'status_change', 'marked_stuck', 'unstuck'
    details jsonb DEFAULT '{}'::jsonb,
    ip_address inet,
    user_agent text,
    created_at timestamptz NOT NULL DEFAULT now()
);

-- Create indexes for activity log queries
CREATE INDEX IF NOT EXISTS idx_activity_log_doc_id ON public.activity_log (doc_id);
CREATE INDEX IF NOT EXISTS idx_activity_log_user_id ON public.activity_log (user_id);
CREATE INDEX IF NOT EXISTS idx_activity_log_action ON public.activity_log (action);
CREATE INDEX IF NOT EXISTS idx_activity_log_created_at ON public.activity_log (created_at);

-- =========================
-- 4. STUCK DOCUMENT ESCALATIONS TABLE
-- =========================

CREATE TABLE IF NOT EXISTS public.stuck_document_escalations (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    doc_id uuid REFERENCES public.documents(id) ON DELETE CASCADE,
    escalation_level integer NOT NULL DEFAULT 1, -- 1=manager, 2=admin, 3=system
    escalated_to uuid REFERENCES auth.users(id) ON DELETE SET NULL,
    escalated_by uuid REFERENCES auth.users(id) ON DELETE SET NULL,
    reason text NOT NULL,
    status text DEFAULT 'PENDING', -- PENDING, ACKNOWLEDGED, RESOLVED
    created_at timestamptz NOT NULL DEFAULT now(),
    acknowledged_at timestamptz,
    resolved_at timestamptz
);

-- Create indexes for escalations
CREATE INDEX IF NOT EXISTS idx_escalations_doc_id ON public.stuck_document_escalations (doc_id);
CREATE INDEX IF NOT EXISTS idx_escalations_escalated_to ON public.stuck_document_escalations (escalated_to);
CREATE INDEX IF NOT EXISTS idx_escalations_status ON public.stuck_document_escalations (status);

-- =========================
-- 5. NOTIFICATION PREFERENCES TABLE
-- =========================

CREATE TABLE IF NOT EXISTS public.stuck_document_notifications (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid REFERENCES auth.users(id) ON DELETE CASCADE,
    department text,
    notification_type text NOT NULL, -- 'email', 'push', 'sms'
    enabled boolean DEFAULT TRUE,
    threshold_hours integer DEFAULT 24, -- notify after document stuck for X hours
    created_at timestamptz NOT NULL DEFAULT now(),
    
    UNIQUE (user_id, department, notification_type)
);

-- =========================
-- 6. TRIGGERS FOR AUTOMATIC TRACKING
-- =========================

-- Function to update last_status_update when document status changes
CREATE OR REPLACE FUNCTION update_document_timestamps()
RETURNS TRIGGER AS $$
BEGIN
    -- Update last_status_update if status changed
    IF OLD.status IS DISTINCT FROM NEW.status THEN
        NEW.last_status_update := now();
        
        -- Reset stuck flag if status changes (document is no longer stuck)
        IF OLD.stuck_flag = TRUE THEN
            NEW.stuck_flag := FALSE;
            NEW.stuck_reason := NULL;
            NEW.stuck_detected_at := NULL;
        END IF;
    END IF;
    
    -- Always update the general updated_at timestamp
    NEW.updated_at := now();
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger for documents table
DROP TRIGGER IF EXISTS trg_update_document_timestamps ON public.documents;
CREATE TRIGGER trg_update_document_timestamps
    BEFORE UPDATE ON public.documents
    FOR EACH ROW
    EXECUTE FUNCTION update_document_timestamps();

-- Function to log activity and update last_user_activity
CREATE OR REPLACE FUNCTION log_document_activity()
RETURNS TRIGGER AS $$
BEGIN
    -- Update last_user_activity on any document change
    UPDATE public.documents 
    SET last_user_activity = now()
    WHERE id = NEW.doc_id;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger for activity log table
DROP TRIGGER IF EXISTS trg_log_document_activity ON public.activity_log;
CREATE TRIGGER trg_log_document_activity
    AFTER INSERT ON public.activity_log
    FOR EACH ROW
    EXECUTE FUNCTION log_document_activity();

-- =========================
-- 7. HELPER FUNCTIONS
-- =========================

-- Function to get threshold for a document
CREATE OR REPLACE FUNCTION get_document_threshold(
    p_category text,
    p_department text,
    p_priority integer,
    p_from_status text,
    p_to_status text
) RETURNS TABLE (
    max_hours integer,
    inactivity_hours integer
) AS $$
BEGIN
    RETURN QUERY
    SELECT wt.max_hours, wt.inactivity_hours
    FROM public.workflow_thresholds wt
    WHERE wt.category = p_category
    AND (wt.department = p_department OR wt.department IS NULL)
    AND (wt.priority_level = p_priority OR wt.priority_level IS NULL)
    AND wt.from_status = p_from_status
    AND wt.to_status = p_to_status
    ORDER BY 
        CASE WHEN wt.department = p_department THEN 1 ELSE 2 END,
        CASE WHEN wt.priority_level = p_priority THEN 1 ELSE 2 END
    LIMIT 1;
    
    -- Return default if no specific threshold found
    IF NOT FOUND THEN
        RETURN QUERY SELECT 48::integer, 24::integer;
    END IF;
END;
$$ LANGUAGE plpgsql;

-- Function to check if document is stuck
CREATE OR REPLACE FUNCTION check_document_stuck(p_doc_id uuid)
RETURNS TABLE (
    is_stuck boolean,
    reason text,
    hours_since_update numeric,
    hours_since_activity numeric
) AS $$
DECLARE
    doc_record RECORD;
    threshold_record RECORD;
    next_status text;
BEGIN
    -- Get document details
    SELECT d.*, 
           EXTRACT(EPOCH FROM (now() - d.last_status_update)) / 3600 as hrs_since_status,
           EXTRACT(EPOCH FROM (now() - d.last_user_activity)) / 3600 as hrs_since_activity
    INTO doc_record
    FROM public.documents d
    WHERE d.id = p_doc_id;
    
    IF NOT FOUND THEN
        RETURN QUERY SELECT false::boolean, 'Document not found'::text, 0::numeric, 0::numeric;
        RETURN;
    END IF;
    
    -- Determine next expected status
    next_status := CASE 
        WHEN doc_record.status = 'UPLOADING' THEN 'PROCESSING'
        WHEN doc_record.status = 'PROCESSING' THEN 'COMPLETED'
        ELSE 'COMPLETED'
    END;
    
    -- Get threshold for this document
    SELECT * INTO threshold_record
    FROM get_document_threshold(
        COALESCE(doc_record.category, 'GENERAL'),
        doc_record.department,
        COALESCE(doc_record.priority, 5),
        doc_record.status,
        next_status
    );
    
    -- Check various stuck conditions
    
    -- 1. Status not updated within threshold
    IF doc_record.hrs_since_status > threshold_record.max_hours THEN
        RETURN QUERY SELECT 
            true::boolean,
            format('Status "%s" unchanged for %.1f hours (threshold: %s hours)', 
                   doc_record.status, doc_record.hrs_since_status, threshold_record.max_hours)::text,
            doc_record.hrs_since_status::numeric,
            doc_record.hrs_since_activity::numeric;
        RETURN;
    END IF;
    
    -- 2. No user activity within threshold
    IF doc_record.hrs_since_activity > threshold_record.inactivity_hours THEN
        RETURN QUERY SELECT 
            true::boolean,
            format('No user activity for %.1f hours (threshold: %s hours)', 
                   doc_record.hrs_since_activity, threshold_record.inactivity_hours)::text,
            doc_record.hrs_since_status::numeric,
            doc_record.hrs_since_activity::numeric;
        RETURN;
    END IF;
    
    -- 3. Deadline exceeded
    IF doc_record.deadline IS NOT NULL AND doc_record.deadline < now() AND doc_record.status != 'COMPLETED' THEN
        RETURN QUERY SELECT 
            true::boolean,
            format('Deadline exceeded on %s (status: %s)', 
                   doc_record.deadline::date, doc_record.status)::text,
            doc_record.hrs_since_status::numeric,
            doc_record.hrs_since_activity::numeric;
        RETURN;
    END IF;
    
    -- Not stuck
    RETURN QUERY SELECT 
        false::boolean,
        'Document is progressing normally'::text,
        doc_record.hrs_since_status::numeric,
        doc_record.hrs_since_activity::numeric;
END;
$$ LANGUAGE plpgsql;

-- =========================
-- 8. VIEWS FOR REPORTING
-- =========================

-- View for stuck documents with details
CREATE OR REPLACE VIEW public.stuck_documents_view AS
SELECT 
    d.id,
    d.filename,
    d.title,
    d.category,
    d.department,
    d.status,
    d.priority,
    d.assigned_to,
    u.email as assigned_email,
    d.deadline,
    d.stuck_flag,
    d.stuck_reason,
    d.stuck_detected_at,
    EXTRACT(EPOCH FROM (now() - d.stuck_detected_at)) / 3600 as hours_stuck,
    d.last_status_update,
    d.last_user_activity,
    d.created_at
FROM public.documents d
LEFT JOIN auth.users u ON d.assigned_to = u.id
WHERE d.stuck_flag = TRUE
ORDER BY d.stuck_detected_at DESC;

-- Update migration history
INSERT INTO public.migration_history (version, description, checksum, applied_by)
VALUES (
    '003_stuck_document_detection',
    'Add stuck document detection system with workflow thresholds, activity logging, and escalations',
    'stuck_doc_system_v1',
    current_user
);

COMMIT;