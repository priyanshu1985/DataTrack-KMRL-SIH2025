"use client";

import { useToast } from "@/hooks/use-toast";
import { useNotificationStore } from "@/stores/notification-store";
import { useAuth } from "@/contexts/auth-context";
import { useSSE } from "@/hooks/use-sse";
import { useEffect } from "react";

export function NotificationProvider({ children }: { children: React.ReactNode }) {
  const { toast } = useToast();
  const { user } = useAuth();
  const { fetchNotifications, addNotification } = useNotificationStore();

  // Get actual user ID from auth context
  const userId = user?.id;

  // Load notifications on mount when user is available
  useEffect(() => {
    if (userId) {
      fetchNotifications(userId);
    }
  }, [fetchNotifications, userId]);

  // Use the existing SSE hook instead of creating duplicate connection
  useSSE({
    autoConnect: true,
    showToasts: false, // We'll handle toasts ourselves
    handlers: {
      onNotification: (data) => {
        console.log('🔔 Notification received:', data);

        // Add notification to store
        addNotification({
          title: data.title || "New Notification",
          message: data.message || "",
          type: data.type || 'info',
          category: 'document',
          priority: data.priority >= 7 ? 'high' : 'medium',
          isRead: false,
          isArchived: false,
          documentId: data.document_id
        });

        // Show toast for high priority
        if (data.priority >= 7) {
          toast({
            title: data.title,
            description: data.message,
            variant: data.type === 'error' ? 'destructive' : 'default',
          });
        }
      },

      onDocumentProcessed: (data) => {
        console.log('📄 Document processed notification:', data);

        // Add notification to store
        addNotification({
          title: data.title ? `Document Processed: ${data.title}` : "Document Processed",
          message: data.summary || `Your document has been processed successfully (Priority: ${data.priority || 'N/A'})`,
          type: 'success',
          category: 'document',
          priority: data.priority >= 7 ? 'high' : 'medium',
          isRead: false,
          isArchived: false,
          documentId: data.document_id,
          actionUrl: data.document_id ? `/documents/${data.document_id}` : undefined
        });

        // Show toast notification
        toast({
          title: "📄 Document Processed",
          description: data.title || "Your document is ready",
        });
      }
    }
  });

  return <>{children}</>;
}
