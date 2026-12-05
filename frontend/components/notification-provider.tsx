"use client";

import { useNotificationStore } from "@/stores/notification-store";
import { useAuth } from "@/contexts/auth-context";
import { useEffect } from "react";

/**
 * Loads initial notifications for the authenticated user.
 * Live SSE notification events are handled once at the dashboard layout level
 * by SSEProvider to avoid duplicate SSE connections.
 */
export function NotificationProvider({ children }: { children: React.ReactNode }) {
  const { user } = useAuth();
  const fetchNotifications = useNotificationStore((s) => s.fetchNotifications);
  const userId = user?.id;

  useEffect(() => {
    if (userId) {
      fetchNotifications(userId);
    }
  }, [fetchNotifications, userId]);

  return <>{children}</>;
}
