/**
 * SSE (Server-Sent Events) client for real-time updates
 * Handles connection management, reconnection, and event parsing
 */

import { toast } from 'sonner';

export interface SSEEvent {
  type: string;
  data: any;
  id?: string;
}

export interface SSEEventHandlers {
  onDocumentProcessed?: (data: any) => void;
  onJobProgress?: (data: any) => void;
  onNotification?: (data: any) => void;
  onConnectionEstablished?: (data: any) => void;
  onPing?: (data: any) => void;
  onError?: (error: Error) => void;
  onReconnect?: () => void;
}

export interface SSEConnectionOptions {
  /** API URL for SSE endpoint */
  url: string;
  /** Auth token for fetching SSE token */
  authToken?: string;
  /** Auto-reconnect on connection loss */
  autoReconnect?: boolean;
  /** Reconnection delay in ms */
  reconnectDelay?: number;
  /** Max reconnection attempts */
  maxReconnectAttempts?: number;
  /** Show toast notifications for events */
  showToasts?: boolean;
  /** Client identifier for debugging */
  clientId?: string;
}

export class SSEClient {
  private eventSource: EventSource | null = null;
  private handlers: SSEEventHandlers = {};
  private options: SSEConnectionOptions;
  private reconnectAttempts = 0;
  private isConnected = false;
  private reconnectTimeoutId: NodeJS.Timeout | null = null;
  private sseToken: string | null = null;

  constructor(options: SSEConnectionOptions) {
    this.options = {
      autoReconnect: true,
      reconnectDelay: 10000, // 10 second delay
      maxReconnectAttempts: 2, // Only 2 attempts
      showToasts: false, // Disable toasts to reduce noise
      ...options
    };
  }

  /**
   * Fetch SSE token from backend
   */
  private async fetchSSEToken(): Promise<string | null> {
    if (!this.options.authToken) {
      console.warn('⚠️ No auth token provided for SSE token fetch');
      return null;
    }

    try {
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8001';
      const response = await fetch(`${apiUrl}/auth/sse-token`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${this.options.authToken}`,
          'Content-Type': 'application/json'
        }
      });

      if (!response.ok) {
        console.error('❌ Failed to fetch SSE token:', response.statusText);
        return null;
      }

      const data = await response.json();
      console.log('✅ SSE token fetched successfully');
      return data.data?.token || null;
    } catch (error) {
      console.error('❌ Error fetching SSE token:', error);
      return null;
    }
  }

  /**
   * Connect to SSE endpoint
   */
  async connect(): Promise<void> {
    return new Promise(async (resolve, reject) => {
      try {
        // Prevent multiple concurrent connections
        if (this.eventSource && this.eventSource.readyState === EventSource.OPEN) {
          console.log('🔗 SSE already connected');
          resolve();
          return;
        }

        if (this.eventSource && this.eventSource.readyState === EventSource.CONNECTING) {
          console.log('🔄 SSE connection already in progress');
          resolve();
          return;
        }

        // Close any existing connection first
        if (this.eventSource) {
          this.eventSource.close();
        }

        // Fetch SSE token if auth token is provided
        if (this.options.authToken && !this.sseToken) {
          this.sseToken = await this.fetchSSEToken();
        }

        // Build URL with query parameters
        const url = new URL(this.options.url);

        // Add SSE token to query if available
        if (this.sseToken) {
          url.searchParams.set('token', this.sseToken);
          console.log('🔐 Using SSE token authentication');
        } else if (this.options.clientId) {
          url.searchParams.set('client_id', this.options.clientId);
          console.log('🆔 Using client_id authentication');
        } else {
          console.log('⚠️ No authentication method available');
        }

        console.log(`🔄 Connecting to SSE: ${url.toString().replace(/token=[^&]+/, 'token=***')}`);

        this.eventSource = new EventSource(url.toString());

        // Connection opened
        this.eventSource.onopen = (event) => {
          console.log('✅ SSE connection established');
          console.log('📊 EventSource readyState:', this.eventSource?.readyState);
          this.isConnected = true;
          this.reconnectAttempts = 0;

          // Also call connection established handler as fallback
          this.handlers.onConnectionEstablished?.({
            connection_id: 'direct-onopen',
            timestamp: new Date().toISOString()
          });

          resolve();
        };

        // Connection error
        this.eventSource.onerror = (event) => {
          console.error('❌ SSE connection error:', {
            readyState: this.eventSource?.readyState,
            url: this.options.url,
            clientId: this.options.clientId,
            event
          });
          this.isConnected = false;

          // More detailed error based on ready state
          let errorMessage = 'SSE connection error';
          if (this.eventSource?.readyState === EventSource.CONNECTING) {
            errorMessage = 'SSE connection failed to establish - check backend server';
          } else if (this.eventSource?.readyState === EventSource.CLOSED) {
            errorMessage = 'SSE connection was closed by server';
          }

          this.handlers.onError?.(new Error(errorMessage));

          if (this.options.autoReconnect) {
            this.scheduleReconnect();
          } else {
            reject(new Error('SSE connection failed'));
          }
        };

        // Add specific event listeners
        this.addEventListeners();

      } catch (error) {
        console.error('❌ Failed to create SSE connection:', error);
        reject(error);
      }
    });
  }

  /**
   * Disconnect from SSE
   */
  disconnect(): void {
    console.log('🔌 Disconnecting SSE...');

    if (this.reconnectTimeoutId) {
      clearTimeout(this.reconnectTimeoutId);
      this.reconnectTimeoutId = null;
    }

    if (this.eventSource) {
      this.eventSource.close();
      this.eventSource = null;
    }

    this.isConnected = false;
    this.sseToken = null; // Clear token on disconnect
  }

  /**
   * Set event handlers
   */
  setHandlers(handlers: SSEEventHandlers): void {
    this.handlers = { ...this.handlers, ...handlers };
  }

  /**
   * Check if connected
   */
  getConnectionStatus(): boolean {
    return this.isConnected && this.eventSource?.readyState === EventSource.OPEN;
  }

  private addEventListeners(): void {
    if (!this.eventSource) return;

    // Generic message listener (catches all events without specific type)
    this.eventSource.onmessage = (event) => {
      console.log('📨 Generic SSE message received:', event);
      console.log('📨 Data:', event.data);
      console.log('📨 Type:', event.type);
      console.log('📨 LastEventId:', event.lastEventId);
    };

    // Document processed event
    this.eventSource.addEventListener('document_processed', (event) => {
      console.log('📄 RAW document_processed event received:', event);
      console.log('📄 Event data:', event.data);

      const data = JSON.parse(event.data);
      console.log('📄 Parsed document processed:', data);

      if (this.handlers.onDocumentProcessed) {
        console.log('📄 Calling onDocumentProcessed handler...');
        this.handlers.onDocumentProcessed(data);
        console.log('📄 Handler called successfully');
      } else {
        console.warn('⚠️ No onDocumentProcessed handler set!');
      }

      if (this.options.showToasts) {
        toast.success(
          `Document processed: ${data.title}`,
          {
            description: `Priority: ${data.priority}/10 • Category: ${data.category}`,
            action: data.document_id ? {
              label: 'View',
              onClick: () => window.location.href = `/documents/${data.document_id}`
            } : undefined
          }
        );
      }
    });

    // Job progress event
    this.eventSource.addEventListener('job_progress', (event) => {
      const data = JSON.parse(event.data);
      console.log('⚡ Job progress:', data);

      this.handlers.onJobProgress?.(data);

      // Only show toast for significant progress milestones
      if (this.options.showToasts && data.progress % 25 === 0) {
        toast.info(
          `Processing: ${data.stage}`,
          {
            description: `${data.progress}% complete`
          }
        );
      }
    });

    // Notification event
    this.eventSource.addEventListener('notification', (event) => {
      console.log('🔔 Raw notification event received:', event);
      console.log('🔔 Event data:', event.data);
      console.log('🔔 Event type:', event.type);
      console.log('🔔 Event lastEventId:', event.lastEventId);

      const data = JSON.parse(event.data);
      console.log('🔔 Parsed notification:', data);

      if (this.handlers.onNotification) {
        console.log('🔔 Calling notification handler...');
        this.handlers.onNotification(data);
        console.log('🔔 Notification handler called successfully');
      } else {
        console.warn('⚠️ No notification handler set!');
      }

      if (this.options.showToasts) {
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
    });

    // Connection established event
    this.eventSource.addEventListener('connection_established', (event) => {
      const data = JSON.parse(event.data);
      // Connection established

      this.handlers.onConnectionEstablished?.(data);
    });

    // Ping event (keep-alive)
    this.eventSource.addEventListener('ping', (event) => {
      const data = JSON.parse(event.data);
      console.log('🏓 Ping received:', data);

      this.handlers.onPing?.(data);
    });
  }

  private scheduleReconnect(): void {
    // Don't reconnect if already connected or attempting to connect
    if (this.isConnected || this.reconnectTimeoutId) {
      console.log('🔗 Skipping reconnect - already connected or reconnecting');
      return;
    }

    if (this.reconnectAttempts >= (this.options.maxReconnectAttempts || 3)) {
      console.error('❌ Max reconnection attempts reached');

      if (this.options.showToasts && this.reconnectAttempts === (this.options.maxReconnectAttempts || 3)) {
        toast.error('Real-time connection failed', {
          description: 'Please refresh the page to restore connection'
        });
      }

      return;
    }

    // Don't reconnect if already connected
    if (this.isConnected && this.eventSource?.readyState === EventSource.OPEN) {
      console.log('🔗 SSE already connected, skipping reconnect');
      return;
    }

    // Clear any existing timeout
    if (this.reconnectTimeoutId) {
      clearTimeout(this.reconnectTimeoutId);
    }

    this.reconnectAttempts++;
    const delay = Math.min((this.options.reconnectDelay || 5000) * Math.pow(2, this.reconnectAttempts - 1), 30000); // Exponential backoff up to 30s

    console.log(`🔄 Scheduling reconnection attempt ${this.reconnectAttempts} in ${delay}ms`);

    // Only show reconnecting toast on first attempt
    if (this.options.showToasts && this.reconnectAttempts === 1) {
      toast.loading('Reconnecting...', {
        description: `Attempting to restore connection`,
        duration: delay
      });
    }

    this.reconnectTimeoutId = setTimeout(() => {
      // Double-check connection state before reconnecting
      if (!this.isConnected || this.eventSource?.readyState !== EventSource.OPEN) {
        // Clear SSE token before reconnecting to fetch a fresh one
        this.sseToken = null;
        this.handlers.onReconnect?.();
        this.connect().catch(error => {
          console.error('❌ Reconnection failed:', error);
        });
      }
    }, delay);
  }
}

/**
 * Global SSE client instance
 */
let globalSSEClient: SSEClient | null = null;

/**
 * Initialize global SSE connection
 */
export function initializeSSE(options: Partial<SSEConnectionOptions> = {}): SSEClient {
  const defaultOptions: SSEConnectionOptions = {
    url: options.url || `${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8001'}/api/realtime/updates`,
    authToken: options.authToken, // Pass auth token for SSE token fetching
    autoReconnect: true,
    reconnectDelay: 8000, // 8 second delay to prevent rapid reconnections
    maxReconnectAttempts: 2, // Only 2 attempts
    showToasts: true, // Disable toasts to reduce noise
    clientId: options.clientId || `user-${Math.random().toString(36).substring(2, 15)}`
  };

  const finalOptions = { ...defaultOptions, ...options };

  // Use singleton pattern - only create one client per session
  if (globalSSEClient) {
    console.log('♻️ Reusing existing SSE client');
    return globalSSEClient;
  }

  console.log('🆕 Creating new SSE client with ID:', finalOptions.clientId);
  globalSSEClient = new SSEClient(finalOptions);

  return globalSSEClient;
}

/**
 * Get global SSE client
 */
export function getSSEClient(): SSEClient | null {
  return globalSSEClient;
}

/**
 * Disconnect global SSE client
 */
export function disconnectSSE(): void {
  if (globalSSEClient) {
    globalSSEClient.disconnect();
    globalSSEClient = null;
  }
}
