import { useCallback, useState } from 'react';
import { useNotifications } from '../contexts';
import { apiClient } from '../services/apiClient';
import { QueryResponse, ChatMessage } from '../types';
import { useApiRequest } from './useApiRequest';

export const useQuery = () => {
  const { showError } = useNotifications();
  const { execute, isLoading, error } = useApiRequest<QueryResponse>();
  const [queryHistory, setQueryHistory] = useState<ChatMessage[]>([]);

  // Submit a query
  const submitQuery = useCallback(async (
    question: string,
    sessionId?: string,
    framework?: string
  ) => {
    try {
      // Add question to history immediately
      const questionMessage: ChatMessage = {
        id: Date.now().toString(),
        type: 'question',
        content: question,
        timestamp: new Date().toISOString(),
      };
      
      setQueryHistory(prev => [...prev, questionMessage]);

      const response = await execute(() => 
        apiClient.post<QueryResponse>('/api/query', {
          question,
          session_id: sessionId,
          framework,
        })
      );

      // Add answer to history
      const answerMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        type: 'answer',
        content: response.response,
        timestamp: new Date().toISOString(),
        confidence: response.confidence,
        sources: response.sources,
      };

      setQueryHistory(prev => [...prev, answerMessage]);

      return response;
    } catch (error: any) {
      showError('Query failed', `Failed to process query: ${error.message}`);
      
      // Add error message to history
      const errorMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        type: 'answer',
        content: 'Sorry, I encountered an error processing your question. Please try again.',
        timestamp: new Date().toISOString(),
        confidence: 0,
      };

      setQueryHistory(prev => [...prev, errorMessage]);
      throw error;
    }
  }, [execute, showError]);

  // Clear query history
  const clearHistory = useCallback(() => {
    setQueryHistory([]);
  }, []);

  // Remove specific message from history
  const removeMessage = useCallback((messageId: string) => {
    setQueryHistory(prev => prev.filter(msg => msg.id !== messageId));
  }, []);

  return {
    queryHistory,
    isLoading,
    error,
    submitQuery,
    clearHistory,
    removeMessage,
  };
};