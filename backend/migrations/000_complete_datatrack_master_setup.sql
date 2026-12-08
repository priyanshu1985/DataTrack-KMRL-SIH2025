-- ============================================================================
-- DATATRACK / KMRL - COMPLETE MASTER DATABASE SCHEMA
-- ============================================================================
-- Description: Unified, single-execution SQL setup script for DataTrack.
-- Includes:
--   1. Extensions (pgcrypto, btree_gin)
--   2. Core User Management & RBAC (public.users linked to auth.users)
--   3. Documents & Versions (documents, document_versions, entities, file_hashes)
--   4. Vector Embeddings & RAG (embeddings, document_chunks, chat_conversations, chat_messages)
--   5. Notifications System (notifications, notification_preferences)
--   6. Workflow & Stuck Document Tracking (workflow_thresholds, activity_log, escalations)
--   7. Triggers, Automatic Sync Functions & Utility Helpers
--   8. Row Level Security (RLS) Policies (Clean, Non-Recursive)
--   9. KMRL Demo Users & Default Workflow Thresholds
-- ============================================================================

BEGIN;

-- ============================================================================
-- 1. EXTENSIONS
-- ============================================================================
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "btree_gin";

-- ============================================================================
-- 2. MIGRATION TRACKING
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.migration_history (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  version text NOT NULL UNIQUE,
  description text,
  checksum text,
  applied_at timestamptz NOT NULL DEFAULT now(),
  applied_by text DEFAULT current_user
);

-- ============================================================================
-- 3. USERS & RBAC TABLE
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.users (
  id uuid PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  email text UNIQUE NOT NULL,
  name text NOT NULL,
  employee_id text UNIQUE,
  role text NOT NULL DEFAULT 'staff', -- admin, manager, officer, staff, viewer
  department text NOT NULL DEFAULT 'ADMINISTRATION', -- ADMINISTRATION, OPERATIONS, ENGINEERING, FINANCE, SAFETY, HR, IT, LEGAL, MAINTENANCE
  designation text,
  phone text,
  avatar_url text,
  status text NOT NULL DEFAULT 'active', -- active, inactive
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  last_login_at timestamptz
);

CREATE INDEX IF NOT EXISTS idx_users_email ON public.users(email);
CREATE INDEX IF NOT EXISTS idx_users_role ON public.users(role);
CREATE INDEX IF NOT EXISTS idx_users_department ON public.users(department);
CREATE INDEX IF NOT EXISTS idx_users_status ON public.users(status);

-- ============================================================================
-- 4. DOCUMENTS & VERSIONS TABLES
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.documents (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id uuid,
  
  -- File and user metadata
  filename text,
  title text,
  description text,
  content_type text,
  file_size bigint,
  s3_key text, -- storage key/path in AWS S3 or Supabase Storage

  -- Ownership & Assignment
  created_by uuid REFERENCES public.users(id) ON DELETE SET NULL,
  assigned_to uuid REFERENCES public.users(id) ON DELETE SET NULL,
  assigned_by uuid REFERENCES public.users(id) ON DELETE SET NULL,
  department text,
  assignment_date timestamptz,
  deadline timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  last_activity_at timestamptz DEFAULT now(),

  -- Processing status & Classification
  status text NOT NULL DEFAULT 'UPLOADING', -- UPLOADING, PROCESSING, COMPLETED, FAILED
  language text DEFAULT 'en',
  category text,
  subcategory text,
  priority integer DEFAULT 5, -- 1..10
  confidence numeric,
  notification_sent boolean DEFAULT false,

  -- Processing outputs (JSONB)
  extracted_text text,
  ocr_result jsonb DEFAULT '{}'::jsonb,
  classification_result jsonb DEFAULT '{}'::jsonb,
  extraction_result jsonb DEFAULT '{}'::jsonb,
  priority_result jsonb DEFAULT '{}'::jsonb,
  summary_result jsonb DEFAULT '{}'::jsonb,
  summary text,
  metadata jsonb DEFAULT '{}'::jsonb,
  error_message text,

  -- RAG & Vector status
  is_rag_indexed boolean DEFAULT false,
  chunk_count integer DEFAULT 0,

  -- Stuck document detection
  last_status_update timestamptz DEFAULT now(),
  last_user_activity timestamptz DEFAULT now(),
  stuck_flag boolean DEFAULT false,
  stuck_reason text,
  stuck_detected_at timestamptz,

  -- Current version pointer
  current_version_id uuid,

  UNIQUE (tenant_id, id)
);

CREATE INDEX IF NOT EXISTS idx_documents_status ON public.documents (status);
CREATE INDEX IF NOT EXISTS idx_documents_created_at ON public.documents (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_documents_category ON public.documents (category);
CREATE INDEX IF NOT EXISTS idx_documents_priority ON public.documents (priority);
CREATE INDEX IF NOT EXISTS idx_documents_created_by ON public.documents (created_by);
CREATE INDEX IF NOT EXISTS idx_documents_assigned_to ON public.documents (assigned_to);
CREATE INDEX IF NOT EXISTS idx_documents_department ON public.documents (department);
CREATE INDEX IF NOT EXISTS idx_documents_stuck_flag ON public.documents (stuck_flag);

-- Full-text search index on extracted text
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE tablename='documents' AND indexname='idx_documents_extracted_text') THEN
    CREATE INDEX idx_documents_extracted_text ON public.documents USING gin (to_tsvector('simple', coalesce(extracted_text, '')));
  END IF;
END$$;

-- Document versions table (Version history)
CREATE TABLE IF NOT EXISTS public.document_versions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  document_id uuid REFERENCES public.documents(id) ON DELETE CASCADE,
  storage_path text NOT NULL,
  s3_key text,
  storage_provider text NOT NULL DEFAULT 's3',
  sha256 text,
  mime_type text,
  size_bytes bigint,
  uploaded_at timestamptz NOT NULL DEFAULT now(),
  uploader_id uuid REFERENCES public.users(id) ON DELETE SET NULL,
  metadata jsonb DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_document_versions_document_id ON public.document_versions (document_id);
CREATE INDEX IF NOT EXISTS idx_document_versions_uploaded_at ON public.document_versions (uploaded_at DESC);

-- Structured extracted entities table
CREATE TABLE IF NOT EXISTS public.entities (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  document_id uuid REFERENCES public.documents(id) ON DELETE CASCADE,
  entity_type text NOT NULL, -- date, amount, person, org, location, deadline, etc.
  entity_value text NOT NULL,
  value_normalized text,
  confidence numeric,
  span jsonb,
  raw jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_entities_document_id ON public.entities (document_id);
CREATE INDEX IF NOT EXISTS idx_entities_type ON public.entities (entity_type);
CREATE INDEX IF NOT EXISTS idx_entities_value ON public.entities (entity_value);

-- File SHA256 hashes table for deduplication
CREATE TABLE IF NOT EXISTS public.file_hashes (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  sha256 text UNIQUE NOT NULL,
  document_id uuid REFERENCES public.documents(id) ON DELETE SET NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_file_hashes_sha256 ON public.file_hashes (sha256);

-- ============================================================================
-- 5. VECTOR EMBEDDINGS & RAG TABLES
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.embeddings (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  document_id uuid REFERENCES public.documents(id) ON DELETE CASCADE,
  segment_id text,
  vector_id text,
  pinecone_namespace text,
  dims integer DEFAULT 768,
  created_at timestamptz NOT NULL DEFAULT now(),
  metadata jsonb DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_embeddings_document_id ON public.embeddings (document_id);
CREATE INDEX IF NOT EXISTS idx_embeddings_vector_id ON public.embeddings (vector_id);

-- Document chunks for granular semantic retrieval
CREATE TABLE IF NOT EXISTS public.document_chunks (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  document_id uuid REFERENCES public.documents(id) ON DELETE CASCADE,
  chunk_index integer NOT NULL,
  chunk_text text NOT NULL,
  vector_id text,
  metadata jsonb DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(document_id, chunk_index)
);

CREATE INDEX IF NOT EXISTS idx_document_chunks_document_id ON public.document_chunks (document_id);
CREATE INDEX IF NOT EXISTS idx_document_chunks_vector_id ON public.document_chunks (vector_id);

-- Chat conversations table
CREATE TABLE IF NOT EXISTS public.chat_conversations (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid REFERENCES auth.users(id) ON DELETE CASCADE,
  title text DEFAULT 'New Chat',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  metadata jsonb DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_chat_conversations_user_id ON public.chat_conversations (user_id);

-- Chat messages with RAG context citations
CREATE TABLE IF NOT EXISTS public.chat_messages (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  conversation_id uuid REFERENCES public.chat_conversations(id) ON DELETE CASCADE,
  role text NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
  content text NOT NULL,
  retrieved_document_ids uuid[],
  tokens_used integer,
  created_at timestamptz NOT NULL DEFAULT now(),
  metadata jsonb DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_chat_messages_conversation_id ON public.chat_messages (conversation_id);

-- ============================================================================
-- 6. NOTIFICATIONS & PREFERENCES
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.notifications (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  title text NOT NULL,
  message text NOT NULL,
  notification_type text NOT NULL DEFAULT 'info', -- info, success, warning, error, critical
  document_id uuid REFERENCES public.documents(id) ON DELETE SET NULL,
  document_title text,
  priority integer NOT NULL DEFAULT 5,
  category text,
  channels text[] DEFAULT ARRAY['in_app'],
  is_read boolean NOT NULL DEFAULT false,
  read_at timestamptz,
  action_url text,
  data jsonb DEFAULT '{}'::jsonb,
  metadata jsonb DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_notifications_user_id ON public.notifications (user_id);
CREATE INDEX IF NOT EXISTS idx_notifications_created_at ON public.notifications (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_notifications_user_unread ON public.notifications (user_id, is_read, created_at DESC) WHERE is_read = false;

CREATE TABLE IF NOT EXISTS public.notification_preferences (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  enable_in_app boolean NOT NULL DEFAULT true,
  enable_email boolean NOT NULL DEFAULT true,
  enable_sms boolean NOT NULL DEFAULT false,
  email_priority_threshold integer NOT NULL DEFAULT 7,
  sms_priority_threshold integer NOT NULL DEFAULT 9,
  subscribed_categories text[] DEFAULT ARRAY['SAFETY', 'ENGINEERING', 'FINANCIAL', 'MAINTENANCE', 'HR', 'LEGAL', 'OPERATIONAL', 'ADMINISTRATION'],
  quiet_hours_start time,
  quiet_hours_end time,
  quiet_hours_timezone text DEFAULT 'Asia/Kolkata',
  enable_daily_digest boolean NOT NULL DEFAULT false,
  digest_time time DEFAULT '09:00:00',
  metadata jsonb DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (user_id)
);

CREATE INDEX IF NOT EXISTS idx_notification_preferences_user_id ON public.notification_preferences (user_id);

-- ============================================================================
-- 7. WORKFLOW & STUCK DOCUMENT DETECTION
-- ============================================================================
CREATE TABLE IF NOT EXISTS public.workflow_thresholds (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  category text NOT NULL,
  department text,
  priority_level integer DEFAULT 5,
  from_status text NOT NULL,
  to_status text NOT NULL,
  max_hours integer NOT NULL DEFAULT 48,
  inactivity_hours integer DEFAULT 24,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (category, department, priority_level, from_status, to_status)
);

CREATE TABLE IF NOT EXISTS public.activity_log (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  doc_id uuid REFERENCES public.documents(id) ON DELETE CASCADE,
  user_id uuid REFERENCES auth.users(id) ON DELETE SET NULL,
  action text NOT NULL,
  details jsonb DEFAULT '{}'::jsonb,
  ip_address inet,
  user_agent text,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_activity_log_doc_id ON public.activity_log (doc_id);
CREATE INDEX IF NOT EXISTS idx_activity_log_user_id ON public.activity_log (user_id);
CREATE INDEX IF NOT EXISTS idx_activity_log_created_at ON public.activity_log (created_at DESC);

CREATE TABLE IF NOT EXISTS public.stuck_document_escalations (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  doc_id uuid REFERENCES public.documents(id) ON DELETE CASCADE,
  escalation_level integer NOT NULL DEFAULT 1,
  escalated_to uuid REFERENCES auth.users(id) ON DELETE SET NULL,
  escalated_by uuid REFERENCES auth.users(id) ON DELETE SET NULL,
  reason text NOT NULL,
  status text NOT NULL DEFAULT 'open',
  resolution_notes text,
  resolved_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

-- ============================================================================
-- 8. VIEWS
-- ============================================================================
CREATE OR REPLACE VIEW public.v_documents_overview AS
SELECT
  d.*,
  COALESCE(e.entity_count, 0) AS entity_count,
  CASE WHEN emb.embedding_count > 0 THEN true ELSE false END AS has_embedding,
  dv.storage_path,
  dv.mime_type,
  dv.size_bytes
FROM public.documents d
LEFT JOIN (
  SELECT document_id, count(*) AS entity_count
  FROM public.entities
  GROUP BY document_id
) e ON e.document_id = d.id
LEFT JOIN (
  SELECT document_id, count(*) AS embedding_count
  FROM public.embeddings
  GROUP BY document_id
) emb ON emb.document_id = d.id
LEFT JOIN public.document_versions dv ON dv.id = d.current_version_id;

CREATE OR REPLACE VIEW public.v_user_profiles AS
SELECT
  id, email, name, employee_id, role, department, designation, phone, avatar_url, status, created_at, updated_at, last_login_at
FROM public.users
WHERE status = 'active';

CREATE OR REPLACE VIEW public.document_assignments AS
SELECT 
  d.*,
  creator.email as created_by_email,
  creator.name as created_by_name,
  creator.role as created_by_role,
  assignee.email as assigned_to_email,
  assignee.name as assigned_to_name,
  assignee.role as assigned_to_role,
  assigner.email as assigned_by_email,
  assigner.name as assigned_by_name
FROM public.documents d
LEFT JOIN public.users creator ON d.created_by = creator.id
LEFT JOIN public.users assignee ON d.assigned_to = assignee.id  
LEFT JOIN public.users assigner ON d.assigned_by = assigner.id;

-- ============================================================================
-- 9. TRIGGERS & AUTOMATION FUNCTIONS
-- ============================================================================

-- Function: update updated_at timestamp
CREATE OR REPLACE FUNCTION public.update_modified_column()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_documents_updated_at ON public.documents;
CREATE TRIGGER trg_documents_updated_at
  BEFORE UPDATE ON public.documents
  FOR EACH ROW
  EXECUTE FUNCTION public.update_modified_column();

DROP TRIGGER IF EXISTS trg_users_updated_at ON public.users;
CREATE TRIGGER trg_users_updated_at
  BEFORE UPDATE ON public.users
  FOR EACH ROW
  EXECUTE FUNCTION public.update_modified_column();

DROP TRIGGER IF EXISTS trg_notifications_updated_at ON public.notifications;
CREATE TRIGGER trg_notifications_updated_at
  BEFORE UPDATE ON public.notifications
  FOR EACH ROW
  EXECUTE FUNCTION public.update_modified_column();

DROP TRIGGER IF EXISTS trg_notification_preferences_updated_at ON public.notification_preferences;
CREATE TRIGGER trg_notification_preferences_updated_at
  BEFORE UPDATE ON public.notification_preferences
  FOR EACH ROW
  EXECUTE FUNCTION public.update_modified_column();

-- Function: link current version ID when document_version is inserted
CREATE OR REPLACE FUNCTION public.set_current_version()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
  UPDATE public.documents
  SET current_version_id = NEW.id,
      updated_at = now()
  WHERE id = NEW.document_id;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_set_current_version ON public.document_versions;
CREATE TRIGGER trg_set_current_version
  AFTER INSERT ON public.document_versions
  FOR EACH ROW
  EXECUTE FUNCTION public.set_current_version();

-- Function: auto-set read_at timestamp on notifications
CREATE OR REPLACE FUNCTION public.set_notification_read_at()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.is_read = true AND (OLD.is_read = false OR OLD.is_read IS NULL) THEN
    NEW.read_at = now();
  END IF;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_notifications_read_at ON public.notifications;
CREATE TRIGGER trg_notifications_read_at
  BEFORE UPDATE ON public.notifications
  FOR EACH ROW
  EXECUTE FUNCTION public.set_notification_read_at();

-- Function: auto sync new auth.users into public.users
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER LANGUAGE plpgsql SECURITY DEFINER AS $$
BEGIN
  INSERT INTO public.users (id, email, name, role, department)
  VALUES (
    NEW.id,
    NEW.email,
    COALESCE(NEW.raw_user_meta_data->>'name', split_part(NEW.email, '@', 1)),
    COALESCE(NEW.raw_user_meta_data->>'role', 'staff'),
    COALESCE(NEW.raw_user_meta_data->>'department', 'ADMINISTRATION')
  )
  ON CONFLICT (id) DO UPDATE SET
    email = EXCLUDED.email,
    name = COALESCE(EXCLUDED.name, public.users.name);
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW
  EXECUTE FUNCTION public.handle_new_user();

-- Function: upsert embedding utility
CREATE OR REPLACE FUNCTION public.upsert_embedding(
  doc_id uuid,
  seg_id text,
  vector_id_param text,
  pinecone_ns text,
  dims integer,
  meta jsonb
) RETURNS uuid LANGUAGE plpgsql AS $$
DECLARE
  emb_id uuid;
BEGIN
  SELECT id INTO emb_id FROM public.embeddings WHERE vector_id = vector_id_param LIMIT 1;
  IF emb_id IS NOT NULL THEN
    UPDATE public.embeddings
    SET document_id = doc_id, segment_id = seg_id, pinecone_namespace = pinecone_ns, dims = dims, metadata = meta, created_at = now()
    WHERE id = emb_id;
    RETURN emb_id;
  ELSE
    INSERT INTO public.embeddings(document_id, segment_id, vector_id, pinecone_namespace, dims, metadata)
    VALUES (doc_id, seg_id, vector_id_param, pinecone_ns, dims, meta)
    RETURNING id INTO emb_id;
    RETURN emb_id;
  END IF;
END;
$$;

-- ============================================================================
-- 10. ROW LEVEL SECURITY (RLS) POLICIES (NON-RECURSIVE)
-- ============================================================================

-- Enable RLS across tables
ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.document_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.entities ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.embeddings ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.document_chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chat_conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.chat_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notification_preferences ENABLE ROW LEVEL SECURITY;

-- 10.1 Users table policies (strictly non-recursive)
DROP POLICY IF EXISTS users_select_all ON public.users;
DROP POLICY IF EXISTS users_select_own ON public.users;
DROP POLICY IF EXISTS users_insert_own ON public.users;
DROP POLICY IF EXISTS users_update_own ON public.users;
DROP POLICY IF EXISTS users_admin_all ON public.users;

-- Any authenticated user can read user directory
CREATE POLICY users_select_auth ON public.users
  FOR SELECT USING (auth.uid() IS NOT NULL);

-- Users can insert their own profile upon signup
CREATE POLICY users_insert_own ON public.users
  FOR INSERT WITH CHECK (id = auth.uid());

-- Users can update their own profile
CREATE POLICY users_update_own ON public.users
  FOR UPDATE USING (id = auth.uid()) WITH CHECK (id = auth.uid());

-- 10.2 Documents table policies
DROP POLICY IF EXISTS documents_insert_authenticated ON public.documents;
DROP POLICY IF EXISTS documents_select_owner ON public.documents;
DROP POLICY IF EXISTS documents_update_owner ON public.documents;
DROP POLICY IF EXISTS documents_admins ON public.documents;

CREATE POLICY documents_select_all ON public.documents
  FOR SELECT USING (auth.uid() IS NOT NULL);

CREATE POLICY documents_insert_auth ON public.documents
  FOR INSERT WITH CHECK (auth.uid() IS NOT NULL);

CREATE POLICY documents_update_auth ON public.documents
  FOR UPDATE USING (auth.uid() IS NOT NULL);

-- 10.3 Document Versions policies
DROP POLICY IF EXISTS document_versions_select ON public.document_versions;
DROP POLICY IF EXISTS document_versions_insert ON public.document_versions;

CREATE POLICY document_versions_select ON public.document_versions
  FOR SELECT USING (auth.uid() IS NOT NULL);

CREATE POLICY document_versions_insert ON public.document_versions
  FOR INSERT WITH CHECK (auth.uid() IS NOT NULL);

-- 10.4 Entities & Embeddings policies
DROP POLICY IF EXISTS entities_select_all ON public.entities;
DROP POLICY IF EXISTS embeddings_select_all ON public.embeddings;
DROP POLICY IF EXISTS document_chunks_select_all ON public.document_chunks;

CREATE POLICY entities_select_all ON public.entities
  FOR SELECT USING (auth.uid() IS NOT NULL);

CREATE POLICY embeddings_select_all ON public.embeddings
  FOR SELECT USING (auth.uid() IS NOT NULL);

CREATE POLICY document_chunks_select_all ON public.document_chunks
  FOR SELECT USING (auth.uid() IS NOT NULL);

-- 10.5 Chat conversations & messages policies
DROP POLICY IF EXISTS chat_conversations_owner ON public.chat_conversations;
DROP POLICY IF EXISTS chat_messages_owner ON public.chat_messages;

CREATE POLICY chat_conversations_owner ON public.chat_conversations
  FOR ALL USING (user_id = auth.uid());

CREATE POLICY chat_messages_owner ON public.chat_messages
  FOR ALL USING (
    EXISTS (
      SELECT 1 FROM public.chat_conversations c
      WHERE c.id = chat_messages.conversation_id AND c.user_id = auth.uid()
    )
  );

-- 10.6 Notifications & Preferences policies
DROP POLICY IF EXISTS notifications_owner ON public.notifications;
DROP POLICY IF EXISTS notification_preferences_owner ON public.notification_preferences;

CREATE POLICY notifications_owner ON public.notifications
  FOR ALL USING (user_id = auth.uid());

CREATE POLICY notification_preferences_owner ON public.notification_preferences
  FOR ALL USING (user_id = auth.uid());

-- ============================================================================
-- 11. DEFAULT WORKFLOW THRESHOLDS DATA
-- ============================================================================
INSERT INTO public.workflow_thresholds (category, department, from_status, to_status, max_hours, inactivity_hours) VALUES
('OPERATIONAL', NULL, 'UPLOADING', 'PROCESSING', 2, 1),
('OPERATIONAL', NULL, 'PROCESSING', 'COMPLETED', 24, 8),
('ADMINISTRATIVE', NULL, 'UPLOADING', 'PROCESSING', 4, 2),
('ADMINISTRATIVE', NULL, 'PROCESSING', 'COMPLETED', 48, 12),
('SAFETY', NULL, 'UPLOADING', 'PROCESSING', 1, 1),
('SAFETY', NULL, 'PROCESSING', 'COMPLETED', 12, 4),
('MAINTENANCE', NULL, 'UPLOADING', 'PROCESSING', 6, 2),
('MAINTENANCE', NULL, 'PROCESSING', 'COMPLETED', 72, 24),
('ENGINEERING', NULL, 'UPLOADING', 'PROCESSING', 8, 4),
('ENGINEERING', NULL, 'PROCESSING', 'COMPLETED', 96, 24)
ON CONFLICT (category, department, priority_level, from_status, to_status) DO NOTHING;

-- ============================================================================
-- 12. DEMO USERS SEEDING (Password for all: Demo@123)
-- ============================================================================
DO $$
DECLARE
  rec RECORD;
  usr_id UUID;
  users_data JSONB := '[
    {"email": "admin@kmrl.gov.in", "name": "System Admin", "role": "admin", "department": "IT", "emp_id": "KMRL-ADMIN-001", "designation": "System Administrator"},
    {"email": "md@kmrl.gov.in", "name": "Dr. Rajesh Kumar", "role": "manager", "department": "ADMINISTRATION", "emp_id": "KMRL-EXEC-001", "designation": "Managing Director"},
    {"email": "engg.manager@kmrl.gov.in", "name": "Arun Menon", "role": "manager", "department": "ENGINEERING", "emp_id": "KMRL-2019-0142", "designation": "Chief Engineer - Civil"},
    {"email": "safety@kmrl.gov.in", "name": "Priya Nair", "role": "officer", "department": "SAFETY", "emp_id": "KMRL-2020-0087", "designation": "Safety Officer"},
    {"email": "finance.manager@kmrl.gov.in", "name": "Deepika Sharma", "role": "manager", "department": "FINANCE", "emp_id": "KMRL-2018-0034", "designation": "Finance Manager"},
    {"email": "ops.staff@kmrl.gov.in", "name": "Vikram Singh", "role": "staff", "department": "OPERATIONS", "emp_id": "KMRL-2021-0156", "designation": "Operations Supervisor"},
    {"email": "maint.staff@kmrl.gov.in", "name": "Suresh Kumar", "role": "staff", "department": "MAINTENANCE", "emp_id": "KMRL-2022-0201", "designation": "Maintenance Technician"},
    {"email": "hr@kmrl.gov.in", "name": "Anjali Menon", "role": "officer", "department": "HR", "emp_id": "KMRL-2019-0098", "designation": "HR Officer"},
    {"email": "legal@kmrl.gov.in", "name": "Adv. Ramesh Pillai", "role": "officer", "department": "LEGAL", "emp_id": "KMRL-2017-0012", "designation": "Legal Advisor"},
    {"email": "viewer@kmrl.gov.in", "name": "Guest User", "role": "viewer", "department": "ADMINISTRATION", "emp_id": "KMRL-GUEST-001", "designation": "Guest Viewer"}
  ]'::jsonb;
BEGIN
  FOR rec IN SELECT * FROM jsonb_array_elements(users_data)
  LOOP
    -- 1. Create or find in auth.users
    SELECT id INTO usr_id FROM auth.users WHERE email = (rec.value->>'email');
    
    IF usr_id IS NULL THEN
      usr_id := gen_random_uuid();
      INSERT INTO auth.users (
        id, instance_id, email, encrypted_password, email_confirmed_at,
        created_at, updated_at, raw_app_meta_data, raw_user_meta_data,
        is_super_admin, role, aud, confirmation_token, recovery_token, email_change_token_new, email_change
      ) VALUES (
        usr_id,
        '00000000-0000-0000-0000-000000000000',
        rec.value->>'email',
        crypt('Demo@123', gen_salt('bf')),
        now(), now(), now(),
        jsonb_build_object('provider', 'email', 'providers', jsonb_build_array('email'), 'role', rec.value->>'role'),
        jsonb_build_object('name', rec.value->>'name', 'role', rec.value->>'role', 'department', rec.value->>'department'),
        false, 'authenticated', 'authenticated', '', '', '', ''
      );
    END IF;

    -- 2. Upsert in public.users
    INSERT INTO public.users (
      id, email, name, employee_id, role, department, designation, status
    ) VALUES (
      usr_id,
      rec.value->>'email',
      rec.value->>'name',
      rec.value->>'emp_id',
      rec.value->>'role',
      rec.value->>'department',
      rec.value->>'designation',
      'active'
    ) ON CONFLICT (id) DO UPDATE SET
      name = EXCLUDED.name,
      employee_id = EXCLUDED.employee_id,
      role = EXCLUDED.role,
      department = EXCLUDED.department,
      designation = EXCLUDED.designation,
      status = 'active';

    -- 3. Create default notification preferences
    INSERT INTO public.notification_preferences (user_id)
    VALUES (usr_id)
    ON CONFLICT (user_id) DO NOTHING;

  END LOOP;
END $$;

-- ============================================================================
-- 13. RECORD MIGRATION COMPLETION
-- ============================================================================
INSERT INTO public.migration_history (version, description, checksum)
VALUES (
  '000_master_setup',
  'Consolidated master migration script creating full DataTrack schema, RAG tables, notifications, triggers, non-recursive RLS, and demo users.',
  'sha256:' || encode(digest('000_complete_datatrack_master_setup', 'sha256'), 'hex')
)
ON CONFLICT (version) DO UPDATE SET applied_at = now();

COMMIT;
