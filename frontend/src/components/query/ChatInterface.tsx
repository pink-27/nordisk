import React, { useRef, useEffect } from 'react';
import { Bot, Trash2, Paperclip, FileText, AlertCircle, Sparkles } from 'lucide-react';
import ChatMessage from './ChatMessage';
import QueryInput from './QueryInput';
import { Document } from '../../types';
import { useQuerySession } from '../../hooks/useQuerySession';

interface ChatInterfaceProps {
  sessionId?: string | null;
  uploadedFiles?: Document[];
  onNewChat?: () => void;
  className?: string;
}

const ChatInterface: React.FC<ChatInterfaceProps> = ({
  sessionId: initialSessionId,
  uploadedFiles = [],
  onNewChat,
  className = ''
}) => {
  const {
    messages,
    isLoading,
    error,
    sessionId,
    submitQuery,
    startNewSession,
    clearError
  } = useQuerySession(initialSessionId || undefined);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  useEffect(() => {
    if (messages.length === 0) {
      // This will be handled by the welcome message logic below
    }
  }, [uploadedFiles.length, messages.length]);

  const handleNewChat = () => {
    startNewSession();
    onNewChat?.();
  };

  return (
    <div className={`flex flex-col h-full ${className}`}>
      {/* Header */}
      <div className="glass-nav mx-4 mt-4 flex-shrink-0 rounded-2xl">
        <div className="px-6 py-4 flex items-center justify-between">    
          <div className="flex items-center space-x-3">
            <div className="glass w-10 h-10 rounded-xl flex items-center justify-center">
              <Bot className="h-6 w-6 text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-white">AI Assistant</h1>
              <p className="text-xs text-white/70">
                {uploadedFiles.length} document{uploadedFiles.length !== 1 ? 's' : ''} loaded
              </p>
            </div>
          </div>
          <button
            onClick={handleNewChat}
            className="glass px-4 py-2 rounded-xl text-white hover:glow-hover flex items-center space-x-2 font-medium text-sm"
            aria-label="Start new chat"
          >
            <Trash2 className="h-4 w-4" />
            <span>New Chat</span>
          </button>
        </div>
      </div>

      {/* Document Context Bar */}
      {uploadedFiles.length > 0 && (
        <div className="glass-card mx-4 mt-4 flex-shrink-0 rounded-xl">
          <div className="px-4 py-3">
            <div className="flex items-center space-x-2 text-sm text-white">
              <Paperclip className="h-4 w-4 text-blue-400" />
              <span className="font-medium">Context:</span>
              <div className="flex flex-wrap gap-2">
                {uploadedFiles.slice(0, 3).map((file, index) => (
                  <span 
                    key={file.id || index} 
                    className="inline-flex items-center space-x-1 glass px-3 py-1 rounded-full text-xs font-medium text-white"
                  >
                    <FileText className="h-3 w-3" />
                    <span>{file.originalName}</span>
                  </span>
                ))}
                {uploadedFiles.length > 3 && (
                  <span className="text-xs text-white/70 font-medium">
                    +{uploadedFiles.length - 3} more
                  </span>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Error Banner */}
      {error && (
        <div className="glass-card mx-4 mt-4 flex-shrink-0 rounded-xl border-l-4 border-red-400 bg-red-400/10">
          <div className="px-4 py-3 flex items-center space-x-2">
            <AlertCircle className="h-4 w-4 text-red-400" />
            <span className="text-sm text-white flex-1">{error}</span>
            <button
              onClick={clearError}
              className="text-red-400 hover:text-white glass w-6 h-6 rounded-lg flex items-center justify-center font-bold text-sm"
            >
              ×
            </button>
          </div>
        </div>
      )}

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-4 space-y-4">
        {/* Welcome message if no messages */}
        {messages.length === 0 && (
          <div className="flex items-start space-x-3">
            <div className="flex-shrink-0 w-10 h-10 glass rounded-xl flex items-center justify-center">
              <Bot className="h-6 w-6 text-white" />
            </div>
            <div className="flex-1">
              <div className="glass-card rounded-2xl p-6">
                <div className="flex items-center space-x-2 mb-3">
                  <Sparkles className="h-5 w-5 text-blue-400" />
                  <span className="text-white font-semibold">AI Assistant Ready</span>
                </div>
                <div className="text-white/90 mb-4">
                  {uploadedFiles.length > 0 
                    ? `I have access to ${uploadedFiles.length} document${uploadedFiles.length !== 1 ? 's' : ''} and I'm ready to answer your questions about compliance, audit requirements, and document analysis.`
                    : "Please upload documents first so I can help you with compliance analysis and audit questions."
                  }
                </div>
                <div className="text-xs text-white/60">
                  {new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Chat messages */}
        {messages.map((message) => (
          <ChatMessage key={message.id} message={message} />
        ))}

        {/* Loading indicator */}
        {isLoading && (
          <div className="flex items-start space-x-3">
            <div className="flex-shrink-0 w-10 h-10 glass rounded-xl flex items-center justify-center">
              <Bot className="h-6 w-6 text-white" />
            </div>
            <div className="flex-1">
              <div className="glass-card rounded-2xl p-4">
                <div className="flex items-center space-x-3">
                  <div className="flex space-x-1">
                    <div className="w-2 h-2 bg-blue-400 rounded-full animate-pulse"></div>
                    <div className="w-2 h-2 bg-blue-400 rounded-full animate-pulse" style={{ animationDelay: '0.2s' }}></div>
                    <div className="w-2 h-2 bg-blue-400 rounded-full animate-pulse" style={{ animationDelay: '0.4s' }}></div>
                  </div>
                  <span className="text-white/90 text-sm font-medium">Analyzing your query...</span>
                </div>
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <QueryInput
        onSubmit={submitQuery}
        isLoading={isLoading}
        disabled={uploadedFiles.length === 0}
        placeholder={
          uploadedFiles.length === 0 
            ? "Upload documents first to start asking questions..."
            : "Ask me anything about your documents..."
        }
      />
    </div>
  );
};

export default ChatInterface;