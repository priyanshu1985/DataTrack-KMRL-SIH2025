-- Migration: Seed KMRL Demo Users
-- Description: Create demo users in auth.users and update their profiles
-- Date: 2025-12-08
-- Note: This uses pgcrypto extension for password hashing

BEGIN;

-- =========================
-- 1. CREATE DEMO USERS IN AUTH.USERS
-- =========================
-- Password for all demo users: "Demo@123"
-- Using crypt() for password hashing (Supabase compatible)

-- Helper: Create user function (simplified for demo)
CREATE OR REPLACE FUNCTION create_auth_user(
  user_email text,
  user_password text,
  user_name text DEFAULT NULL
)
RETURNS uuid
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
  new_user_id uuid;
  encrypted_pw text;
BEGIN
  -- Check if user already exists
  SELECT id INTO new_user_id FROM auth.users WHERE email = user_email;

  IF new_user_id IS NOT NULL THEN
    RAISE NOTICE 'User % already exists with ID %', user_email, new_user_id;
    RETURN new_user_id;
  END IF;

  -- Generate new UUID
  new_user_id := gen_random_uuid();

  -- Encrypt password (Supabase uses bcrypt, this is simplified)
  encrypted_pw := crypt(user_password, gen_salt('bf'));

  -- Insert into auth.users
  INSERT INTO auth.users (
    id,
    instance_id,
    email,
    encrypted_password,
    email_confirmed_at,
    created_at,
    updated_at,
    raw_app_meta_data,
    raw_user_meta_data,
    is_super_admin,
    role,
    aud,
    confirmation_token,
    recovery_token,
    email_change_token_new,
    email_change
  ) VALUES (
    new_user_id,
    '00000000-0000-0000-0000-000000000000',
    user_email,
    encrypted_pw,
    now(),
    now(),
    now(),
    '{"provider":"email","providers":["email"]}'::jsonb,
    COALESCE(jsonb_build_object('name', user_name), '{}'::jsonb),
    false,
    'authenticated',
    'authenticated',
    '',
    '',
    '',
    ''
  );

  RAISE NOTICE 'Created user % with ID %', user_email, new_user_id;
  RETURN new_user_id;

EXCEPTION
  WHEN OTHERS THEN
    RAISE NOTICE 'Error creating user %: %', user_email, SQLERRM;
    RETURN NULL;
END;
$$;

-- =========================
-- 2. CREATE DEMO USERS
-- =========================

-- Admin
SELECT create_auth_user('admin@kmrl.gov.in', 'Demo@123', 'System Admin');

-- Managing Director
SELECT create_auth_user('md@kmrl.gov.in', 'Demo@123', 'Dr. Rajesh Kumar');

-- Engineering Manager
SELECT create_auth_user('engg.manager@kmrl.gov.in', 'Demo@123', 'Arun Menon');

-- Safety Officer
SELECT create_auth_user('safety@kmrl.gov.in', 'Demo@123', 'Priya Nair');

-- Finance Manager
SELECT create_auth_user('finance.manager@kmrl.gov.in', 'Demo@123', 'Deepika Sharma');

-- Operations Staff
SELECT create_auth_user('ops.staff@kmrl.gov.in', 'Demo@123', 'Vikram Singh');

-- Maintenance Staff
SELECT create_auth_user('maint.staff@kmrl.gov.in', 'Demo@123', 'Suresh Kumar');

-- HR Officer
SELECT create_auth_user('hr@kmrl.gov.in', 'Demo@123', 'Anjali Menon');

-- Legal Advisor
SELECT create_auth_user('legal@kmrl.gov.in', 'Demo@123', 'Adv. Ramesh Pillai');

-- Viewer
SELECT create_auth_user('viewer@kmrl.gov.in', 'Demo@123', 'Guest User');

-- =========================
-- 3. UPDATE PUBLIC.USERS PROFILES
-- =========================

-- Wait a moment for trigger to complete
SELECT pg_sleep(1);

-- Admin User
UPDATE public.users
SET
  name = 'System Admin',
  employee_id = 'KMRL-ADMIN-001',
  role = 'admin',
  department = 'IT',
  designation = 'System Administrator',
  phone = '+91-484-2206000',
  status = 'active'
WHERE email = 'admin@kmrl.gov.in';

-- Managing Director
UPDATE public.users
SET
  name = 'Dr. Rajesh Kumar',
  employee_id = 'KMRL-EXEC-001',
  role = 'manager',
  department = 'ADMINISTRATION',
  designation = 'Managing Director',
  phone = '+91-484-2206001',
  status = 'active'
WHERE email = 'md@kmrl.gov.in';

-- Engineering Manager
UPDATE public.users
SET
  name = 'Arun Menon',
  employee_id = 'KMRL-2019-0142',
  role = 'manager',
  department = 'ENGINEERING',
  designation = 'Chief Engineer - Civil',
  phone = '+91-484-2206020',
  status = 'active'
WHERE email = 'engg.manager@kmrl.gov.in';

-- Safety Officer
UPDATE public.users
SET
  name = 'Priya Nair',
  employee_id = 'KMRL-2020-0087',
  role = 'officer',
  department = 'SAFETY',
  designation = 'Safety Officer',
  phone = '+91-484-2206030',
  status = 'active'
WHERE email = 'safety@kmrl.gov.in';

-- Finance Manager
UPDATE public.users
SET
  name = 'Deepika Sharma',
  employee_id = 'KMRL-2018-0034',
  role = 'manager',
  department = 'FINANCE',
  designation = 'Finance Manager',
  phone = '+91-484-2206040',
  status = 'active'
WHERE email = 'finance.manager@kmrl.gov.in';

-- Operations Staff
UPDATE public.users
SET
  name = 'Vikram Singh',
  employee_id = 'KMRL-2021-0156',
  role = 'staff',
  department = 'OPERATIONS',
  designation = 'Operations Supervisor',
  phone = '+91-484-2206050',
  status = 'active'
WHERE email = 'ops.staff@kmrl.gov.in';

-- Maintenance Staff
UPDATE public.users
SET
  name = 'Suresh Kumar',
  employee_id = 'KMRL-2022-0201',
  role = 'staff',
  department = 'MAINTENANCE',
  designation = 'Maintenance Technician',
  phone = '+91-484-2206060',
  status = 'active'
WHERE email = 'maint.staff@kmrl.gov.in';

-- HR Officer
UPDATE public.users
SET
  name = 'Anjali Menon',
  employee_id = 'KMRL-2019-0098',
  role = 'officer',
  department = 'HR',
  designation = 'HR Officer',
  phone = '+91-484-2206070',
  status = 'active'
WHERE email = 'hr@kmrl.gov.in';

-- Legal Advisor
UPDATE public.users
SET
  name = 'Adv. Ramesh Pillai',
  employee_id = 'KMRL-2017-0012',
  role = 'officer',
  department = 'LEGAL',
  designation = 'Legal Advisor',
  phone = '+91-484-2206080',
  status = 'active'
WHERE email = 'legal@kmrl.gov.in';

-- Viewer (Guest)
UPDATE public.users
SET
  name = 'Guest User',
  employee_id = 'KMRL-GUEST-001',
  role = 'viewer',
  department = 'ADMINISTRATION',
  designation = 'Guest',
  status = 'active'
WHERE email = 'viewer@kmrl.gov.in';

-- =========================
-- 4. MIGRATION HISTORY
-- =========================

INSERT INTO public.migration_history (version, description, checksum)
VALUES (
  '004_add_new_users',
  'Seed KMRL demo users with auth and profile data',
  'sha256:' || encode(digest('004_add_new_users', 'sha256'), 'hex')
)
ON CONFLICT (version) DO NOTHING;

-- =========================
-- 5. VERIFY USERS
-- =========================

SELECT
  u.email,
  u.name,
  u.employee_id,
  u.role,
  u.department,
  u.designation,
  u.status,
  CASE WHEN au.id IS NOT NULL THEN 'Yes' ELSE 'No' END as auth_exists
FROM public.users u
LEFT JOIN auth.users au ON au.id = u.id
WHERE u.email LIKE '%@kmrl.gov.in'
ORDER BY
  CASE u.role
    WHEN 'admin' THEN 1
    WHEN 'manager' THEN 2
    WHEN 'officer' THEN 3
    WHEN 'staff' THEN 4
    WHEN 'viewer' THEN 5
  END,
  u.name;

-- Cleanup helper function
DROP FUNCTION IF EXISTS create_auth_user(text, text, text);

COMMIT;
