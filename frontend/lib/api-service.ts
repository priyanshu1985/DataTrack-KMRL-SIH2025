/**
 * API service layer for DataTrack backend integration.
 * Maps UI actions to stable API endpoints.
 */

import { AuthService } from './auth';

// API base URL
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8001';

// Get user ID for API calls - throws if not authenticated
const getUserId = async (): Promise<string> => {
  const user = await AuthService.getCurrentUser();
  if (!user?.id) {
    throw new Error('User not authenticated. Please log in to continue.');
  }
  return user.id;
};

// Check if user is authenticated
const requireAuth = async (): Promise<void> => {
  const isAuth = await AuthService.isAuthenticated();
  if (!isAuth) {
    throw new Error('Authentication required. Please log in to continue.');
  }
};

// Common headers for API calls
const getHeaders = async (includeAuth: boolean = true): Promise<Record<string, string>> => {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  };

  if (includeAuth) {
    const token = await AuthService.getToken();
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
      console.log('🔑 Auth token added to request');
    } else {
      console.error('❌ No auth token available - request will fail');
      throw new Error('Authentication token not available. Please log in again.');
    }
  }

  return headers;
};

// Upload-related API calls
export const uploadAPI = {
  /**
   * Get presigned upload URL from backend
   */
  async getPresignedUrl(file: File) {
    console.log('📤 Getting presigned URL for file:', file.name, file.size, 'bytes');

    await requireAuth(); // Ensure user is authenticated
    const userId = await getUserId();
    console.log('👤 User ID:', userId);

    const headers = await getHeaders();

    const requestBody = {
      filename: file.name,
      content_type: file.type,
      file_size: file.size,
      metadata: {
        original_filename: file.name,
        upload_timestamp: new Date().toISOString()
      }
    };
    console.log('📦 Request body:', requestBody);

    const response = await fetch(`${API_BASE_URL}/api/documents/presign?user_id=${userId}`, {
      method: 'POST',
      headers,
      body: JSON.stringify(requestBody)
    });

    console.log('📡 Response status:', response.status, response.ok ? '✅' : '❌');

    if (!response.ok) {
      if (response.status === 401) {
        throw new Error('Authentication expired. Please log in again.');
      }
      const error = await response.json().catch(() => ({ detail: 'Failed to get upload URL' }));
      console.error('❌ Error:', error);
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    const result = await response.json();
    console.log('✅ Presigned URL received:', result);
    return result;
  },

  /**
   * Notify backend that file upload is complete
   */
  async notifyUploadComplete(documentId: string, s3Key: string, fileSize: number) {
    await requireAuth();
    const userId = await getUserId();
    const headers = await getHeaders();

    const response = await fetch(`${API_BASE_URL}/api/documents/${documentId}/uploaded?user_id=${userId}`, {
      method: 'POST',
      headers,
      body: JSON.stringify({
        s3_key: s3Key,
        file_size: fileSize,
        etag: null
      })
    });

    if (!response.ok) {
      if (response.status === 401) {
        throw new Error('Authentication expired. Please log in again.');
      }
      const error = await response.json().catch(() => ({ detail: 'Failed to notify upload complete' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    return await response.json();
  },

  /**
   * Proxy upload (fallback method)
   */
  async proxyUpload(file: File) {
    await requireAuth();
    const userId = await getUserId();
    const token = await AuthService.getToken();

    if (!token) {
      throw new Error('Authentication token not available. Please log in again.');
    }

    const formData = new FormData();
    formData.append('file', file);
    formData.append('user_id', userId);

    const headers: Record<string, string> = {
      'Authorization': `Bearer ${token}`
    };

    const response = await fetch(`${API_BASE_URL}/api/documents/upload-proxy`, {
      method: 'POST',
      headers,
      body: formData
    });

    if (!response.ok) {
      if (response.status === 401) {
        throw new Error('Authentication expired. Please log in again.');
      }
      const error = await response.json().catch(() => ({ detail: 'Proxy upload failed' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    return await response.json();
  }
};

// Document management API calls
export const documentAPI = {
  /**
   * Get document metadata and processing results with optional presigned download URL.
   *
   * @param documentId - Document UUID
   * @param includeURL - Include presigned download URL in response (default: true)
   * @param urlExpiresIn - URL expiration time in seconds (default: 3600 = 1 hour)
   * @returns Document metadata with download_url and download_url_expires_at if includeURL is true
   */
  async getDocument(
    documentId: string,
    includeURL: boolean = true,
    urlExpiresIn: number = 3600
  ) {
    await requireAuth();
    const userId = await getUserId();
    const headers = await getHeaders();

    const params = new URLSearchParams({
      user_id: userId,
      include_url: String(includeURL),
      url_expires_in: String(urlExpiresIn)
    });

    const response = await fetch(`${API_BASE_URL}/api/documents/${documentId}?${params}`, {
      method: 'GET',
      headers
    });

    if (!response.ok) {
      if (response.status === 401) {
        throw new Error('Authentication expired. Please log in again.');
      }
      if (response.status === 404) {
        throw new Error('Document not found');
      }
      const error = await response.json().catch(() => ({ detail: 'Failed to get document' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    const result = await response.json();
    return result.data || result; // Extract data from API response wrapper
  },

  /**
   * List user's documents with filtering
   */
  async listDocuments(filters: {
    category?: string;
    status?: string;
    query?: string;
    page?: number;
    page_size?: number;
  } = {}) {
    await requireAuth();
    const userId = await getUserId();
    const headers = await getHeaders();

    const searchParams = new URLSearchParams({
      user_id: userId,
      page: (filters.page || 1).toString(),
      page_size: (filters.page_size || 20).toString()
    });

    if (filters.category) searchParams.append('category', filters.category);
    if (filters.status) searchParams.append('status', filters.status);
    if (filters.query) searchParams.append('query', filters.query);

    const response = await fetch(`${API_BASE_URL}/api/documents?${searchParams}`, {
      method: 'GET',
      headers
    });

    if (!response.ok) {
      if (response.status === 401) {
        throw new Error('Authentication expired. Please log in again.');
      }
      const error = await response.json().catch(() => ({ detail: 'Failed to list documents' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    return await response.json();
  },

  /**
   * Request reprocessing of a document
   */
  async reprocessDocument(documentId: string, forceReprocess: boolean = false) {
    await requireAuth();
    const userId = await getUserId();
    const headers = await getHeaders();

    const response = await fetch(`${API_BASE_URL}/api/documents/${documentId}/process?user_id=${userId}`, {
      method: 'POST',
      headers,
      body: JSON.stringify({
        document_id: documentId,
        force_reprocess: forceReprocess,
        include_ocr: true,
        include_classification: true,
        include_extraction: true,
        include_priority: true,
        include_summary: true
      })
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Failed to start reprocessing' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    return await response.json();
  },

  /**
   * Get entities extracted from a document
   */
  async getDocumentEntities(documentId: string) {
    await requireAuth();
    const userId = await getUserId();
    const headers = await getHeaders();

    const params = new URLSearchParams({ user_id: userId });

    const response = await fetch(`${API_BASE_URL}/api/documents/${documentId}/entities?${params}`, {
      method: 'GET',
      headers
    });

    if (!response.ok) {
      if (response.status === 404) {
        throw new Error('Document not found');
      }
      const error = await response.json().catch(() => ({ detail: 'Failed to get entities' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    const result = await response.json();
    return result.data || result;
  },

  /**
   * Get download URL for a document
   */
  async getDownloadUrl(documentId: string) {
    await requireAuth();
    const userId = await getUserId();
    const headers = await getHeaders();

    const response = await fetch(`${API_BASE_URL}/api/documents/${documentId}/download?user_id=${userId}`, {
      method: 'GET',
      headers
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Failed to get download URL' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    return await response.json();
  }
};

// Search API calls
export const searchAPI = {
  /**
   * Perform semantic search across documents
   */
  async semanticSearch(query: string, options: {
    top_k?: number;
    filters?: Record<string, any>;
    include_metadata?: boolean;
  } = {}) {
    const headers = await getHeaders();

    const response = await fetch(`${API_BASE_URL}/api/search`, {
      method: 'POST',
      headers,
      body: JSON.stringify({
        query,
        top_k: options.top_k || 10,
        filters: options.filters || null,
        include_metadata: options.include_metadata !== false
      })
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Search failed' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    return await response.json();
  },

  /**
   * Get similar documents to a given document
   */
  async getSimilarDocuments(documentId: string, topK: number = 5) {
    const headers = await getHeaders();

    const response = await fetch(`${API_BASE_URL}/api/similar/${documentId}?top_k=${topK}`, {
      method: 'GET',
      headers
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Failed to get similar documents' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    return await response.json();
  }
};

// Processing API calls
export const processingAPI = {
  /**
   * Process document using the AI pipeline (alternative to document-specific processing)
   */
  async processDocument(request: {
    document_id: string;
    text?: string;
    image_base64?: string;
    file_url?: string;
    file_type?: string;
    processing_mode?: string;
    metadata?: Record<string, any>;
  }) {
    const headers = await getHeaders();

    const response = await fetch(`${API_BASE_URL}/api/process`, {
      method: 'POST',
      headers,
      body: JSON.stringify({
        document_id: request.document_id,
        text: request.text || null,
        image_base64: request.image_base64 || null,
        file_url: request.file_url || null,
        file_type: request.file_type || 'pdf',
        processing_mode: request.processing_mode || 'full',
        callback_url: null,
        metadata: request.metadata || null
      })
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Processing failed' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    return await response.json();
  }
};

// Analytics and stats
export const analyticsAPI = {
  /**
   * Get health status from backend
   */
  async getHealth() {
    try {
      const response = await fetch(`${API_BASE_URL}/health`, {
        method: 'GET'
      });
      if (!response.ok) {
        return { success: false, status: 'degraded' };
      }
      return await response.json();
    } catch (err) {
      return { success: false, status: 'down' };
    }
  },

  /**
   * Get processing statistics
   */
  async getProcessingStats() {
    try {
      const response = await fetch(`${API_BASE_URL}/health`, {
        method: 'GET'
      });
      return await response.json();
    } catch {
      return { success: false };
    }
  },

  /**
   * Get dashboard stats (for Dashboard page)
   */
  async getDashboardStats() {
    await requireAuth();
    const userId = await getUserId();
    const headers = await getHeaders();

    const response = await fetch(`${API_BASE_URL}/api/analytics/dashboard?user_id=${userId}`, {
      method: 'GET',
      headers
    });

    if (!response.ok) {
      if (response.status === 401) {
        throw new Error('Authentication expired. Please log in again.');
      }

      // Log the error for debugging
      const errorText = await response.text();
      console.error('Dashboard stats error:', {
        status: response.status,
        statusText: response.statusText,
        body: errorText
      });

      try {
        const error = JSON.parse(errorText);
        throw new Error(error.detail || error.message || `HTTP ${response.status}`);
      } catch (e) {
        throw new Error(`Failed to get dashboard stats: HTTP ${response.status}`);
      }
    }

    const result = await response.json();
    return result.data || result;
  },

  /**
   * Get analytics stats (for Analytics page)
   */
  async getAnalyticsStats(days: number = 30) {
    await requireAuth();
    const userId = await getUserId();
    const headers = await getHeaders();

    const params = new URLSearchParams({
      user_id: userId,
      days: String(days)
    });

    const response = await fetch(`${API_BASE_URL}/api/analytics/stats?${params}`, {
      method: 'GET',
      headers
    });

    if (!response.ok) {
      if (response.status === 401) {
        throw new Error('Authentication expired. Please log in again.');
      }
      const error = await response.json().catch(() => ({ detail: 'Failed to get analytics stats' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    const result = await response.json();
    return result.data || result;
  }
};

// Utility functions
export const apiUtils = {
  /**
   * Test backend connectivity
   */
  async testConnection(): Promise<{ success: boolean; data?: any; error?: string }> {
    try {
      const response = await fetch(`${API_BASE_URL}/health`, {
        method: 'GET',
        headers: { 'Content-Type': 'application/json' }
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const data = await response.json();
      return { success: true, data };
    } catch (error: unknown) {
      const message = error instanceof Error ? error.message : String(error);
      return { success: false, error: message };
    }
  },

  /**
   * Get service health status
   */
  async getHealth() {
    const response = await fetch(`${API_BASE_URL}/health`, {
      method: 'GET'
    });

    if (!response.ok) {
      throw new Error(`Health check failed: ${response.status}`);
    }

    return await response.json();
  }
};

// Export all APIs as default
export default {
  upload: uploadAPI,
  document: documentAPI,
  search: searchAPI,
  processing: processingAPI,
  analytics: analyticsAPI,
  utils: apiUtils
};
