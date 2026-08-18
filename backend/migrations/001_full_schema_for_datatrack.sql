-- File: backend/migrations/001_full_schema_for_datatrack.sql
-- Description: Full DataTrack schema (documents, versions, entities, embeddings, processing columns, triggers, indexes, RLS)
-- Generated for DataTrack / KMRL project (aligns with services and processing results)
-- Date: 2025-12-03

BEGIN;

-- =========================
-- 0. EXTENSIONS
-- =========================
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS btree_gin;

-- =========================
-- 1. MIGRATION HISTORY
-- =========================
CREATE TABLE IF NOT EXISTS public.migration_history (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  version text NOT NULL UNIQUE,
  description text,
  checksum text,
  applied_at timestamptz NOT NULL DEFAULT now(),
  applied_by text DEFAULT current_user
);

-- =========================
-- 2. MAIN TABLES: documents & document_versions
-- =========================
CREATE TABLE IF NOT EXISTS public.documents (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),

  -- multi-tenant (optional)
  tenant_id uuid,

  -- file and user metadata (kept in sync with code expectations)
  filename text,
  title text,
  description text,
  content_type text,
  file_size bigint,
  s3_key text, -- storage key/path in Supabase Storage

  -- ownership + audit
  created_by uuid REFERENCES auth.users(id) ON DELETE SET NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),

  -- processing status + classification
  status text NOT NULL DEFAULT 'UPLOADING', -- UPLOADING, PROCESSING, COMPLETED, FAILED
  language text, -- 'en', 'ml', ...
  category text,
  subcategory text,
  priority integer, -- 1..10
  confidence numeric, -- aggregate confidence

  -- processing outputs (explicit JSONB columns)
  extracted_text text, -- plain extracted text (searchable)
  ocr_result jsonb DEFAULT '{}'::jsonb, -- raw OCR output + meta
  classification_result jsonb DEFAULT '{}'::jsonb,
  extraction_result jsonb DEFAULT '{}'::jsonb, -- entity-extraction full output
  priority_result jsonb DEFAULT '{}'::jsonb, -- priority scoring details
  summary_result jsonb DEFAULT '{}'::jsonb, -- summarization output

  -- optional diagnostics
  error_message text,

  summary text,
  metadata jsonb DEFAULT '{}'::jsonb, -- general flexible LLM/processing metadata

  -- current version pointer
  current_version_id uuid,

  UNIQUE (tenant_id, id)
);

-- Document versions: each uploaded file (keeps history)
CREATE TABLE IF NOT EXISTS public.document_versions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  document_id uuid REFERENCES public.documents(id) ON DELETE CASCADE,
  storage_path text NOT NULL, -- e.g. uploads/{tenant}/{docid}/{filename} or s3 key / supabase path
  s3_key text, -- duplicate path for convenience
  storage_provider text NOT NULL DEFAULT 'supabase',
  sha256 text,
  mime_type text,
  size_bytes bigint,
  uploaded_at timestamptz NOT NULL DEFAULT now(),
  uploader_id uuid REFERENCES auth.users(id) ON DELETE SET NULL,
  metadata jsonb DEFAULT '{}'::jsonb
);

-- =========================
-- 3. ENTITIES (structured extraction)
-- =========================
CREATE TABLE IF NOT EXISTS public.entities (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  document_id uuid REFERENCES public.documents(id) ON DELETE CASCADE,
  entity_type text NOT NULL, -- date, amount, person, org, location, deadline, etc.
  entity_value text NOT NULL,
  value_normalized text,
  confidence numeric,
  span jsonb, -- { "start": 123, "end": 145, "text": "..." }
  raw jsonb, -- raw LLM/NER snippet
  created_at timestamptz NOT NULL DEFAULT now()
);

-- =========================
-- 4. EMBEDDINGS (vector metadata)
-- =========================
CREATE TABLE IF NOT EXISTS public.embeddings (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  document_id uuid REFERENCES public.documents(id) ON DELETE CASCADE,
  segment_id text,
  vector_id text,
  pinecone_namespace text,
  dims integer,
  created_at timestamptz NOT NULL DEFAULT now(),
  metadata jsonb DEFAULT '{}'::jsonb
);

-- =========================
-- 5. FILE HASHES (dedupe)
-- =========================
CREATE TABLE IF NOT EXISTS public.file_hashes (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  sha256 text UNIQUE NOT NULL,
  document_id uuid REFERENCES public.documents(id) ON DELETE SET NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

-- =========================
-- 6. PERMISSIONS (optional)
-- =========================
CREATE TABLE IF NOT EXISTS public.permissions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  role_name text NOT NULL,
  resource text NOT NULL,
  actions text[],
  condition jsonb DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);

-- =========================
-- 7. TRIGGERS & FUNCTIONS
-- =========================

-- set_current_version: when a document_versions row is inserted, update documents.current_version_id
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

-- update_modified_column: keep updated_at current on document updates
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

-- upsert_embedding utility function
DROP FUNCTION IF EXISTS public.upsert_embedding(uuid, text, text, text, integer, jsonb);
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

-- =========================
-- 8. INDEXES
-- =========================
CREATE INDEX IF NOT EXISTS idx_documents_status ON public.documents (status);
CREATE INDEX IF NOT EXISTS idx_documents_created_at ON public.documents (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_documents_category ON public.documents (category);
CREATE INDEX IF NOT EXISTS idx_documents_priority ON public.documents (priority);
CREATE INDEX IF NOT EXISTS idx_documents_created_by ON public.documents (created_by);

-- text search index for extracted_text (optional simple tsvector index)
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE tablename='documents' AND indexname='idx_documents_extracted_text') THEN
    CREATE INDEX idx_documents_extracted_text ON public.documents USING gin (to_tsvector('simple', coalesce(extracted_text, '')));
  END IF;
END$$;

CREATE INDEX IF NOT EXISTS idx_document_versions_document_id ON public.document_versions (document_id);
CREATE INDEX IF NOT EXISTS idx_document_versions_storage_path ON public.document_versions (storage_path text_pattern_ops);
CREATE INDEX IF NOT EXISTS idx_document_versions_uploaded_at ON public.document_versions (uploaded_at DESC);

CREATE INDEX IF NOT EXISTS idx_entities_document_id ON public.entities (document_id);
CREATE INDEX IF NOT EXISTS idx_entities_type ON public.entities (entity_type);
CREATE INDEX IF NOT EXISTS idx_entities_value ON public.entities (entity_value);

CREATE INDEX IF NOT EXISTS idx_embeddings_document_id ON public.embeddings (document_id);
CREATE INDEX IF NOT EXISTS idx_embeddings_vector_id ON public.embeddings (vector_id);

CREATE INDEX IF NOT EXISTS idx_file_hashes_sha256 ON public.file_hashes (sha256);
CREATE INDEX IF NOT EXISTS idx_permissions_role_name ON public.permissions (role_name);

-- =========================
-- 9. VIEWS
-- =========================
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

-- =========================
-- 10. RLS POLICIES
-- =========================

-- Enable RLS on important tables
ALTER TABLE public.documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.document_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.entities ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.embeddings ENABLE ROW LEVEL SECURITY;

-- Documents INSERT: only authenticated users may insert their own created_by (service role bypasses)
DROP POLICY IF EXISTS documents_insert_authenticated ON public.documents;
CREATE POLICY documents_insert_authenticated ON public.documents
  FOR INSERT
  WITH CHECK (auth.uid() IS NOT NULL AND created_by = auth.uid());

-- Documents SELECT: owner sees their docs
DROP POLICY IF EXISTS documents_select_owner ON public.documents;
CREATE POLICY documents_select_owner ON public.documents
  FOR SELECT
  USING (created_by = auth.uid());

-- Documents UPDATE: owner can update their docs (and keep created_by same)
DROP POLICY IF EXISTS documents_update_owner ON public.documents;
CREATE POLICY documents_update_owner ON public.documents
  FOR UPDATE
  USING (created_by = auth.uid())
  WITH CHECK (created_by = auth.uid());

-- Admins policy (role-based in JWT claims)
DROP POLICY IF EXISTS documents_admins ON public.documents;
CREATE POLICY documents_admins ON public.documents
  FOR ALL
  USING (
    COALESCE(current_setting('request.jwt.claims', true)::json->>'role','') = 'admin'
  )
  WITH CHECK (
    COALESCE(current_setting('request.jwt.claims', true)::json->>'role','') = 'admin'
  );

-- Document_versions SELECT: owner may select via linked document
DROP POLICY IF EXISTS document_versions_select_owner ON public.document_versions;
CREATE POLICY document_versions_select_owner ON public.document_versions
  FOR SELECT
  USING (
    EXISTS (
      SELECT 1 FROM public.documents d
      WHERE d.id = public.document_versions.document_id AND d.created_by = auth.uid()
    )
  );

-- Document_versions INSERT: owner may insert for their document
DROP POLICY IF EXISTS document_versions_insert_owner ON public.document_versions;
CREATE POLICY document_versions_insert_owner ON public.document_versions
  FOR INSERT
  WITH CHECK (
    auth.uid() IS NOT NULL AND
    EXISTS (
      SELECT 1 FROM public.documents d
      WHERE d.id = public.document_versions.document_id AND d.created_by = auth.uid()
    )
  );

-- Entities SELECT policy (owner)
DROP POLICY IF EXISTS entities_select_owner ON public.entities;
CREATE POLICY entities_select_owner ON public.entities
  FOR SELECT
  USING (
    EXISTS (
      SELECT 1 FROM public.documents d
      WHERE d.id = public.entities.document_id AND d.created_by = auth.uid()
    )
  );

-- Embeddings SELECT policy (owner)
DROP POLICY IF EXISTS embeddings_select_owner ON public.embeddings;
CREATE POLICY embeddings_select_owner ON public.embeddings
  FOR SELECT
  USING (
    EXISTS (
      SELECT 1 FROM public.documents d
      WHERE d.id = public.embeddings.document_id AND d.created_by = auth.uid()
    )
  );

-- =========================
-- 11. MIGRATION HISTORY RECORD
-- =========================
INSERT INTO public.migration_history (version, description, checksum)
VALUES (
  '001_full_schema_for_datatrack',
  'Full DataTrack schema including processing columns (ocr_result, classification_result, extraction_result, priority_result, summary_result, extracted_text and file metadata) and RLS.',
  'sha256:' || encode(digest('001_full_schema_for_datatrack_2025_12_03', 'sha256'), 'hex')
)
ON CONFLICT (version) DO NOTHING;

COMMIT;
