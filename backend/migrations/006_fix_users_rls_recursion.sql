-- Migration: Fix infinite recursion in users table RLS policies
-- Issue: RLS policies are causing infinite recursion when querying users table
-- Solution: Simplify policies to avoid recursive checks
-- Date: 2025-12-09

BEGIN;

-- Drop existing problematic policies
DROP POLICY IF EXISTS users_select_own ON public.users;
DROP POLICY IF EXISTS users_select_all ON public.users;
DROP POLICY IF EXISTS users_select_admin ON public.users;
DROP POLICY IF EXISTS users_insert_own ON public.users;
DROP POLICY IF EXISTS users_update_own ON public.users;
DROP POLICY IF EXISTS users_update_admin ON public.users;
DROP POLICY IF EXISTS users_admin_all ON public.users;

-- Create simplified policies without recursion

-- Allow users to select their own profile
CREATE POLICY users_select_own ON public.users
  FOR SELECT
  USING (id = auth.uid());

-- Allow admins to select all users (without recursive user check)
CREATE POLICY users_select_admin ON public.users
  FOR SELECT
  USING (
    EXISTS (
      SELECT 1 FROM auth.users au
      WHERE au.id = auth.uid()
      AND (
        au.raw_user_meta_data->>'role' = 'admin'
        OR au.raw_app_meta_data->>'role' = 'admin'
      )
    )
  );

-- Allow authenticated users to insert their own profile during signup
CREATE POLICY users_insert_own ON public.users
  FOR INSERT
  WITH CHECK (id = auth.uid());

-- Allow users to update their own profile
CREATE POLICY users_update_own ON public.users
  FOR UPDATE
  USING (id = auth.uid())
  WITH CHECK (id = auth.uid());

-- Allow admins to update any user
CREATE POLICY users_update_admin ON public.users
  FOR UPDATE
  USING (
    EXISTS (
      SELECT 1 FROM auth.users au
      WHERE au.id = auth.uid()
      AND (
        au.raw_user_meta_data->>'role' = 'admin'
        OR au.raw_app_meta_data->>'role' = 'admin'
      )
    )
  );

-- Add migration history
INSERT INTO public.migration_history (version, description, checksum)
VALUES (
  '006_fix_users_rls_recursion',
  'Fix infinite recursion in users table RLS policies',
  'sha256:' || encode(digest('006_fix_users_rls_recursion', 'sha256'), 'hex')
)
ON CONFLICT (version) DO NOTHING;

COMMIT;

-- Verification query (run separately)
-- SELECT * FROM public.users WHERE id = auth.uid();
