-- Migration: Add role-based assignment fields to documents table

-- Add new columns to documents table for role-based workflow
ALTER TABLE documents ADD COLUMN IF NOT EXISTS assigned_to UUID REFERENCES auth.users(id);
ALTER TABLE documents ADD COLUMN IF NOT EXISTS assigned_by UUID REFERENCES auth.users(id);  
ALTER TABLE documents ADD COLUMN IF NOT EXISTS department TEXT;
ALTER TABLE documents ADD COLUMN IF NOT EXISTS assignment_date TIMESTAMP WITH TIME ZONE;
ALTER TABLE documents ADD COLUMN IF NOT EXISTS last_activity_at TIMESTAMP WITH TIME ZONE DEFAULT NOW();
ALTER TABLE documents ADD COLUMN IF NOT EXISTS notification_sent BOOLEAN DEFAULT FALSE;

-- Add indexes for efficient querying
CREATE INDEX IF NOT EXISTS idx_documents_assigned_to ON documents(assigned_to);
CREATE INDEX IF NOT EXISTS idx_documents_department ON documents(department);
CREATE INDEX IF NOT EXISTS idx_documents_status_assigned ON documents(status, assigned_to);
CREATE INDEX IF NOT EXISTS idx_documents_assignment_date ON documents(assignment_date);

-- Update existing documents to have proper assignment tracking
UPDATE documents SET 
    last_activity_at = updated_at 
WHERE last_activity_at IS NULL;

-- Create function to auto-assign documents based on department and role
CREATE OR REPLACE FUNCTION auto_assign_document()
RETURNS TRIGGER AS $$
DECLARE
    staff_user_id UUID;
    officer_user_id UUID;
BEGIN
    -- If document is uploaded by officer, auto-assign to staff in same department
    IF NEW.status = 'PROCESSING' AND NEW.assigned_to IS NULL THEN
        
        -- Get the officer who uploaded (should be in created_by)
        SELECT u.department INTO NEW.department 
        FROM users u 
        WHERE u.id = NEW.created_by;
        
        -- Find staff member in same department
        SELECT u.id INTO staff_user_id
        FROM users u
        WHERE u.role = 'staff' 
        AND u.department = NEW.department 
        AND u.status = 'active'
        LIMIT 1;
        
        -- Assign to staff if found
        IF staff_user_id IS NOT NULL THEN
            NEW.assigned_to := staff_user_id;
            NEW.assigned_by := NEW.created_by;
            NEW.assignment_date := NOW();
            NEW.last_activity_at := NOW();
        END IF;
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger for auto-assignment
DROP TRIGGER IF EXISTS trigger_auto_assign_document ON documents;
CREATE TRIGGER trigger_auto_assign_document
    BEFORE INSERT OR UPDATE ON documents
    FOR EACH ROW
    EXECUTE FUNCTION auto_assign_document();

-- Create function to update last_activity_at on status changes
CREATE OR REPLACE FUNCTION update_document_activity()
RETURNS TRIGGER AS $$
BEGIN
    -- Update last_activity_at when document status changes
    IF OLD.status != NEW.status OR OLD.updated_at != NEW.updated_at THEN
        NEW.last_activity_at := NOW();
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger for activity tracking
DROP TRIGGER IF EXISTS trigger_update_document_activity ON documents;
CREATE TRIGGER trigger_update_document_activity
    BEFORE UPDATE ON documents
    FOR EACH ROW
    EXECUTE FUNCTION update_document_activity();

-- Create notifications table for in-app notifications
CREATE TABLE IF NOT EXISTS notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
    type TEXT NOT NULL,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    data JSONB,
    is_read BOOLEAN DEFAULT FALSE,
    read_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Add indexes for notifications
CREATE INDEX IF NOT EXISTS idx_notifications_user_id ON notifications(user_id);
CREATE INDEX IF NOT EXISTS idx_notifications_created_at ON notifications(created_at);
CREATE INDEX IF NOT EXISTS idx_notifications_user_unread ON notifications(user_id, is_read) WHERE is_read = FALSE;

-- Create view for document assignments with user details
CREATE OR REPLACE VIEW document_assignments AS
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
FROM documents d
LEFT JOIN users creator ON d.created_by = creator.id
LEFT JOIN users assignee ON d.assigned_to = assignee.id  
LEFT JOIN users assigner ON d.assigned_by = assigner.id;

-- Insert demo users with REAL email addresses for judges demonstration  
-- First create auth users, then insert into public users table
DO $$
DECLARE
    admin_id UUID;
    officer_id UUID;
    staff_id UUID;
BEGIN
    -- Check and insert into auth.users first (skip if exists) with ENCRYPTED PASSWORDS
    IF NOT EXISTS (SELECT 1 FROM auth.users WHERE email = 'mankepriyanshu19@gmail.com') THEN
        INSERT INTO auth.users (id, email, email_confirmed_at, created_at, updated_at, raw_user_meta_data, encrypted_password)
        VALUES (gen_random_uuid(), 'mankepriyanshu19@gmail.com', NOW(), NOW(), NOW(), 
                '{"role": "admin", "name": "Priyanshu Manke (Admin)"}',
                crypt('admin123', gen_salt('bf')));
    END IF;
    
    IF NOT EXISTS (SELECT 1 FROM auth.users WHERE email = 'officer.demo@kmrl.gov.in') THEN
        INSERT INTO auth.users (id, email, email_confirmed_at, created_at, updated_at, raw_user_meta_data, encrypted_password)
        VALUES (gen_random_uuid(), 'officer.demo@kmrl.gov.in', NOW(), NOW(), NOW(), 
                '{"role": "officer", "name": "Finance Officer (Demo)"}',
                crypt('officer123', gen_salt('bf')));
    END IF;
    
    IF NOT EXISTS (SELECT 1 FROM auth.users WHERE email = 'kassimlohar2@gmail.com') THEN
        INSERT INTO auth.users (id, email, email_confirmed_at, created_at, updated_at, raw_user_meta_data, encrypted_password)
        VALUES (gen_random_uuid(), 'kassimlohar2@gmail.com', NOW(), NOW(), NOW(), 
                '{"role": "staff", "name": "Kassim Lohar (Staff)"}',
                crypt('staff123', gen_salt('bf')));
    END IF;
    
    -- Get the user IDs
    SELECT id INTO admin_id FROM auth.users WHERE email = 'mankepriyanshu19@gmail.com';
    SELECT id INTO officer_id FROM auth.users WHERE email = 'officer.demo@kmrl.gov.in'; 
    SELECT id INTO staff_id FROM auth.users WHERE email = 'kassimlohar2@gmail.com';
    
    -- Insert into public.users table
    INSERT INTO users (id, email, name, role, department, status, employee_id) VALUES
    (admin_id, 'mankepriyanshu19@gmail.com', 'Priyanshu Manke (Admin)', 'admin', 'ADMINISTRATION', 'active', 'ADMIN001'),
    (officer_id, 'officer.demo@kmrl.gov.in', 'Finance Officer (Demo)', 'officer', 'FINANCE', 'active', 'OFF001'),
    (staff_id, 'kassimlohar2@gmail.com', 'Kassim Lohar (Staff)', 'staff', 'FINANCE', 'active', 'STAFF001')
    ON CONFLICT (email) DO UPDATE SET
        name = EXCLUDED.name,
        role = EXCLUDED.role,
        department = EXCLUDED.department;
END $$;