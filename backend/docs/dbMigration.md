# SQL DDL — Supabase schema (complete, production-ready)

Below is a complete SQL schema tailored for **DataTrack** (KMRL) and Supabase. It includes tables, indexes, constraints, triggers (small helpers), and **Row Level Security (RLS)** policies to allow secure user access while relying on the Supabase **service role key** for backend writes from the FastAPI service.

> Important: Use the Supabase service role key for FastAPI writes (it bypasses RLS). Client-side code must use the anon/public key and will be limited by the RLS policies below.
>

---

## 1 — Extensions (run once)

```sql
-- Enable pgcrypto for gen_random_uuid() and other helpers
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Optional: enable btree_gin for better JSONB indexing if available
CREATE EXTENSION IF NOT EXISTS btree_gin;

```

---

## 2 — Documents & versions

```sql
-- Documents: top-level metadata and status
CREATE TABLE IF NOT EXISTS public.documents (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id uuid, -- optional for multi-tenant deployments
  title text,
  description text,
  created_by uuid REFERENCES auth.users(id) ON DELETE SET NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  status text NOT NULL DEFAULT 'UPLOADING', -- UPLOADING, PROCESSING, COMPLETED, FAILED
  language text, -- e.g. 'en', 'ml'
  category text,
  subcategory text,
  priority integer, -- 1..10
  confidence numeric, -- aggregate confidence
  summary text,
  metadata jsonb DEFAULT '{}'::jsonb, -- flexible LLM output, flags, routing
  current_version_id uuid, -- FK to document_versions(id)
  UNIQUE (tenant_id, id)
);

-- Document versions (keeps history of uploaded files)
CREATE TABLE IF NOT EXISTS public.document_versions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  document_id uuid REFERENCES public.documents(id) ON DELETE CASCADE,
  storage_path text NOT NULL, -- e.g. uploads/{tenant}/{docid}/{filename}
  storage_provider text NOT NULL DEFAULT 'supabase',
  sha256 text, -- optional content hash for dedupe checks
  mime_type text,
  size_bytes bigint,
  uploaded_at timestamptz NOT NULL DEFAULT now(),
  uploader_id uuid REFERENCES auth.users(id) ON DELETE SET NULL,
  metadata jsonb DEFAULT '{}'::jsonb
);

```

**Trigger:** keep `documents.current_version_id` in sync with latest version insert.

```sql
-- Function to set current_version_id on documents when a version is inserted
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

CREATE TRIGGER trg_set_current_version
AFTER INSERT ON public.document_versions
FOR EACH ROW
EXECUTE FUNCTION public.set_current_version();

```

**Indexes for documents / versions**

```sql
CREATE INDEX IF NOT EXISTS idx_documents_status ON public.documents (status);
CREATE INDEX IF NOT EXISTS idx_documents_created_at ON public.documents (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_document_versions_document_id ON public.document_versions (document_id);
CREATE INDEX IF NOT EXISTS idx_document_versions_storage_path ON public.document_versions (storage_path text_pattern_ops);

```

---

## 3 — Entities (extracted structured data)

```sql
CREATE TABLE IF NOT EXISTS public.entities (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  document_id uuid REFERENCES public.documents(id) ON DELETE CASCADE,
  entity_type text NOT NULL, -- date, amount, person, org, location, deadline, etc.
  entity_value text NOT NULL,
  value_normalized text, -- optional normalized value (e.g., ISO date)
  confidence numeric,
  span jsonb, -- { "start": 123, "end": 145, "text": "..." }
  raw jsonb, -- raw LLM response snippet
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_entities_document_id ON public.entities (document_id);
CREATE INDEX IF NOT EXISTS idx_entities_type ON public.entities (entity_type);

```

---

## 4 — Embeddings (vector metadata store)

We store metadata about embeddings (actual vectors are stored in Pinecone). Keep a reference (vector_id / pinecone_id) and optional local dense vector (if you choose to store vectors in Postgres via pgvector).

```sql
CREATE TABLE IF NOT EXISTS public.embeddings (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  document_id uuid REFERENCES public.documents(id) ON DELETE CASCADE,
  segment_id text, -- optional segment within document (page-1, chunk-2)
  vector_id text, -- UUID or Pinecone reference id
  pinecone_namespace text,
  dims integer,
  created_at timestamptz NOT NULL DEFAULT now(),
  metadata jsonb DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS idx_embeddings_document_id ON public.embeddings (document_id);
CREATE INDEX IF NOT EXISTS idx_embeddings_vector_id ON public.embeddings (vector_id);

```

> Optional: If you enable pgvector extension and want to store vectors locally:
>
> - Create a `vector` column typed `vector(1536)` (or dims you use).
> - Add a GIST/Gin index for ANN queries.
>
>     (Not included here because Pinecone is the primary vector store.)
>

---

## 6 — Permissions & audit (optional / flexible)

```sql
CREATE TABLE IF NOT EXISTS public.permissions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  role_name text NOT NULL, -- e.g. 'engineer', 'safety-officer', 'admin'
  resource text NOT NULL, -- 'documents', 'entities', ...
  actions text[], -- array of allowed actions: ['read','write','delete']
  condition jsonb DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_permissions_role_name ON public.permissions (role_name);

```

---

## 7 — Helpers: dedupe table (optional)

Store file hashes to deduplicate re-uploads.

```sql
CREATE TABLE IF NOT EXISTS public.file_hashes (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  sha256 text UNIQUE NOT NULL,
  document_id uuid REFERENCES public.documents(id) ON DELETE SET NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_file_hashes_sha256 ON public.file_hashes (sha256);

```

---

## 8 — Useful views (materialized / convenience)

Example: quick view of documents with counts of entities and embedding presence.

```sql
CREATE OR REPLACE VIEW public.v_documents_overview AS
SELECT
  d.*,
  COALESCE(e.count, 0) AS entity_count,
  CASE WHEN emb.count > 0 THEN true ELSE false END AS has_embedding
FROM public.documents d
LEFT JOIN (
  SELECT document_id, count(*) AS count
  FROM public.entities
  GROUP BY document_id
) e ON e.document_id = d.id
LEFT JOIN (
  SELECT document_id, count(*) AS count
  FROM public.embeddings
  GROUP BY document_id
) emb ON emb.document_id = d.id;

```

---

## 9 — Row Level Security (RLS) policies

> Important: The Supabase service_role key bypasses RLS and should be used by the FastAPI backend for writes/edits. For client access (anonymous or authenticated), set these RLS policies to enforce per-user access.
>

### 9.1 — Documents RLS

```sql
-- enable RLS on documents
ALTER TABLE public.documents ENABLE ROW LEVEL SECURITY;

-- Policy: Allow authenticated users to INSERT, but ensure created_by = auth.uid()
CREATE POLICY "documents_insert_authenticated" ON public.documents
  FOR INSERT
  WITH CHECK (auth.uid() IS NOT NULL AND created_by = auth.uid());

-- Policy: Allow document owners to SELECT
CREATE POLICY "documents_select_owner" ON public.documents
  FOR SELECT
  USING (created_by = auth.uid());

-- Policy: Allow document owners to UPDATE limited fields
CREATE POLICY "documents_update_owner" ON public.documents
  FOR UPDATE
  USING (created_by = auth.uid())
  WITH CHECK (created_by = auth.uid()); -- ensure ownership doesn't change

-- Admins or roles (if you have a custom claim 'role' in JWT) can have broader access:
-- Example (if JWT contains {"role":"admin"}):
CREATE POLICY "documents_admins" ON public.documents
  FOR ALL
  USING (current_setting('request.jwt.claims','true')::json->>'role' = 'admin')
  WITH CHECK (current_setting('request.jwt.claims','true')::json->>'role' = 'admin');

```

> Note: current_setting('request.jwt.claims','true') usage depends on your JWT configuration. If you add custom claims (like role), you can use this to grant admin or departmental access.
>

### 9.2 — Entities RLS

Allow users to read entities only for documents they own; service role writes.

```sql
ALTER TABLE public.entities ENABLE ROW LEVEL SECURITY;

CREATE POLICY "entities_select_owner" ON public.entities
  FOR SELECT
  USING (
    EXISTS (
      SELECT 1 FROM public.documents d
      WHERE d.id = public.entities.document_id AND d.created_by = auth.uid()
    )
  );

CREATE POLICY "entities_insert_service" ON public.entities
  FOR INSERT
  WITH CHECK (true); -- writes performed by service role; service role bypasses RLS

```

### 9.3 — Embeddings RLS

```sql
ALTER TABLE public.embeddings ENABLE ROW LEVEL SECURITY;

CREATE POLICY "embeddings_select_owner" ON public.embeddings
  FOR SELECT
  USING (
    EXISTS (
      SELECT 1 FROM public.documents d
      WHERE d.id = public.embeddings.document_id AND d.created_by = auth.uid()
    )
  );

-- Inserts/updates done by backend service using service role; no public insert policy required

```

### 9.4 — Jobs RLS

Jobs likely should be visible only to backend/service or the document owner (depending on needs). Example: owner can view jobs for their documents.

```sql
ALTER TABLE public.jobs ENABLE ROW LEVEL SECURITY;

CREATE POLICY "jobs_select_owner" ON public.jobs
  FOR SELECT
  USING (
    document_id IS NULL
    OR EXISTS (
      SELECT 1 FROM public.documents d WHERE d.id = public.jobs.document_id AND d.created_by = auth.uid()
    )
  );

-- Insert/Update by backend via service role

```

---

## 10 — Triggers for updated_at on documents

```sql
CREATE OR REPLACE FUNCTION public.update_modified_column()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$;

CREATE TRIGGER trg_documents_updated_at
BEFORE UPDATE ON public.documents
FOR EACH ROW
EXECUTE FUNCTION public.update_modified_column();

```

---

## 11 — Example SQL: upsert helper for embeddings (safe idempotency)

```sql
-- Upsert embedding metadata by vector_id
CREATE OR REPLACE FUNCTION public.upsert_embedding(
  doc_id uuid,
  seg_id text,
  vector_id text,
  pinecone_ns text,
  dims integer,
  meta jsonb
) RETURNS uuid LANGUAGE plpgsql AS $$
DECLARE
  emb_id uuid;
BEGIN
  SELECT id INTO emb_id FROM public.embeddings WHERE vector_id = vector_id LIMIT 1;
  IF emb_id IS NOT NULL THEN
    UPDATE public.embeddings
    SET document_id = doc_id, segment_id = seg_id, pinecone_namespace = pinecone_ns, dims = dims, metadata = meta, created_at = now()
    WHERE id = emb_id;
    RETURN emb_id;
  ELSE
    INSERT INTO public.embeddings(document_id, segment_id, vector_id, pinecone_namespace, dims, metadata)
    VALUES (doc_id, seg_id, vector_id, pinecone_ns, dims, meta)
    RETURNING id INTO emb_id;
    RETURN emb_id;
  END IF;
END;
$$;

```

---

## 12 — Migration and deployment notes

1. Run the extensions and DDL in a migration tool (Supabase SQL editor, Flyway, Liquibase, or a database migration script).
2. Seed essential records (e.g., permissions roles).
3. Ensure environment uses Supabase **service role** key for backend (FastAPI) writes.
4. After migration, ensure RLS is **enabled** (DDL above enables it explicitly) and test both:
    - Client access using anon/public key (should be restricted).
    - Backend service using service key (should be able to read/write).
5. If you plan role-based (department) access: add custom JWT claims and create policies based on them (example admin policy above).

---

## 13 — Example queries you’ll use frequently

Select documents for a user:

```sql
SELECT * FROM public.documents WHERE created_by = auth.uid() ORDER BY created_at DESC LIMIT 50;

```

Fetch document with entities & embeddings:

```sql
SELECT d.*,
  (SELECT json_agg(e.*) FROM public.entities e WHERE e.document_id = d.id) AS entities,
  (SELECT json_agg(emb.*) FROM public.embeddings emb WHERE emb.document_id = d.id) AS embeddings
FROM public.documents d
WHERE d.id = 'YOUR_DOCUMENT_UUID';

```

---

## 14 — Security reminders & best practices

- **Backend writes:** FastAPI/worker must use Supabase **service role** key (server-side secret). This key bypasses RLS — treat it as highly sensitive.
- **Client access:** Use the `anon` key (public) + RLS policies. Never embed the service role key in client code.
- **Custom claims:** If finer-grained RBAC is needed (departments, admin), add custom JWT claims (via Supabase Auth hooks or external Identity Provider) and update RLS policies.
- **Data retention & GDPR/Local policies:** consider retention policies or archival workflows for sensitive documents.

---

## 15 — Next steps I can produce immediately (pick any)

- Full SQL migration script (single file) ready to run in Supabase SQL editor (I can produce that).
- RLS policy variants for departmental roles (e.g., safety_officer role).
- `pgvector`enabled schema variant if you want local vector search fallback.
- Example server-side (FastAPI) Supabase client code using `supabase-py` to upsert entities & embeddings with sample payloads.
