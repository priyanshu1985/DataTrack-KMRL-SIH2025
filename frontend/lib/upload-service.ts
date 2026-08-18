/**
 * Document upload service - Direct backend upload to S3
 * Aligned with backend POST /api/documents/upload contract
 */

// API base URL - should be environment variable
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8001';

import { AuthService } from './auth';

// Get user ID dynamically from auth service
const getUserId = async (): Promise<string> => {
  const user = await AuthService.getCurrentUser();
  if (!user?.id) {
    throw new Error('User not authenticated. Please log in to upload documents.');
  }
  return user.id;
};

export interface UploadedFile {
  id: string;
  name: string;
  size: number;
  type: string;
  status: 'preparing' | 'uploading' | 'processing' | 'completed' | 'error';
  progress: number;
  currentStep: number;
  documentId?: string;
  error?: string;

  // Processing results (populated after completion)
  ocrResults?: {
    confidence: number;
    language: string;
    extractedText: string;
    translatedText?: string;  // NEW: Translated text if translation occurred
    wasTranslated?: boolean;  // NEW: Flag indicating if translation happened
    detectedLanguage?: string; // NEW: Language detected by translation service
    keyInfo: any;  // KeyInformation object from backend
    classification: string;
    department: string;
    priority: string;
    priorityScore: number;
    qualityIssues: string[];
    entities: Array<{ type: string; value: string; confidence?: number; normalized_value?: string }>;

    // Summary results
    summary?: string;
    keyPoints?: string[];
    actionItems?: Array<{
      action: string;
      assignee?: string;
      deadline?: string;
      priority?: string;
    }>;
    importantDates?: Array<{
      date: string;
      description: string;
    }>;

    // Priority details
    urgencyFactors?: Array<{
      factor: string;
      weight: number;
      evidence?: string;
    }>;
    deadlineDetected?: string;
    actionRequired?: boolean;
    escalationNeeded?: boolean;
    reasoning?: string;
  };
}

export interface DocumentMetadata {
  id: string;
  filename: string;
  content_type: string;
  file_size: number;
  s3_key?: string;
  status: string;
  category?: string;
  created_by: string;
  created_at: string;
  updated_at: string;

  // Processing results
  extracted_text?: string;
  classification_result?: any;
  extraction_result?: any;
  priority_result?: any;
  summary_result?: any;

  metadata?: any;
  error_message?: string;
  processing_time_ms?: number;
}

export class DocumentUploadService {

  /**
   * Upload file directly to backend (which uploads to S3 and processes).
   * Backend endpoint: POST /api/documents/upload
   *
   * Contract:
   * - file: File (multipart)
   * - metadata: JSON string (optional, includes category)
   *
   * Steps:
   * 1. Prepare FormData with file + metadata
   * 2. Upload to backend with progress tracking
   * 3. Backend handles S3 upload + processing synchronously
   * 4. Return document metadata
   */
  async uploadFile(
    file: File,
    category?: string,
    onProgress?: (fileId: string, status: UploadedFile['status'], progress: number, step: number) => void,
    onComplete?: (fileId: string, results: DocumentMetadata) => void,
    onError?: (fileId: string, error: string) => void
  ): Promise<string> {

    const fileId = Math.random().toString(36).substring(7);

    try {
      // Step 1: Prepare upload
      onProgress?.(fileId, 'preparing', 5, 0);

      // Get authentication token
      const token = await AuthService.getToken();
      if (!token) {
        throw new Error('Authentication required. Please log in.');
      }

      // Step 2: Upload file to backend
      onProgress?.(fileId, 'uploading', 10, 1);

      const formData = new FormData();
      formData.append('file', file);

      // Add metadata if category is provided
      if (category) {
        formData.append('metadata', JSON.stringify({ category }));
      }

      // ✅ Pass token to uploadToBackend where xhr is defined
      const result = await this.uploadToBackend(formData, token, (progress) => {
        // Map upload progress: 10-80%
        const mappedProgress = 10 + (progress * 0.7);
        onProgress?.(fileId, 'uploading', mappedProgress, 1);
      });

      console.log(`✅ Upload completed:`, result);

      // Step 3: Track processing until completion
      let latestDoc = result;
      if (latestDoc.status !== 'COMPLETED' && latestDoc.status !== 'FAILED') {
        const startTime = Date.now();
        const maxPollTime = 90000; // 90s max poll timeout
        let progressStep = 80;

        while (Date.now() - startTime < maxPollTime) {
          onProgress?.(fileId, 'processing', progressStep, 2);
          await new Promise(resolve => setTimeout(resolve, 2000));

          try {
            latestDoc = await this.getDocumentMetadata(result.id);
            if (latestDoc.status === 'COMPLETED') {
              break;
            } else if (latestDoc.status === 'FAILED') {
              throw new Error(latestDoc.error_message || 'Document processing failed');
            } else {
              progressStep = Math.min(95, progressStep + 3);
              onProgress?.(fileId, 'processing', progressStep, 2);
            }
          } catch (pollErr) {
            if (pollErr instanceof Error && pollErr.message.includes('failed')) {
              throw pollErr;
            }
          }
        }
      }

      // Check final status
      if (latestDoc.status === 'COMPLETED') {
        onProgress?.(fileId, 'completed', 100, 3);
        onComplete?.(fileId, latestDoc);
      } else if (latestDoc.status === 'FAILED') {
        throw new Error(latestDoc.error_message || 'Processing failed');
      } else {
        onProgress?.(fileId, 'completed', 100, 3);
        onComplete?.(fileId, latestDoc);
      }

      return latestDoc.id;

    } catch (error) {
      console.error(`❌ Upload failed for ${file.name}:`, error);
      const errorMessage = error instanceof Error ? error.message : 'Upload failed';
      onError?.(fileId, errorMessage);
      throw error;
    }
  }

  /**
   * Upload file to backend using XMLHttpRequest for progress tracking.
   */
  private async uploadToBackend(
    formData: FormData,
    token: string,
    onProgress: (progress: number) => void
  ): Promise<DocumentMetadata> {
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();

      // Track upload progress
      xhr.upload.addEventListener('progress', (e) => {
        if (e.lengthComputable) {
          const progress = (e.loaded / e.total) * 100;
          onProgress(progress);
        }
      });

      xhr.addEventListener('load', () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          try {
            const response = JSON.parse(xhr.responseText);
            if (response.success && response.data) {
              resolve(response.data);
            } else {
              reject(new Error(response.error || response.message || 'Upload failed'));
            }
          } catch (e) {
            reject(new Error('Invalid response from server'));
          }
        } else {
          try {
            const error = JSON.parse(xhr.responseText);
            reject(new Error(error.detail || error.message || `Upload failed: ${xhr.status}`));
          } catch {
            reject(new Error(`Upload failed: ${xhr.status} ${xhr.statusText}`));
          }
        }
      });

      xhr.addEventListener('error', () => {
        reject(new Error('Network error during upload'));
      });

      xhr.addEventListener('abort', () => {
        reject(new Error('Upload aborted'));
      });

      // Open request
      xhr.open('POST', `${API_BASE_URL}/api/documents/upload`, true);

      // Set auth header
      xhr.setRequestHeader('Authorization', `Bearer ${token}`);

      // Send request
      xhr.send(formData);
    });
  }

  /**
   * Get document metadata and processing status.
   */
  async getDocumentMetadata(documentId: string): Promise<DocumentMetadata> {
    const token = await AuthService.getToken();
    if (!token) {
      throw new Error('Authentication required');
    }

    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`
    };

    const response = await fetch(`${API_BASE_URL}/api/documents/${documentId}`, {
      method: 'GET',
      headers
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Failed to get document' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    const result = await response.json();
    return result.data;
  }

  /**
   * List user's documents with filtering.
   */
  async listDocuments(
    filters: {
      category?: string;
      status?: string;
      query?: string;
      page?: number;
      pageSize?: number;
    } = {}
  ) {
    const token = await AuthService.getToken();
    if (!token) {
      throw new Error('Authentication required');
    }

    const params = new URLSearchParams({
      page: (filters.page || 1).toString(),
      page_size: (filters.pageSize || 20).toString()
    });

    if (filters.category) params.append('category', filters.category);
    if (filters.status) params.append('status', filters.status);
    if (filters.query) params.append('query', filters.query);

    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`
    };

    const response = await fetch(`${API_BASE_URL}/api/documents?${params}`, {
      method: 'GET',
      headers
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Failed to list documents' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    return await response.json();
  }

  /**
   * Get download URL for a document.
   */
  async getDownloadUrl(documentId: string) {
    const token = await AuthService.getToken();
    if (!token) {
      throw new Error('Authentication required');
    }

    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`
    };

    const response = await fetch(`${API_BASE_URL}/api/documents/${documentId}/download`, {
      method: 'GET',
      headers
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Failed to get download URL' }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }

    return await response.json();
  }

  /**
   * Convert document metadata to UI-friendly format.
   */
  convertToUploadedFile(metadata: DocumentMetadata, fileId?: string): UploadedFile {
    // Map processing results to OCR results format for backward compatibility
    let ocrResults;
    if (metadata.status === 'COMPLETED' && metadata.classification_result) {
      // Map entity objects to entity array format
      // Backend returns: [{type, value, confidence, ...}, ...]
      // Frontend expects: entity objects (will be rendered as type: value)
      const entities = metadata.extraction_result?.entities || [];

      // Extract quality issues from classification if available
      const qualityIssues: string[] = [];
      if (metadata.classification_result.confidence && metadata.classification_result.confidence < 70) {
        qualityIssues.push('Low classification confidence');
      }

      ocrResults = {
        // OCR & Classification
        confidence: Math.round((metadata.classification_result.confidence || 0.85) * 100),
        language: metadata.classification_result.language_detected || 'en',
        classification: metadata.classification_result.category || 'OPERATIONAL',
        department: this.mapCategoryToDepartment(metadata.classification_result.category),

        // Original OCR text (before translation)
        extractedText: (metadata as any).ocr_result?.original_text || metadata.extracted_text || '',

        // Translation (NEW)
        translatedText: (metadata as any).ocr_result?.translated_text || undefined,
        wasTranslated: (metadata as any).ocr_result?.translation_meta?.should_translate || false,
        detectedLanguage: (metadata as any).ocr_result?.translation_meta?.detected_lang || undefined,

        // Entities & Key Info
        entities: entities,
        keyInfo: metadata.extraction_result?.key_information || {},

        // Priority
        priority: metadata.priority_result?.priority_level || 'MEDIUM',
        priorityScore: metadata.priority_result?.priority_score || 5,
        urgencyFactors: metadata.priority_result?.urgency_factors || [],
        deadlineDetected: metadata.priority_result?.deadline_detected || undefined,
        actionRequired: metadata.priority_result?.action_required || false,
        escalationNeeded: metadata.priority_result?.escalation_needed || false,
        reasoning: metadata.priority_result?.reasoning || metadata.classification_result?.reasoning || undefined,

        // Summary
        summary: metadata.summary_result?.executive_summary || metadata.extraction_result?.summary || undefined,
        keyPoints: metadata.summary_result?.key_points || [],
        actionItems: metadata.summary_result?.action_items || [],
        importantDates: metadata.summary_result?.important_dates || [],

        // Quality
        qualityIssues: qualityIssues
      };
    }

    return {
      id: fileId || metadata.id,
      name: metadata.filename,
      size: metadata.file_size,
      type: metadata.content_type,
      status: this.mapStatus(metadata.status),
      progress: metadata.status === 'COMPLETED' ? 100 :
        metadata.status === 'PROCESSING' ? 90 :
          50,
      currentStep: metadata.status === 'COMPLETED' ? 3 :
        metadata.status === 'PROCESSING' ? 2 : 1,
      documentId: metadata.id,
      error: metadata.error_message,
      ocrResults
    };
  }

  /**
   * Map backend status to frontend status.
   */
  private mapStatus(backendStatus: string): UploadedFile['status'] {
    const statusMap: Record<string, UploadedFile['status']> = {
      'UPLOADING': 'uploading',
      'PROCESSING': 'processing',
      'COMPLETED': 'completed',
      'FAILED': 'error'
    };

    return statusMap[backendStatus] || 'error';
  }

  /**
   * Map document category to department for UI display.
   */
  private mapCategoryToDepartment(category?: string): string {
    const departmentMap: Record<string, string> = {
      'ENGINEERING': 'Engineering',
      'SAFETY': 'Safety & Compliance',
      'FINANCIAL': 'Finance',
      'HR': 'Human Resources',
      'OPERATIONAL': 'Operations',
      'MAINTENANCE': 'Operations',
      'REGULATORY': 'Safety & Compliance',
      'LEGAL': 'Legal'
    };

    return departmentMap[category || ''] || 'General';
  }
}

// Singleton service instance
export const documentUploadService = new DocumentUploadService();


// Utility function for testing backend connectivity
export async function testBackendConnection(): Promise<boolean> {
  try {
    const response = await fetch(`${API_BASE_URL}/health`, {
      method: 'GET',
      headers: { 'Content-Type': 'application/json' }
    });
    return response.ok;
  } catch (error) {
    console.error('Backend connection test failed:', error);
    return false;
  }
}
