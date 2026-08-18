-- Migration: Add Users Table and RBAC System (Simplified)
-- Description: Create minimal users profile table and seed KMRL demo users
-- Date: 2025-12-08

BEGIN;

-- =========================
-- 1. USERS TABLE (MINIMAL)
-- =========================

CREATE TABLE IF NOT EXISTS public.users (
  -- Core fields
  id uuid PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  email text UNIQUE NOT NULL,
  name text NOT NULL,

  -- Role & Department (simple text fields - no enums)
  role text NOT NULL DEFAULT 'staff', -- admin, manager, officer, staff, viewer
  department text NOT NULL DEFAULT 'ADMINISTRATION', -- OPERATIONS, ENGINEERING, FINANCE, SAFETY, HR, IT, LEGAL, ADMINISTRATION, MAINTENANCE

  -- Optional fields
  employee_id text UNIQUE,
  designation text,
  phone text,
  avatar_url text,

  -- Status
  status text NOT NULL DEFAULT 'active', -- active, inactive

  -- Timestamps
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  last_login_at timestamptz
);

-- =========================
-- 2. MIGRATE EXISTING AUTH USERS TO PUBLIC.USERS
-- =========================

-- Copy all existing auth.users to public.users (preserve existing data)
INSERT INTO public.users (id, email, name, role, department, status)
SELECT
  au.id,
  au.email,
  COALESCE(au.raw_user_meta_data->>'name', split_part(au.email, '@', 1)),
  COALESCE(au.raw_user_meta_data->>'role', 'staff'),
  COALESCE(au.raw_user_meta_data->>'department', 'ADMINISTRATION'),
  'active'
FROM auth.users au
ON CONFLICT (id) DO NOTHING;

-- =========================
-- 3. CLEAN UP ORPHANED DOCUMENT REFERENCES
-- =========================

-- Set created_by to NULL for documents where the user doesn't exist in auth.users
UPDATE public.documents
SET created_by = NULL
WHERE created_by IS NOT NULL
  AND NOT EXISTS (
    SELECT 1 FROM auth.users WHERE auth.users.id = documents.created_by
  );

-- Set uploader_id to NULL for document_versions where the user doesn't exist
UPDATE public.document_versions
SET uploader_id = NULL
WHERE uploader_id IS NOT NULL
  AND NOT EXISTS (
    SELECT 1 FROM auth.users WHERE auth.users.id = document_versions.uploader_id
  );

-- =========================
-- 4. INDEXES
-- =========================

CREATE INDEX IF NOT EXISTS idx_users_email ON public.users(email);
CREATE INDEX IF NOT EXISTS idx_users_role ON public.users(role);
CREATE INDEX IF NOT EXISTS idx_users_department ON public.users(department);
CREATE INDEX IF NOT EXISTS idx_users_status ON public.users(status);

-- =========================
-- 5. TRIGGERS
-- =========================

-- Auto-update updated_at
CREATE OR REPLACE FUNCTION update_user_updated_at()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_users_updated_at ON public.users;
CREATE TRIGGER trg_users_updated_at
BEFORE UPDATE ON public.users
FOR EACH ROW
EXECUTE FUNCTION update_user_updated_at();

-- Auto-create user profile from Supabase auth
CREATE OR REPLACE FUNCTION handle_new_user()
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
  ON CONFLICT (id) DO NOTHING;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
AFTER INSERT ON auth.users
FOR EACH ROW
EXECUTE FUNCTION handle_new_user();

-- =========================
-- 6. ROW LEVEL SECURITY (SIMPLE)
-- =========================

ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;

-- Users can view their own profile
DROP POLICY IF EXISTS users_select_own ON public.users;
CREATE POLICY users_select_own ON public.users
  FOR SELECT
  USING (auth.uid() = id);

-- Users can view all users (simplified for demo)
DROP POLICY IF EXISTS users_select_all ON public.users;
CREATE POLICY users_select_all ON public.users
  FOR SELECT
  USING (auth.uid() IS NOT NULL);

-- Users can update their own profile (except role/department)
DROP POLICY IF EXISTS users_update_own ON public.users;
CREATE POLICY users_update_own ON public.users
  FOR UPDATE
  USING (auth.uid() = id)
  WITH CHECK (
    auth.uid() = id AND
    role = (SELECT role FROM public.users WHERE id = auth.uid()) AND
    department = (SELECT department FROM public.users WHERE id = auth.uid())
  );

-- Admins can do everything
DROP POLICY IF EXISTS users_admin_all ON public.users;
CREATE POLICY users_admin_all ON public.users
  FOR ALL
  USING (
    EXISTS (
      SELECT 1 FROM public.users
      WHERE id = auth.uid() AND role = 'admin'
    )
  );

-- =========================
-- 7. UPDATE DOCUMENTS TABLE FK
-- =========================

-- Drop old foreign key constraint
ALTER TABLE public.documents DROP CONSTRAINT IF EXISTS documents_created_by_fkey;

-- Add new foreign key to public.users (NOT VALID to skip existing data check)
ALTER TABLE public.documents
  ADD CONSTRAINT documents_created_by_fkey
  FOREIGN KEY (created_by)
  REFERENCES public.users(id)
  ON DELETE SET NULL
  NOT VALID;

-- Validate the constraint (this will succeed now that orphaned rows are cleaned)
ALTER TABLE public.documents VALIDATE CONSTRAINT documents_created_by_fkey;

-- Update document_versions table as well
ALTER TABLE public.document_versions DROP CONSTRAINT IF EXISTS document_versions_uploader_id_fkey;

ALTER TABLE public.document_versions
  ADD CONSTRAINT document_versions_uploader_id_fkey
  FOREIGN KEY (uploader_id)
  REFERENCES public.users(id)
  ON DELETE SET NULL
  NOT VALID;

ALTER TABLE public.document_versions VALIDATE CONSTRAINT document_versions_uploader_id_fkey;

-- =========================
-- 8. HELPER VIEW (OPTIONAL)
-- =========================

CREATE OR REPLACE VIEW v_user_profiles AS
SELECT
  id,
  email,
  name,
  employee_id,
  role,
  department,
  designation,
  phone,
  avatar_url,
  status,
  created_at,
  updated_at,
  last_login_at
FROM public.users
WHERE status = 'active';

-- =========================
-- 9. MIGRATION HISTORY
-- =========================

INSERT INTO public.migration_history (version, description, checksum)
VALUES (
  '003_add_users_and_rbac',
  'Add users table, migrate existing auth users, clean orphaned refs, and update foreign keys',
  'sha256:' || encode(digest('003_add_users_rbac_cleaned', 'sha256'), 'hex')
)
ON CONFLICT (version) DO NOTHING;

COMMIT;
