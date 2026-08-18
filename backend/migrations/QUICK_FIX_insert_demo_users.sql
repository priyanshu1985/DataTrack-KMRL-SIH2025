-- QUICK FIX: Insert demo users directly into public.users
-- Run this if migration 004 didn't work
-- This assumes the auth.users already exist (created via Supabase Dashboard or signup)

BEGIN;

-- =========================
-- DIRECT INSERT INTO PUBLIC.USERS
-- =========================
-- This will work if the users signed up via the frontend but don't have profiles yet

-- Admin
INSERT INTO public.users (id, email, name, employee_id, role, department, designation, phone, status)
SELECT
  au.id,
  'admin@kmrl.gov.in',
  'System Admin',
  'KMRL-ADMIN-001',
  'admin',
  'IT',
  'System Administrator',
  '+91-484-2206000',
  'active'
FROM auth.users au
WHERE au.email = 'admin@kmrl.gov.in'
ON CONFLICT (id)
DO UPDATE SET
  name = EXCLUDED.name,
  employee_id = EXCLUDED.employee_id,
  role = EXCLUDED.role,
  department = EXCLUDED.department,
  designation = EXCLUDED.designation,
  phone = EXCLUDED.phone,
  status = EXCLUDED.status;

-- Managing Director
INSERT INTO public.users (id, email, name, employee_id, role, department, designation, phone, status)
SELECT
  au.id,
  'md@kmrl.gov.in',
  'Dr. Rajesh Kumar',
  'KMRL-EXEC-001',
  'manager',
  'ADMINISTRATION',
  'Managing Director',
  '+91-484-2206001',
  'active'
FROM auth.users au
WHERE au.email = 'md@kmrl.gov.in'
ON CONFLICT (id)
DO UPDATE SET
  name = EXCLUDED.name,
  employee_id = EXCLUDED.employee_id,
  role = EXCLUDED.role,
  department = EXCLUDED.department,
  designation = EXCLUDED.designation,
  phone = EXCLUDED.phone,
  status = EXCLUDED.status;

-- Safety Officer
INSERT INTO public.users (id, email, name, employee_id, role, department, designation, phone, status)
SELECT
  au.id,
  'safety@kmrl.gov.in',
  'Priya Nair',
  'KMRL-2020-0087',
  'officer',
  'SAFETY',
  'Safety Officer',
  '+91-484-2206030',
  'active'
FROM auth.users au
WHERE au.email = 'safety@kmrl.gov.in'
ON CONFLICT (id)
DO UPDATE SET
  name = EXCLUDED.name,
  employee_id = EXCLUDED.employee_id,
  role = EXCLUDED.role,
  department = EXCLUDED.department,
  designation = EXCLUDED.designation,
  phone = EXCLUDED.phone,
  status = EXCLUDED.status;

-- Operations Staff
INSERT INTO public.users (id, email, name, employee_id, role, department, designation, phone, status)
SELECT
  au.id,
  'ops.staff@kmrl.gov.in',
  'Vikram Singh',
  'KMRL-2021-0156',
  'staff',
  'OPERATIONS',
  'Operations Supervisor',
  '+91-484-2206050',
  'active'
FROM auth.users au
WHERE au.email = 'ops.staff@kmrl.gov.in'
ON CONFLICT (id)
DO UPDATE SET
  name = EXCLUDED.name,
  employee_id = EXCLUDED.employee_id,
  role = EXCLUDED.role,
  department = EXCLUDED.department,
  designation = EXCLUDED.designation,
  phone = EXCLUDED.phone,
  status = EXCLUDED.status;

-- Maintenance Staff
INSERT INTO public.users (id, email, name, employee_id, role, department, designation, phone, status)
SELECT
  au.id,
  'maint.staff@kmrl.gov.in',
  'Suresh Kumar',
  'KMRL-2022-0201',
  'staff',
  'MAINTENANCE',
  'Maintenance Technician',
  '+91-484-2206060',
  'active'
FROM auth.users au
WHERE au.email = 'maint.staff@kmrl.gov.in'
ON CONFLICT (id)
DO UPDATE SET
  name = EXCLUDED.name,
  employee_id = EXCLUDED.employee_id,
  role = EXCLUDED.role,
  department = EXCLUDED.department,
  designation = EXCLUDED.designation,
  phone = EXCLUDED.phone,
  status = EXCLUDED.status;

-- Viewer
INSERT INTO public.users (id, email, name, employee_id, role, department, designation, status)
SELECT
  au.id,
  'viewer@kmrl.gov.in',
  'Guest User',
  'KMRL-GUEST-001',
  'viewer',
  'ADMINISTRATION',
  'Guest',
  'active'
FROM auth.users au
WHERE au.email = 'viewer@kmrl.gov.in'
ON CONFLICT (id)
DO UPDATE SET
  name = EXCLUDED.name,
  employee_id = EXCLUDED.employee_id,
  role = EXCLUDED.role,
  department = EXCLUDED.department,
  designation = EXCLUDED.designation,
  status = EXCLUDED.status;

COMMIT;

-- Verify the users were created
SELECT
  u.email,
  u.name,
  u.role,
  u.department,
  u.status,
  CASE WHEN au.id IS NOT NULL THEN 'Yes' ELSE 'No' END as has_auth
FROM public.users u
LEFT JOIN auth.users au ON au.id = u.id
WHERE u.email LIKE '%@kmrl.gov.in'
ORDER BY u.role, u.email;
