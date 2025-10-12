// Session management service for handling chat sessions

class SessionService {
  constructor(apiBaseUrl) {
    this.apiBaseUrl = apiBaseUrl;
    this.userId = 'user_123'; // This should come from authentication in a real app
  }

  /**
   * Create a new conversation session
   * @param {Object} sessionData - Session creation data
   * @returns {Promise<Object>} Session response
   */
  async createSession(sessionData = {}) {
    try {
      const response = await fetch(`${this.apiBaseUrl}/api/sessions?user_id=${this.userId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_name: sessionData.name || 'Chat Session',
          framework: sessionData.framework || null,
          expires_in_hours: sessionData.expiresInHours || 24,
          context_documents: sessionData.contextDocuments || [],
          session_metadata: sessionData.metadata || {}
        }),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || errorData.error || `Server error: ${response.status}`);
      }

      const data = await response.json();
      return data;
    } catch (error) {
      console.error('Error creating session:', error);
      throw error;
    }
  }

  /**
   * Get session information
   * @param {string} sessionId - Session ID
   * @returns {Promise<Object>} Session data
   */
  async getSession(sessionId) {
    try {
      const response = await fetch(`${this.apiBaseUrl}/api/sessions/${sessionId}?user_id=${this.userId}`, {
        method: 'GET',
        headers: { 'Content-Type': 'application/json' }
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || errorData.error || `Server error: ${response.status}`);
      }

      const data = await response.json();
      return data;
    } catch (error) {
      console.error('Error getting session:', error);
      throw error;
    }
  }

  /**
   * List user sessions
   * @param {Object} options - Query options
   * @returns {Promise<Object>} Sessions list
   */
  async listSessions(options = {}) {
    try {
      const params = new URLSearchParams({
        user_id: this.userId,
        limit: options.limit || 10,
        offset: options.offset || 0,
        include_inactive: options.includeInactive || false
      });

      const response = await fetch(`${this.apiBaseUrl}/api/sessions?${params}`, {
        method: 'GET',
        headers: { 'Content-Type': 'application/json' }
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || errorData.error || `Server error: ${response.status}`);
      }

      const data = await response.json();
      return data;
    } catch (error) {
      console.error('Error listing sessions:', error);
      throw error;
    }
  }

  /**
   * Send a query to a session
   * @param {string} sessionId - Session ID
   * @param {string} query - User query
   * @param {Object} options - Query options
   * @returns {Promise<Object>} Query response
   */
  async sendQuery(sessionId, query, options = {}) {
    try {
      const response = await fetch(`${this.apiBaseUrl}/api/sessions/${sessionId}/query?user_id=${this.userId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query: query,
          is_follow_up: options.isFollowUp || false,
          parent_entry_id: options.parentEntryId || null,
          use_session_context: options.useSessionContext !== false, // Default to true
          framework_override: options.frameworkOverride || null,
          document_ids: options.documentIds || null,
          top_k: options.topK || 10
        }),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || errorData.error || `Server error: ${response.status}`);
      }

      const data = await response.json();
      
      if (!data.success) {
        throw new Error(data.error || 'Query processing failed');
      }

      return {
        response: data.entry.response_text,
        sources: data.entry.document_sources || [],
        confidence: data.entry.confidence_score || 0,
        metadata: {
          entryId: data.entry.id,
          responseTime: data.entry.response_time,
          searchResultsCount: data.entry.search_results_count,
          contextUsed: data.context_used || [],
          sessionUpdated: data.session_updated || false
        }
      };
    } catch (error) {
      console.error('Error sending query:', error);
      throw error;
    }
  }

  /**
   * Get conversation history for a session
   * @param {string} sessionId - Session ID
   * @param {Object} options - Query options
   * @returns {Promise<Array>} Conversation entries
   */
  async getConversationHistory(sessionId, options = {}) {
    try {
      const params = new URLSearchParams({
        user_id: this.userId,
        limit: options.limit || 50,
        include_context: options.includeContext || false
      });

      const response = await fetch(`${this.apiBaseUrl}/api/sessions/${sessionId}/entries?${params}`, {
        method: 'GET',
        headers: { 'Content-Type': 'application/json' }
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || errorData.error || `Server error: ${response.status}`);
      }

      const data = await response.json();
      return data;
    } catch (error) {
      console.error('Error getting conversation history:', error);
      throw error;
    }
  }
}

export default SessionService;