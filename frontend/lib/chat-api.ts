/**
 * Chat API service for RAG-powered conversations
 */
import { apiClient } from './api-client';

export interface ChatMessage {
  id?: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp?: string;
  sources?: SourceDocument[];
}

export interface SourceDocument {
  document_id: string;
  filename: string;
  score: number;
  snippet: string;
  download_url?: string;
  file_size?: number;
  content_type?: string;
}

export interface ChatRequest {
  message: string;
  conversation_id?: string;
  document_filters?: {
    category?: string;
    date_from?: string;
    date_to?: string;
  };
  top_k?: number;
}

export interface ChatResponse {
  response: string;
  sources: SourceDocument[];
  conversation_id: string;
}

export interface ConversationSummary {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface ConversationsListResponse {
  conversations: ConversationSummary[];
  total: number;
}

export class ChatAPI {
  /**
   * Send a chat message and get RAG-powered response
   */
  static async sendMessage(request: ChatRequest): Promise<ChatResponse> {
    const response = await apiClient('/api/chat', {
      method: 'POST',
      body: JSON.stringify(request),
    });

    if (!response.ok) {
      throw new Error(response.error?.detail || 'Failed to send message');
    }

    return response.data;
  }

  /**
   * Get user's conversation history
   */
  static async getConversations(
    limit: number = 50,
    offset: number = 0
  ): Promise<ConversationsListResponse> {
    const response = await apiClient(
      `/api/chat/conversations?limit=${limit}&offset=${offset}`
    );

    if (!response.ok) {
      throw new Error(response.error?.detail || 'Failed to get conversations');
    }

    return response.data;
  }

  /**
   * Get a specific conversation with messages
   */
  static async getConversation(conversationId: string): Promise<{
    conversation: ConversationSummary;
    messages: ChatMessage[];
  }> {
    const response = await apiClient(`/api/chat/conversations/${conversationId}`);

    if (!response.ok) {
      throw new Error(response.error?.detail || 'Failed to get conversation');
    }

    return response.data;
  }

  /**
   * Delete a conversation
   */
  static async deleteConversation(conversationId: string): Promise<void> {
    const response = await apiClient(`/api/chat/conversations/${conversationId}`, {
      method: 'DELETE',
    });

    if (!response.ok) {
      throw new Error(response.error?.detail || 'Failed to delete conversation');
    }
  }

  /**
   * Download a document
   */
  static async downloadDocument(documentId: string): Promise<Blob> {
    const response = await apiClient(`/api/documents/${documentId}/download`);
    
    if (!response.ok) {
      throw new Error(response.error?.detail || 'Failed to download document');
    }
    
    // Return the raw response as blob for file download
    return response.raw?.blob() || new Blob();
  }

  /**
   * Get document download URL
   */
  static getDownloadUrl(documentId: string): string {
    const apiBase = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8001';
    return `${apiBase}/api/documents/${documentId}/stream`;
  }
}