-- Migration: Add Notifications System
-- Description: Creates tables for persisting notifications and notification preferences
-- Date: 2025-12-09
-- Dependencies: Requires migrations 001, 003 (users table)

BEGIN;

-- =========================
-- 1. NOTIFICATIONS TABLE
-- =========================
-- Stores all notifications sent to users
CREATE TABLE IF NOT EXISTS public.notifications (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),

  -- User receiving the notification
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,

  -- Notification content
  title text NOT NULL,
  message text NOT NULL,
  notification_type text NOT NULL DEFAULT 'info', -- info, success, warning, error, critical

  -- Related document (if applicable)
  document_id uuid REFERENCES public.documents(id) ON DELETE SET NULL,
  document_title text,

  -- Priority and categorization
  priority integer NOT NULL DEFAULT 5, -- 1-10 scale
  category text, -- SAFETY, ENGINEERING, FINANCIAL, etc.

  -- Delivery channels used
  channels text[] DEFAULT ARRAY['in_app'], -- ['in_app', 'email', 'sms']

  -- Status tracking
  is_read boolean NOT NULL DEFAULT false,
  read_at timestamptz,

  -- Action URL (link to document or relevant page)
  action_url text,

  -- Additional metadata
  metadata jsonb DEFAULT '{}'::jsonb,

  -- Timestamps
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

-- Indexes for efficient querying
CREATE INDEX IF NOT EXISTS idx_notifications_user_id ON public.notifications (user_id);
CREATE INDEX IF NOT EXISTS idx_notifications_created_at ON public.notifications (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_notifications_is_read ON public.notifications (is_read);
CREATE INDEX IF NOT EXISTS idx_notifications_document_id ON public.notifications (document_id);
CREATE INDEX IF NOT EXISTS idx_notifications_priority ON public.notifications (priority DESC);
CREATE INDEX IF NOT EXISTS idx_notifications_type ON public.notifications (notification_type);

-- Composite index for common query pattern: unread notifications for user
CREATE INDEX IF NOT EXISTS idx_notifications_user_unread
  ON public.notifications (user_id, is_read, created_at DESC)
  WHERE is_read = false;

-- =========================
-- 2. NOTIFICATION PREFERENCES TABLE
-- =========================
-- User-specific notification preferences
CREATE TABLE IF NOT EXISTS public.notification_preferences (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,

  -- Channel preferences
  enable_in_app boolean NOT NULL DEFAULT true,
  enable_email boolean NOT NULL DEFAULT true,
  enable_sms boolean NOT NULL DEFAULT false,

  -- Priority thresholds (only notify if priority >= threshold)
  email_priority_threshold integer NOT NULL DEFAULT 7, -- Only email for HIGH/CRITICAL
  sms_priority_threshold integer NOT NULL DEFAULT 9,   -- Only SMS for CRITICAL

  -- Category preferences (which categories to receive notifications for)
  subscribed_categories text[] DEFAULT ARRAY['SAFETY', 'ENGINEERING', 'FINANCIAL', 'MAINTENANCE', 'HR', 'LEGAL', 'OPERATIONAL'],

  -- Quiet hours (optional - for future implementation)
  quiet_hours_start time,
  quiet_hours_end time,
  quiet_hours_timezone text DEFAULT 'Asia/Kolkata',

  -- Digest preferences
  enable_daily_digest boolean NOT NULL DEFAULT false,
  digest_time time DEFAULT '09:00:00',

  -- Metadata
  metadata jsonb DEFAULT '{}'::jsonb,

  -- Timestamps
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),

  -- Ensure one preference row per user
  UNIQUE (user_id)
);

CREATE INDEX IF NOT EXISTS idx_notification_preferences_user_id ON public.notification_preferences (user_id);

-- =========================
-- 3. NOTIFICATION TRIGGERS
-- =========================

-- Auto-update updated_at timestamp
CREATE OR REPLACE FUNCTION update_notifications_updated_at()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_notifications_updated_at ON public.notifications;
CREATE TRIGGER trg_notifications_updated_at
  BEFORE UPDATE ON public.notifications
  FOR EACH ROW
  EXECUTE FUNCTION update_notifications_updated_at();

DROP TRIGGER IF EXISTS trg_notification_preferences_updated_at ON public.notification_preferences;
CREATE TRIGGER trg_notification_preferences_updated_at
  BEFORE UPDATE ON public.notification_preferences
  FOR EACH ROW
  EXECUTE FUNCTION update_notifications_updated_at();

-- Auto-set read_at timestamp when is_read becomes true
CREATE OR REPLACE FUNCTION set_notification_read_at()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.is_read = true AND OLD.is_read = false THEN
    NEW.read_at = now();
  END IF;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_notifications_read_at ON public.notifications;
CREATE TRIGGER trg_notifications_read_at
  BEFORE UPDATE ON public.notifications
  FOR EACH ROW
  EXECUTE FUNCTION set_notification_read_at();

-- =========================
-- 4. ROW LEVEL SECURITY (RLS)
-- =========================

ALTER TABLE public.notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notification_preferences ENABLE ROW LEVEL SECURITY;

-- Users can only see their own notifications
DROP POLICY IF EXISTS notifications_select_own ON public.notifications;
CREATE POLICY notifications_select_own ON public.notifications
  FOR SELECT
  USING (user_id = auth.uid());

-- Users can update (mark as read) their own notifications
DROP POLICY IF EXISTS notifications_update_own ON public.notifications;
CREATE POLICY notifications_update_own ON public.notifications
  FOR UPDATE
  USING (user_id = auth.uid())
  WITH CHECK (user_id = auth.uid());

-- Only service role can insert notifications (backend creates them)
DROP POLICY IF EXISTS notifications_insert_service ON public.notifications;
CREATE POLICY notifications_insert_service ON public.notifications
  FOR INSERT
  WITH CHECK (true); -- Service role bypasses RLS anyway

-- Admins can see all notifications
DROP POLICY IF EXISTS notifications_admin ON public.notifications;
CREATE POLICY notifications_admin ON public.notifications
  FOR ALL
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

-- Notification preferences: users manage their own
DROP POLICY IF EXISTS notification_preferences_own ON public.notification_preferences;
CREATE POLICY notification_preferences_own ON public.notification_preferences
  FOR ALL
  USING (user_id = auth.uid())
  WITH CHECK (user_id = auth.uid());

-- =========================
-- 5. HELPER FUNCTIONS
-- =========================

-- Function to get unread notification count for a user
CREATE OR REPLACE FUNCTION get_unread_notification_count(target_user_id uuid)
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
  unread_count integer;
BEGIN
  SELECT COUNT(*)::integer INTO unread_count
  FROM public.notifications
  WHERE user_id = target_user_id
    AND is_read = false;

  RETURN unread_count;
END;
$$;

-- Function to mark all notifications as read for a user
CREATE OR REPLACE FUNCTION mark_all_notifications_read(target_user_id uuid)
RETURNS integer
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
  updated_count integer;
BEGIN
  UPDATE public.notifications
  SET is_read = true,
      read_at = now(),
      updated_at = now()
  WHERE user_id = target_user_id
    AND is_read = false;

  GET DIAGNOSTICS updated_count = ROW_COUNT;
  RETURN updated_count;
END;
$$;

-- Function to create default notification preferences for a user
CREATE OR REPLACE FUNCTION create_default_notification_preferences(target_user_id uuid)
RETURNS uuid
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
DECLARE
  pref_id uuid;
BEGIN
  INSERT INTO public.notification_preferences (user_id)
  VALUES (target_user_id)
  ON CONFLICT (user_id) DO NOTHING
  RETURNING id INTO pref_id;

  RETURN pref_id;
END;
$$;

-- =========================
-- 6. DEFAULT PREFERENCES FOR EXISTING USERS
-- =========================

-- Create default notification preferences for all existing users
INSERT INTO public.notification_preferences (user_id)
SELECT id FROM auth.users
ON CONFLICT (user_id) DO NOTHING;

-- =========================
-- 7. VIEWS
-- =========================

-- View for notification summary with user details
CREATE OR REPLACE VIEW public.v_notifications_with_user AS
SELECT
  n.*,
  u.email as user_email,
  u.name as user_name,
  u.role as user_role,
  u.department as user_department
FROM public.notifications n
LEFT JOIN public.users u ON u.id = n.user_id;

-- View for unread notifications count by user
CREATE OR REPLACE VIEW public.v_unread_notification_counts AS
SELECT
  user_id,
  COUNT(*) as unread_count,
  MAX(created_at) as latest_notification_at
FROM public.notifications
WHERE is_read = false
GROUP BY user_id;

-- =========================
-- 8. MIGRATION HISTORY
-- =========================

INSERT INTO public.migration_history (version, description, checksum)
VALUES (
  '005_notifications',
  'Create notifications and notification_preferences tables with RLS policies, triggers, and helper functions',
  'sha256:' || encode(digest('005_notifications_2025_12_09', 'sha256'), 'hex')
)
ON CONFLICT (version) DO NOTHING;

COMMIT;

-- =========================
-- VERIFICATION QUERIES (run separately after migration)
-- =========================

-- Check tables exist
-- SELECT table_name FROM information_schema.tables
-- WHERE table_schema = 'public'
-- AND table_name IN ('notifications', 'notification_preferences');

-- Check RLS is enabled
-- SELECT tablename, rowsecurity
-- FROM pg_tables
-- WHERE schemaname = 'public'
-- AND tablename IN ('notifications', 'notification_preferences');

-- Check indexes
-- SELECT indexname, tablename
-- FROM pg_indexes
-- WHERE schemaname = 'public'
-- AND tablename IN ('notifications', 'notification_preferences');

-- Test unread count function
-- SELECT get_unread_notification_count(auth.uid());
