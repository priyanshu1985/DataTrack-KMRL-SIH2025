"use client";

import { useAuth } from "@/contexts/auth-context";
import { useSSE } from "@/hooks/use-sse";
import { useToast } from "@/hooks/use-toast";
import { useNotificationStore } from "@/stores/notification-store";
import { useQueryClient } from "@tanstack/react-query";
import { createContext, useContext, useState } from "react";

interface RealtimeContextValue {
  isConnected: boolean;
  error: Error | null;
  liveDocuments: any[];
}

const RealtimeContext = createContext<RealtimeContextValue>({
  isConnected: false,
  error: null,
  liveDocuments: [],
});

export function useRealtime() {
  return useContext(RealtimeContext);
}

/**
 * Single shared SSE provider for the dashboard layout.
 * Prevents duplicate EventSource connections and keeps React Query caches fresh.
 */
export function RealtimeProvider({ children }: { children: React.ReactNode }) {
  const { user } = useAuth();
  const { toast } = useToast();
  const queryClient = useQueryClient();
  const addNotification = useNotificationStore((s) => s.addNotification);
  const [liveDocuments, setLiveDocuments] = useState<any[]>([]);

  const { isConnected, error } = useSSE({
    autoConnect: true,
    showToasts: false,
    handlers: {
      onConnectionEstablished: () => {
        if (user?.email) {
          console.log('🎉 Real-time notifications connected for:', user.email);
        }
      },
      onNotification: (data) => {
        addNotification({
          title: data.title || "New Notification",
          message: data.message || "",
          type: data.type || 'info',
          category: 'document',
          priority: data.priority >= 7 ? 'high' : 'medium',
          isRead: false,
          isArchived: false,
          documentId: data.document_id,
        });

        if (data.priority >= 7) {
          toast({
            title: data.title,
            description: data.message,
            variant: data.type === 'error' ? 'destructive' : 'default',
          });
        }
      },
      onDocumentProcessed: (data) => {
        setLiveDocuments((prev) => {
          const existing = prev.find((doc) => doc.id === data.document_id);
          if (existing) {
            return prev.map((doc) =>
              doc.id === data.document_id ? { ...doc, ...data, status: 'COMPLETED' } : doc
            );
          }
          return [{ ...data, id: data.document_id, status: 'COMPLETED' }, ...prev.slice(0, 19)];
        });

        addNotification({
          title: data.title ? `Document Processed: ${data.title}` : "Document Processed",
          message: data.summary || `Your document has been processed successfully (Priority: ${data.priority || 'N/A'})`,
          type: 'success',
          category: 'document',
          priority: data.priority >= 7 ? 'high' : 'medium',
          isRead: false,
          isArchived: false,
          documentId: data.document_id,
          actionUrl: data.document_id ? `/documents/${data.document_id}` : undefined,
        });

        toast({
          title: "📄 Document Processed",
          description: data.title || data.filename || "Your document is ready",
        });

        queryClient.invalidateQueries({ queryKey: ['dashboard-stats'] });
        queryClient.invalidateQueries({ queryKey: ['analytics-stats'] });
      },
      onJobProgress: (data) => {
        setLiveDocuments((prev) => {
          const existing = prev.find((doc) => doc.id === data.document_id);
          if (existing) {
            return prev.map((doc) =>
              doc.id === data.document_id ? { ...doc, status: 'PROCESSING' } : doc
            );
          }
          return prev;
        });
      },
      onError: (err) => {
        console.error('🚨 SSE Connection Error:', err);
      },
    },
  });

  return (
    <RealtimeContext.Provider value={{ isConnected, error, liveDocuments }}>
      {children}
    </RealtimeContext.Provider>
  );
}
