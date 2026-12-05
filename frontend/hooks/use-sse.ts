/**
 * React hook for SSE (Server-Sent Events) integration
 * Provides real-time updates for document processing
 */

import { useAuth } from '@/contexts/auth-context';
import { AuthService } from '@/lib/auth';
import { SSEClient, SSEEventHandlers, initializeSSE } from '@/lib/sse-client';
import { useCallback, useEffect, useRef, useState } from 'react';
import { toast } from 'sonner';

export interface UseSSEOptions {
  /** Auto-connect on mount */
  autoConnect?: boolean;
  /** Show toast notifications */
  showToasts?: boolean;
  /** Custom event handlers */
  handlers?: Partial<SSEEventHandlers>;
}

export interface UseSSEReturn {
  /** Current connection status */
  isConnected: boolean;
  /** Connection error if any */
  error: Error | null;
  /** Manually connect */
  connect: () => Promise<void>;
  /** Manually disconnect */
  disconnect: () => void;
  /** Reconnection attempts count */
  reconnectAttempts: number;
  /** Last received event */
  lastEvent: any;
}

/**
 * Hook for managing SSE connection and real-time updates
 */
export function useSSE(options: UseSSEOptions = {}): UseSSEReturn {
  const { user } = useAuth();
  const isAuthenticated = !!user;
  const [isConnected, setIsConnected] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [reconnectAttempts, setReconnectAttempts] = useState(0);
  const [lastEvent, setLastEvent] = useState<any>(null);

  const sseClientRef = useRef<SSEClient | null>(null);
  const {
    autoConnect = true,
    showToasts = true,
    handlers = {}
  } = options;
  const handlersRef = useRef(handlers);
  handlersRef.current = handlers;

  const connect = useCallback(async () => {
    // Prevent multiple simultaneous connections
    if (sseClientRef.current && sseClientRef.current.getConnectionStatus()) {
      console.log('🔗 SSE already connected, skipping connection attempt');
      return;
    }

    try {
      setError(null);

      // Only disconnect if we're creating a new connection with different user
      const newClientId = user?.id ? user.id : `anon-${Date.now()}`;
      if (sseClientRef.current && (sseClientRef.current as any).clientId !== newClientId) {
        console.log('🔌 Disconnecting existing SSE connection for different user');
        sseClientRef.current.disconnect();
        sseClientRef.current = null;
      }

      // Initialize SSE client if not exists
      const clientId = user?.id ? user.id : `anon-${Date.now()}`;
      const authToken = await AuthService.getToken();

      // Prepare event handlers BEFORE initializing SSE (read via ref to avoid stale closures)
      const eventHandlers = {
        onConnectionEstablished: (data: any) => {
          console.log('✅ Real-time updates connected');
          setIsConnected(true);
          setReconnectAttempts(0);
          handlersRef.current.onConnectionEstablished?.(data);
        },

        onDocumentProcessed: (data: any) => {
          console.log('📄 Document processed via SSE:', data);
          setLastEvent({ type: 'document_processed', data, timestamp: Date.now() });
          handlersRef.current.onDocumentProcessed?.(data);
        },

        onJobProgress: (data: any) => {
          console.log('⚡ Job progress via SSE:', data);
          setLastEvent({ type: 'job_progress', data, timestamp: Date.now() });
          handlersRef.current.onJobProgress?.(data);
        },

        onNotification: (data: any) => {
          console.log('🔔 Notification via SSE:', data);
          setLastEvent({ type: 'notification', data, timestamp: Date.now() });
          handlersRef.current.onNotification?.(data);
        },

        onError: (err: Error) => {
          console.error('❌ SSE error:', err);
          setError(err);
          setIsConnected(false);
          handlersRef.current.onError?.(err);
        },

        onReconnect: () => {
          console.log('🔄 SSE reconnecting...');
          setReconnectAttempts(prev => prev + 1);
          handlersRef.current.onReconnect?.();
        },

        onPing: (data: any) => {
          console.debug('🏓 SSE ping');
          handlersRef.current.onPing?.(data);
        }
      };

      // Initialize SSE with auth token and handlers
      sseClientRef.current = initializeSSE({
        showToasts,
        clientId: clientId,
        authToken: authToken || undefined,
      });

      // Store client ID for comparison
      (sseClientRef.current as any).clientId = newClientId;

      // Set handlers BEFORE connecting
      sseClientRef.current.setHandlers(eventHandlers);

      // Connect (this will attach event listeners with handlers already set)
      await sseClientRef.current.connect();

    } catch (err) {
      console.error('❌ Failed to connect SSE:', err);
      setError(err as Error);
      setIsConnected(false);

      if (showToasts) {
        toast.error('Real-time connection failed', {
          description: 'Some features may not update automatically'
        });
      }
    }
  }, [user?.id, showToasts]);

  const disconnect = useCallback(() => {
    if (sseClientRef.current) {
      sseClientRef.current.disconnect();
      sseClientRef.current = null;
    }
    setIsConnected(false);
    setError(null);
  }, []);

  // Auto-connect on mount if enabled
  useEffect(() => {
    if (autoConnect && user) {
      connect();
    }

    // Cleanup on unmount
    return () => {
      disconnect();
    };
  }, [autoConnect, user?.id]); // Only depend on user ID change

  // Don't add separate auth effect - it causes double connections

  return {
    isConnected,
    error,
    connect,
    disconnect,
    reconnectAttempts,
    lastEvent
  };
}

/**
 * Hook for document-specific real-time updates
 */
export function useDocumentUpdates() {
  const [documents, setDocuments] = useState<any[]>([]);
  const [processingDocuments, setProcessingDocuments] = useState<Map<string, any>>(new Map());

  const sse = useSSE({
    handlers: {
      onDocumentProcessed: (data) => {
        console.log('🔄 Processing document update:', data);

        // Update existing document or add new one
        setDocuments(prev => {
          const existing = prev.find(doc => doc.id === data.document_id);
          if (existing) {
            return prev.map(doc =>
              doc.id === data.document_id
                ? { ...doc, ...data, status: 'PROCESSED' }
                : doc
            );
          } else {
            // Add new document at top
            return [{ ...data, id: data.document_id, status: 'PROCESSED' }, ...prev];
          }
        });

        // Remove from processing list
        setProcessingDocuments(prev => {
          const next = new Map(prev);
          next.delete(data.document_id);
          return next;
        });

        // Show completion toast
        toast.success(`Document processed: ${data.title || data.filename}`, {
          description: `Category: ${data.category || 'Unknown'}`
        });
      },

      onJobProgress: (data) => {
        // Update processing status
        setProcessingDocuments(prev => {
          const next = new Map(prev);
          next.set(data.document_id, data);
          return next;
        });

        // Also update documents list if document exists
        setDocuments(prev =>
          prev.map(doc =>
            doc.id === data.document_id
              ? { ...doc, status: 'PROCESSING' }
              : doc
          )
        );
      }
    }
  });

  return {
    ...sse,
    documents,
    setDocuments,
    processingDocuments: Array.from(processingDocuments.values())
  };
}

/**
 * Hook for notification management
 */
export function useNotifications() {
  const [notifications, setNotifications] = useState<any[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);

  const sse = useSSE({
    showToasts: false, // Handle toasts manually
    handlers: {
      onNotification: (data) => {
        console.log('🔔 useNotifications received notification:', data);

        // Add to notifications list
        const notification = {
          ...data,
          id: data.id || `notif-${Date.now()}`,
          read: false,
          timestamp: Date.now()
        };

        console.log('📝 Adding notification to state:', notification);
        setNotifications(prev => [notification, ...prev.slice(0, 49)]); // Keep last 50
        setUnreadCount(prev => prev + 1);

        // Show toast
        const toastFn = data.type === 'error' ? toast.error :
          data.type === 'warning' ? toast.warning :
            data.type === 'success' ? toast.success : toast.info;

        toastFn(data.title, {
          description: data.message,
          action: data.action_url ? {
            label: 'View',
            onClick: () => window.location.href = data.action_url
          } : undefined
        });
      }
    }
  });

  const markAsRead = useCallback((notificationId: string) => {
    setNotifications(prev =>
      prev.map(notif =>
        notif.id === notificationId ? { ...notif, read: true } : notif
      )
    );
    setUnreadCount(prev => Math.max(0, prev - 1));
  }, []);

  const markAllAsRead = useCallback(() => {
    setNotifications(prev => prev.map(notif => ({ ...notif, read: true })));
    setUnreadCount(0);
  }, []);

  return {
    ...sse,
    notifications,
    unreadCount,
    markAsRead,
    markAllAsRead
  };
}
