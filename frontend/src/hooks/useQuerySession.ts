import { useState, useCallback } from 'react';
import { ChatMessage, QueryResponse } from '../types';
import { queryService } from '../services';

interface UseQuerySessionReturn {
  messages: ChatMessage[];
  isLoading: boolean;
  error: string | null;
  sessionId: string | null;
  submitQuery: (query: string) => Promise<void>;
  startNewSession: () => void;
  clearError: () => void;
}

export const useQuerySession = (initialSessionId?: string): UseQuerySessionReturn => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(initialSessionId || null);

  const generateSessionId = useCallback(() => {
    return `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }, []);

  const submitQuery = useCallback(async (query: string) => {
    if (!query.trim()) return;

    // Generate session ID if not exists
    const currentSessionId = sessionId || generateSessionId();
    if (!sessionId) {
      setSessionId(currentSessionId);
    }

    // Add user message
    const userMessage: ChatMessage = {
      id: `user_${Date.now()}`,
      type: 'question',
      content: query,
      timestamp: new Date().toISOString()
    };

    setMessages(prev => [...prev, userMessage]);
    setIsLoading(true);
    setError(null);

    try {
      // Submit query to backend
      const response: QueryResponse = await queryService.submitQuery({
        query: query,
        session_id: currentSessionId
      });

      // Add AI response
      const aiMessage: ChatMessage = {
        id: `ai_${Date.now()}`,
        type: 'answer',
        content: response.response,
        timestamp: new Date().toISOString(), // Backend doesn't return timestamp, so generate one
        confidence: response.confidence,
        sources: response.sources
      };

      setMessages(prev => [...prev, aiMessage]);
    } catch (err) {
      console.error('Error submitting query:', err);
      const errorMsg = err instanceof Error ? err.message : 'Failed to get response. Please try again.';
      setError(errorMsg);
      
      // Add error message to chat
      const errorMessage: ChatMessage = {
        id: `error_${Date.now()}`,
        type: 'answer',
        content: 'Sorry, I encountered an error processing your question. Please try again or rephrase your question.',
        timestamp: new Date().toISOString(),
        confidence: 0,
        sources: []
      };

      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  }, [sessionId, generateSessionId]);

  const startNewSession = useCallback(() => {
    setMessages([]);
    setSessionId(null);
    setError(null);
    setIsLoading(false);
  }, []);

  const clearError = useCallback(() => {
    setError(null);
  }, []);

  return {
    messages,
    isLoading,
    error,
    sessionId,
    submitQuery,
    startNewSession,
    clearError
  };
};