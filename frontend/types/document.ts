/**
 * Document type definitions for DataTrack
 */

export interface Document {
  id: string;
  filename: string;
  title?: string;  // ✅ FIX: Extracted title from filename
  content_type: string;
  file_size: number;
  s3_key?: string;
  status: 'UPLOADING' | 'PROCESSING' | 'COMPLETED' | 'FAILED';
  category?: string;
  subcategory?: string;  // ✅ FIX: Extracted from classification
  created_by: string;
  created_at: string;
  updated_at: string;
  metadata?: Record<string, any>;

  // ✅ FIX: Top-level extracted fields from AI processing
  language?: string;  // Detected language (en, ml, etc.)
  priority?: number;  // Priority score 1-10
  confidence?: number;  // Classification confidence 0-1
  summary?: string;  // Executive summary
  current_version_id?: string;  // Current version reference

  // Processing results
  extracted_text?: string;
  classification_result?: ClassificationResult;
  extraction_result?: ExtractionResult;
  priority_result?: PriorityResult;
  summary_result?: SummaryResult;
}

/**
 * Document with presigned download URL (extended from base Document)
 */
export interface DocumentWithURL extends Document {
  download_url?: string;
  download_url_expires_at?: string; // ISO timestamp
}

export interface ClassificationResult {
  category: string;
  subcategory?: string;
  confidence: number;
  language?: string;
  language_detected?: string;
  department?: string;
  keywords?: string[];
  reasoning?: string;
}

export interface ExtractionResult {
  entities: Entity[];
  key_information?: Record<string, any>;
  key_info?: Record<string, any>;
  entity_count?: number;
}

export interface Entity {
  type: string;
  value: string;
  confidence: number;
  start_pos?: number;
  end_pos?: number;
}

export interface PriorityResult {
  priority: string;
  priority_level?: string;
  priority_score: number;
  reasoning?: string;
  urgency_factors?: UrgencyFactor[];
  deadline_detected?: boolean;
  action_required?: boolean;
  escalation_needed?: boolean;
  factors?: Record<string, any>;
}

export interface UrgencyFactor {
  factor: string;
  weight: number;
  detected: boolean;
}

export interface SummaryResult {
  summary?: string;
  executive_summary?: string;
  key_points?: string[];
  action_items?: ActionItem[];
  word_count?: number;
  confidence?: number;
}

export interface ActionItem {
  action: string;
  assignee?: string;
  deadline?: string;
  priority?: string;
}

/**
 * Options for requesting document with download URL
 */
export interface DownloadURLOptions {
  includeURL?: boolean;
  urlExpiresIn?: number; // Seconds (default: 3600 = 1 hour)
}

/**
 * Document list response with pagination
 */
export interface DocumentListResponse {
  success: boolean;
  data: {
    documents: Document[];
    pagination: {
      page: number;
      page_size: number;
      total: number;
      total_pages: number;
    };
  };
}

/**
 * Document upload request
 */
export interface DocumentUploadRequest {
  filename: string;
  content_type: string;
  file_size: number;
  metadata?: Record<string, any>;
}

/**
 * Presigned URL response
 */
export interface PresignedURLResponse {
  success: boolean;
  data: {
    document_id: string;
    presigned_url: string;
    s3_key: string;
    expires_at: string;
  };
}
