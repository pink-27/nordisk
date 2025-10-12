// src/components/ChatInterface.jsx

import { useState, useRef, useEffect } from 'react';
import { Send, Bot, Loader2, Paperclip } from 'lucide-react';
import { formatAuditText } from '../utils/textFormatter';
import SessionService from '../services/sessionService';

const ChatInterface = ({ sessionId: initialSessionId, uploadedFiles = [], onNewChat, apiBaseUrl }) => {
  const [sessionId, setSessionId] = useState(initialSessionId);
  const [sessionService] = useState(() => new SessionService(apiBaseUrl));
  const [sessionReady, setSessionReady] = useState(false);
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);
  const textareaRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  // Initialize session on component mount
  useEffect(() => {
    const initializeSession = async () => {
      try {
        let currentSessionId = sessionId;

        // Create a new session if none provided
        if (!currentSessionId) {
          const sessionData = await sessionService.createSession({
            name: `Chat Session - ${new Date().toLocaleString()}`,
            framework: null,
            expiresInHours: 24,
            contextDocuments: [],
            metadata: { uploadedFiles: uploadedFiles.length }
          });
          currentSessionId = sessionData.id;
          setSessionId(currentSessionId);
        }

        // Load conversation history if session exists
        if (currentSessionId) {
          try {
            const history = await sessionService.getConversationHistory(currentSessionId);
            const formattedMessages = [];

            // Add welcome message
            formattedMessages.push({
              id: 'welcome',
              type: 'ai',
              content: `Hi! I've analyzed your ${uploadedFiles.length} uploaded document${uploadedFiles.length !== 1 ? 's' : ''}. What would you like to know?`,
              timestamp: new Date()
            });

            // Add conversation history
            history.forEach((entry, index) => {
              formattedMessages.push({
                id: `user_${entry.id}`,
                type: 'user',
                content: entry.query_text,
                timestamp: new Date(entry.query_timestamp)
              });

              if (entry.response_text) {
                formattedMessages.push({
                  id: `ai_${entry.id}`,
                  type: 'ai',
                  content: entry.response_text,
                  sources: entry.document_sources || [],
                  confidence: entry.confidence_score || 0,
                  metadata: {
                    entryId: entry.id,
                    responseTime: entry.response_time,
                    searchResultsCount: entry.search_results_count
                  },
                  timestamp: new Date(entry.response_timestamp || entry.query_timestamp)
                });
              }
            });

            setMessages(formattedMessages);
          } catch (historyError) {
            console.warn('Could not load conversation history:', historyError);
            // Add just the welcome message
            setMessages([{
              id: 'welcome',
              type: 'ai',
              content: `Hi! I've analyzed your ${uploadedFiles.length} uploaded document${uploadedFiles.length !== 1 ? 's' : ''}. What would you like to know?`,
              timestamp: new Date()
            }]);
          }
        }

        setSessionReady(true);
      } catch (error) {
        console.error('Failed to initialize session:', error);
        // Fallback to basic mode
        setMessages([{
          id: 'error',
          type: 'ai',
          content: 'Welcome! I\'m having trouble connecting to the backend service. Please check that the server is running.',
          timestamp: new Date()
        }]);
        setSessionReady(true);
      }
    };

    initializeSession();
  }, [sessionId, uploadedFiles.length, sessionService]);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = Math.min(textareaRef.current.scrollHeight, 120) + 'px';
    }
  }, [inputMessage]);



  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const sendMessageToBackend = async (userMessage) => {
    if (!sessionId || !sessionReady) {
      throw new Error('Session not ready');
    }

    try {
      return await sessionService.sendQuery(sessionId, userMessage, {
        useSessionContext: true,
        topK: 10
      });
    } catch (error) {
      console.error('Error calling chat API:', error);
      return {
        response: `Sorry, I couldn't connect to the chat service. Please try again. (${error.message})`,
        sources: [],
        confidence: 0,
        metadata: {}
      };
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!inputMessage.trim() || isLoading || !sessionReady) return;

    const userMessage = {
      id: messages.length + 1,
      type: 'user',
      content: inputMessage,
      timestamp: new Date()
    };

    setMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    setIsLoading(true);

    try {
      const responseData = await sendMessageToBackend(inputMessage);
      const aiMessage = {
        id: messages.length + 2,
        type: 'ai',
        content: responseData.response,
        sources: responseData.sources,
        confidence: responseData.confidence,
        metadata: responseData.metadata,
        timestamp: new Date()
      };
      setMessages(prev => [...prev, aiMessage]);
    } catch (error) {
      const errorMessage = {
        id: messages.length + 2,
        type: 'ai',
        content: 'Sorry, I encountered an error. Please try again.',
        sources: [],
        confidence: 0,
        metadata: {},
        timestamp: new Date()
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div
      className="flex flex-col h-full"
      style={{
        backgroundColor: '#f4f4f5',
        border: '4px solid #000000',
        boxShadow: '12px 12px 0px 0px #000000'
      }}
    >
      {/* Retro Window Header */}
      <div
        className="px-4 py-3"
        style={{
          backgroundColor: '#fbbf24',
          borderBottom: '4px solid #000000'
        }}
      >
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <h1
              className="text-lg uppercase tracking-tight"
              style={{
                fontFamily: 'Inter, system-ui, sans-serif',
                fontWeight: '900',
                color: '#000000'
              }}
            >
              Retro AI
            </h1>
          </div>
          <div className="flex items-center space-x-2">
            {/* Settings Button */}
            <button
              className="p-1 transition-all duration-150"
              style={{
                backgroundColor: '#ffffff',
                border: '2px solid #000000',
                boxShadow: '4px 4px 0px 0px #000000'
              }}
              onMouseEnter={(e) => {
                e.target.style.boxShadow = '8px 8px 0px 0px #000000';
                e.target.style.transform = 'translate(1px, 1px)';
              }}
              onMouseLeave={(e) => {
                e.target.style.boxShadow = '4px 4px 0px 0px #000000';
                e.target.style.transform = 'translate(0px, 0px)';
              }}
            >
              <svg className="w-4 h-4 text-black" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
              </svg>
            </button>
            {/* Menu Button */}
            <button
              onClick={onNewChat}
              className="p-1 transition-all duration-150"
              style={{
                backgroundColor: '#ffffff',
                border: '2px solid #000000',
                boxShadow: '4px 4px 0px 0px #000000'
              }}
              onMouseEnter={(e) => {
                e.target.style.boxShadow = '8px 8px 0px 0px #000000';
                e.target.style.transform = 'translate(1px, 1px)';
              }}
              onMouseLeave={(e) => {
                e.target.style.boxShadow = '4px 4px 0px 0px #000000';
                e.target.style.transform = 'translate(0px, 0px)';
              }}
            >
              <svg className="w-4 h-4 text-black" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 5v.01M12 12v.01M12 19v.01M12 6a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2z" />
              </svg>
            </button>
          </div>
        </div>
      </div>

      {/* Chat Messages Area */}
      <div
        className="flex-1 overflow-y-auto p-4"
        style={{ backgroundColor: '#f4f4f5' }}
      >
        {!sessionReady && (
          <div className="flex items-center justify-center h-full">
            <div className="flex items-center space-x-3">
              <Loader2 className="h-6 w-6 animate-spin" style={{ color: '#52525b' }} />
              <span
                className="text-sm"
                style={{
                  color: '#3f3f46',
                  fontFamily: 'JetBrains Mono, Courier New, monospace'
                }}
              >
                Initializing session...
              </span>
            </div>
          </div>
        )}
        {messages.map((message) => (
          <div key={message.id} className="mb-4">
            {message.type === 'ai' && (
              <div className="flex items-start space-x-3">
                <div
                  className="flex-shrink-0 w-8 h-8 flex items-center justify-center"
                  style={{
                    backgroundColor: '#000000',
                    border: '2px solid #000000',
                    boxShadow: '4px 4px 0px 0px #000000'
                  }}
                >
                  <Bot className="h-5 w-5" style={{ color: '#fbbf24' }} />
                </div>
                <div
                  className="px-4 py-3 max-w-lg"
                  style={{
                    backgroundColor: '#ffffff',
                    border: '2px solid #000000',
                    boxShadow: '4px 4px 0px 0px #000000'
                  }}
                >
                  <div
                    className="text-sm"
                    style={{
                      color: '#3f3f46',
                      fontFamily: 'JetBrains Mono, Courier New, monospace'
                    }}
                  >
                    {message.id === 'welcome' || message.id === 'error'
                      ? message.content
                      : formatAuditText(message.content)
                    }
                  </div>
                </div>
              </div>
            )}
          </div>
        ))}

        {isLoading && (
          <div className="flex items-start space-x-3 mb-4">
            <div
              className="flex-shrink-0 w-8 h-8 flex items-center justify-center"
              style={{
                backgroundColor: '#000000',
                border: '2px solid #000000',
                boxShadow: '4px 4px 0px 0px #000000'
              }}
            >
              <Bot className="h-5 w-5" style={{ color: '#fbbf24' }} />
            </div>
            <div
              className="px-4 py-3"
              style={{
                backgroundColor: '#ffffff',
                border: '2px solid #000000',
                boxShadow: '4px 4px 0px 0px #000000'
              }}
            >
              <div className="flex items-center space-x-2">
                <Loader2 className="h-4 w-4 animate-spin" style={{ color: '#52525b' }} />
                <span
                  className="text-sm"
                  style={{
                    color: '#3f3f46',
                    fontFamily: 'JetBrains Mono, Courier New, monospace'
                  }}
                >
                  Thinking...
                </span>
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div
        className="p-4"
        style={{
          borderTop: '4px solid #000000',
          backgroundColor: '#f4f4f5'
        }}
      >
        {/* Input Field */}
        <div className="mb-3">
          <textarea
            ref={textareaRef}
            value={inputMessage}
            onChange={(e) => setInputMessage(e.target.value)}
            onKeyDown={handleKeyPress}
            placeholder="Ask RetroUI AI anything about UI design..."
            className="w-full px-4 py-3 text-sm resize-none focus:outline-none"
            style={{
              border: '4px solid #000000',
              backgroundColor: '#ffffff',
              fontFamily: 'JetBrains Mono, Courier New, monospace',
              boxShadow: '4px 4px 0px 0px #000000'
            }}
            rows={3}
            disabled={isLoading || !sessionReady}
          />
        </div>

        {/* Action Buttons */}
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            {/* Attachment Button */}
            <button
              className="p-2 transition-all duration-150"
              style={{
                backgroundColor: '#a855f7',
                border: '2px solid #000000',
                boxShadow: '4px 4px 0px 0px #000000'
              }}
              onMouseEnter={(e) => {
                e.target.style.boxShadow = '8px 8px 0px 0px #000000';
                e.target.style.transform = 'translate(1px, 1px)';
              }}
              onMouseLeave={(e) => {
                e.target.style.boxShadow = '4px 4px 0px 0px #000000';
                e.target.style.transform = 'translate(0px, 0px)';
              }}
            >
              <Paperclip className="w-4 h-4 text-black" />
            </button>

            {/* Image Button */}
            <button
              className="p-2 transition-all duration-150"
              style={{
                backgroundColor: '#ef4444',
                border: '2px solid #000000',
                boxShadow: '4px 4px 0px 0px #000000'
              }}
              onMouseEnter={(e) => {
                e.target.style.boxShadow = '8px 8px 0px 0px #000000';
                e.target.style.transform = 'translate(1px, 1px)';
              }}
              onMouseLeave={(e) => {
                e.target.style.boxShadow = '4px 4px 0px 0px #000000';
                e.target.style.transform = 'translate(0px, 0px)';
              }}
            >
              <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
              </svg>
            </button>

            {/* Voice Button */}
            <button
              className="p-2 transition-all duration-150"
              style={{
                backgroundColor: '#22c55e',
                border: '2px solid #000000',
                boxShadow: '4px 4px 0px 0px #000000'
              }}
              onMouseEnter={(e) => {
                e.target.style.boxShadow = '8px 8px 0px 0px #000000';
                e.target.style.transform = 'translate(1px, 1px)';
              }}
              onMouseLeave={(e) => {
                e.target.style.boxShadow = '4px 4px 0px 0px #000000';
                e.target.style.transform = 'translate(0px, 0px)';
              }}
            >
              <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
              </svg>
            </button>
          </div>

          {/* Send Button */}
          <button
            onClick={handleSubmit}
            disabled={!inputMessage.trim() || isLoading || !sessionReady}
            className="p-2 transition-all duration-150"
            style={{
              backgroundColor: !inputMessage.trim() || isLoading || !sessionReady ? '#a1a1aa' : '#fbbf24',
              border: '2px solid #000000',
              boxShadow: '4px 4px 0px 0px #000000',
              cursor: !inputMessage.trim() || isLoading || !sessionReady ? 'not-allowed' : 'pointer'
            }}
            onMouseEnter={(e) => {
              if (!(!inputMessage.trim() || isLoading || !sessionReady)) {
                e.target.style.boxShadow = '8px 8px 0px 0px #000000';
                e.target.style.transform = 'translate(1px, 1px)';
              }
            }}
            onMouseLeave={(e) => {
              if (!(!inputMessage.trim() || isLoading || !sessionReady)) {
                e.target.style.boxShadow = '4px 4px 0px 0px #000000';
                e.target.style.transform = 'translate(0px, 0px)';
              }
            }}
          >
            <Send className="w-4 h-4 text-black" />
          </button>
        </div>
      </div>
    </div>
  );
};

export default ChatInterface;