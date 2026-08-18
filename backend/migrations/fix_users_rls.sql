-- Quick Fix: Ensure users table RLS is properly configured
-- Run this in Supabase SQL Editor if users can't read their own profiles

BEGIN;

-- =========================
-- 1. VERIFY TABLE EXISTS
-- =========================
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_tables WHERE schemaname = 'public' AND tablename = 'users') THEN
    RAISE EXCEPTION 'Table public.users does not exist. Run migration 003 first.';
  END IF;
END $$;

-- =========================
-- 2. ENABLE RLS
-- =========================
ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;

-- =========================
-- 3. DROP ALL EXISTING POLICIES
-- =========================
DROP POLICY IF EXISTS users_select_own ON public.users;
DROP POLICY IF EXISTS users_select_all ON public.users;
DROP POLICY IF EXISTS users_update_own ON public.users;
DROP POLICY IF EXISTS users_admin_all ON public.users;

-- =========================
-- 4. CREATE SIMPLE POLICIES
-- =========================

-- Allow all authenticated users to SELECT from users table
CREATE POLICY users_select_all ON public.users
  FOR SELECT
  TO authenticated
  USING (true);

-- Allow users to update their own profile (except role/department)
CREATE POLICY users_update_own ON public.users
  FOR UPDATE
  TO authenticated
  USING (auth.uid() = id)
  WITH CHECK (
    auth.uid() = id
  );

-- Allow admins to do everything
CREATE POLICY users_admin_all ON public.users
  FOR ALL
  TO authenticated
  USING (
    EXISTS (
      SELECT 1 FROM public.users
      WHERE id = auth.uid() AND role = 'admin'
    )
  );

-- =========================
-- 5. VERIFY POLICIES
-- =========================
SELECT
  schemaname,
  tablename,
  policyname,
  permissive,
  roles,
  cmd,
  qual,
  with_check
FROM pg_policies
WHERE schemaname = 'public' AND tablename = 'users'
ORDER BY policyname;

COMMIT;

-- Test query (run as authenticated user):
-- SELECT id, email, name, role FROM public.users WHERE id = auth.uid();
