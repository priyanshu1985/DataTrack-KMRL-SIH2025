-- SQL Query to Get All User Details with Department Information
-- Generated for DataTrack KMRL System
-- Date: 2025-12-09

-- =========================
-- 1. ALL USERS WITH DEPARTMENTS
-- =========================
SELECT 
    u.id as user_id,
    u.email,
    u.name,
    u.employee_id,
    u.role,
    u.department,
    u.designation,
    u.phone,
    u.status,
    u.created_at,
    u.updated_at,
    u.last_login_at,
    -- Generate department ID based on department name
    CASE u.department
        WHEN 'OPERATIONS' THEN 'DEPT-001'
        WHEN 'ENGINEERING' THEN 'DEPT-002'
        WHEN 'FINANCE' THEN 'DEPT-003'
        WHEN 'SAFETY' THEN 'DEPT-004'
        WHEN 'HR' THEN 'DEPT-005'
        WHEN 'IT' THEN 'DEPT-006'
        WHEN 'LEGAL' THEN 'DEPT-007'
        WHEN 'ADMINISTRATION' THEN 'DEPT-008'
        WHEN 'MAINTENANCE' THEN 'DEPT-009'
        ELSE 'DEPT-999'
    END as department_id,
    -- Check if user has auth account
    CASE WHEN au.id IS NOT NULL THEN 'Active Auth' ELSE 'No Auth' END as auth_status,
    au.email_confirmed_at,
    au.last_sign_in_at
FROM public.users u
LEFT JOIN auth.users au ON au.id = u.id
ORDER BY u.department, u.role, u.email;

-- =========================
-- 2. DEPARTMENT SUMMARY
-- =========================
SELECT 
    u.department,
    CASE u.department
        WHEN 'OPERATIONS' THEN 'DEPT-001'
        WHEN 'ENGINEERING' THEN 'DEPT-002'
        WHEN 'FINANCE' THEN 'DEPT-003'
        WHEN 'SAFETY' THEN 'DEPT-004'
        WHEN 'HR' THEN 'DEPT-005'
        WHEN 'IT' THEN 'DEPT-006'
        WHEN 'LEGAL' THEN 'DEPT-007'
        WHEN 'ADMINISTRATION' THEN 'DEPT-008'
        WHEN 'MAINTENANCE' THEN 'DEPT-009'
        ELSE 'DEPT-999'
    END as department_id,
    COUNT(*) as total_users,
    COUNT(CASE WHEN u.status = 'active' THEN 1 END) as active_users,
    COUNT(CASE WHEN u.role = 'admin' THEN 1 END) as admins,
    COUNT(CASE WHEN u.role = 'manager' THEN 1 END) as managers,
    COUNT(CASE WHEN u.role = 'officer' THEN 1 END) as officers,
    COUNT(CASE WHEN u.role = 'staff' THEN 1 END) as staff,
    COUNT(CASE WHEN u.role = 'viewer' THEN 1 END) as viewers
FROM public.users u
GROUP BY u.department
ORDER BY u.department;

-- =========================
-- 3. USERS BY ROLE WITH DEPARTMENT ID
-- =========================
SELECT 
    u.role,
    u.name,
    u.email,
    u.employee_id,
    u.department,
    CASE u.department
        WHEN 'OPERATIONS' THEN 'DEPT-001'
        WHEN 'ENGINEERING' THEN 'DEPT-002'
        WHEN 'FINANCE' THEN 'DEPT-003'
        WHEN 'SAFETY' THEN 'DEPT-004'
        WHEN 'HR' THEN 'DEPT-005'
        WHEN 'IT' THEN 'DEPT-006'
        WHEN 'LEGAL' THEN 'DEPT-007'
        WHEN 'ADMINISTRATION' THEN 'DEPT-008'
        WHEN 'MAINTENANCE' THEN 'DEPT-009'
        ELSE 'DEPT-999'
    END as department_id,
    u.designation,
    u.phone,
    u.status
FROM public.users u
WHERE u.status = 'active'
ORDER BY 
    CASE u.role
        WHEN 'admin' THEN 1
        WHEN 'manager' THEN 2
        WHEN 'officer' THEN 3
        WHEN 'staff' THEN 4
        WHEN 'viewer' THEN 5
        ELSE 6
    END,
    u.department,
    u.name;

-- =========================
-- 4. DEMO USERS FROM KMRL (IF EXIST)
-- =========================
SELECT 
    u.id as user_id,
    u.email,
    u.name,
    u.employee_id,
    u.role,
    u.department,
    CASE u.department
        WHEN 'OPERATIONS' THEN 'DEPT-001'
        WHEN 'ENGINEERING' THEN 'DEPT-002'
        WHEN 'FINANCE' THEN 'DEPT-003'
        WHEN 'SAFETY' THEN 'DEPT-004'
        WHEN 'HR' THEN 'DEPT-005'
        WHEN 'IT' THEN 'DEPT-006'
        WHEN 'LEGAL' THEN 'DEPT-007'
        WHEN 'ADMINISTRATION' THEN 'DEPT-008'
        WHEN 'MAINTENANCE' THEN 'DEPT-009'
        ELSE 'DEPT-999'
    END as department_id,
    u.designation,
    u.phone,
    u.status,
    u.created_at
FROM public.users u
WHERE u.email LIKE '%@kmrl.gov.in'
   OR u.employee_id LIKE 'KMRL-%'
ORDER BY u.created_at;

-- =========================
-- 5. USER ACTIVITY SUMMARY (IF DOCUMENTS EXIST)
-- =========================
SELECT 
    u.id as user_id,
    u.email,
    u.name,
    u.department,
    CASE u.department
        WHEN 'OPERATIONS' THEN 'DEPT-001'
        WHEN 'ENGINEERING' THEN 'DEPT-002'
        WHEN 'FINANCE' THEN 'DEPT-003'
        WHEN 'SAFETY' THEN 'DEPT-004'
        WHEN 'HR' THEN 'DEPT-005'
        WHEN 'IT' THEN 'DEPT-006'
        WHEN 'LEGAL' THEN 'DEPT-007'
        WHEN 'ADMINISTRATION' THEN 'DEPT-008'
        WHEN 'MAINTENANCE' THEN 'DEPT-009'
        ELSE 'DEPT-999'
    END as department_id,
    COUNT(d.id) as documents_created,
    MAX(d.created_at) as last_document_upload,
    u.last_login_at
FROM public.users u
LEFT JOIN public.documents d ON d.created_by = u.id
WHERE u.status = 'active'
GROUP BY u.id, u.email, u.name, u.department, u.last_login_at
ORDER BY documents_created DESC, u.name;