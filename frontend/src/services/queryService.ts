import { apiClient } from './apiClient';
import { QueryResponse } from '../types';

// Query-related API calls
export interface QueryRequest {
  query: string;
  user_id?: string;
  session_id?: string;
  framework?: string;
  document_ids?: string[];
  top_k?: number;
}

export const queryService = {
  // Submit a query
  async submitQuery(request: QueryRequest): Promise<QueryResponse> {
    // Ensure user_id is set to demo-user if not provided
    const requestWithUser = {
      ...request,
      user_id: request.user_id || 'demo-user'
    };
    return apiClient.post<QueryResponse>('/api/query/ask', requestWithUser);
  },

  // Get query history
  async getQueryHistory(sessionId?: string): Promise<QueryResponse[]> {
    const url = sessionId ? `/api/query/history?session_id=${sessionId}` : '/api/query/history';
    return apiClient.get<QueryResponse[]>(url);
  },

  // Get available compliance frameworks
  async getComplianceFrameworks(): Promise<string[]> {
    return apiClient.get<string[]>('/api/compliance/frameworks');
  },
};