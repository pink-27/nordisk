import React, { useState } from 'react';
import { Bot, User, ChevronDown, ChevronUp, FileText, AlertTriangle } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { ChatMessage as ChatMessageType, DocumentSource } from '../../types';
import { formatAuditText } from '../../utils/textFormatter';

interface ChatMessageProps {
  message: ChatMessageType;
}

const ConfidenceBadge: React.FC<{ confidence: number }> = ({ confidence }) => {
  const getConfidenceColor = (score: number) => {
    if (score >= 0.8) return 'glass text-green-300 border-green-400/30';
    if (score >= 0.6) return 'glass text-amber-300 border-amber-400/30';
    return 'glass text-red-300 border-red-400/30';
  };

  const getConfidenceLabel = (score: number) => {
    if (score >= 0.8) return 'High';
    if (score >= 0.6) return 'Medium';
    return 'Low';
  };

  return (
    <div className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-medium ${getConfidenceColor(confidence)}`}>
      <span className="mr-1">Confidence:</span>
      <span>{getConfidenceLabel(confidence)}</span>
      <span className="ml-1">({Math.round(confidence * 100)}%)</span>
    </div>
  );
};

const SourceAttribution: React.FC<{ sources: DocumentSource[] }> = ({ sources }) => {
  const [isExpanded, setIsExpanded] = useState(false);

  if (!sources || sources.length === 0) return null;

  return (
    <div className="mt-4 border-t border-white/10 pt-4">
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="flex items-center justify-between w-full text-left text-sm text-white/80 hover:text-white transition-colors"
      >
        <div className="flex items-center space-x-2">
          <FileText className="h-4 w-4 text-blue-400" />
          <span>Sources ({sources.length})</span>
        </div>
        {isExpanded ? (
          <ChevronUp className="h-4 w-4" />
        ) : (
          <ChevronDown className="h-4 w-4" />
        )}
      </button>

      {isExpanded && (
        <div className="mt-3 space-y-3">
          {sources.map((source, index) => (
            <div key={index} className="glass rounded-xl p-4">
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <h4 className="text-sm font-medium text-white mb-2">
                    {source.documentName}
                  </h4>
                  {source.relevantSections && source.relevantSections.length > 0 && (
                    <div className="space-y-2">
                      <p className="text-xs text-white/70 font-medium">Relevant sections:</p>
                      {source.relevantSections.map((section, sectionIndex) => (
                        <p key={sectionIndex} className="text-xs text-white/90 glass p-3 rounded-lg">
                          "{section}"
                        </p>
                      ))}
                    </div>
                  )}
                </div>
                <div className="ml-3 flex-shrink-0">
                  <ConfidenceBadge confidence={source.confidence} />
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

const LowConfidenceWarning: React.FC = () => (
  <div className="mt-3 flex items-start space-x-3 p-4 glass rounded-xl border-l-4 border-amber-400 bg-amber-400/10">
    <AlertTriangle className="h-4 w-4 text-amber-400 mt-0.5 flex-shrink-0" />
    <div className="text-sm text-white">
      <p className="font-medium mb-1">Low confidence response</p>
      <p className="text-white/80">Please verify this information manually or try rephrasing your question for better results.</p>
    </div>
  </div>
);

const ChatMessage: React.FC<ChatMessageProps> = ({ message }) => {
  const isUser = message.type === 'question';
  const showLowConfidenceWarning = message.confidence !== undefined && message.confidence < 0.6;

  return (
    <div className={`flex items-start space-x-3 ${isUser ? 'justify-end' : 'justify-start'}`}>
      {!isUser && (
        <div className="flex-shrink-0 w-10 h-10 glass rounded-xl flex items-center justify-center">
          <Bot className="h-6 w-6 text-white" />
        </div>
      )}

      <div
        className={`max-w-3xl rounded-2xl px-6 py-4 ${
          isUser
            ? 'glass text-white'
            : 'glass-card text-white'
        }`}
      >
        {isUser ? (
          <div className="whitespace-pre-wrap text-white">{message.content}</div>
        ) : (
          <div className="prose prose-sm max-w-none prose-p:my-2 prose-headings:my-3 prose-ul:my-2 prose-ol:my-2 prose-li:my-1 prose-strong:font-bold prose-em:italic prose-h1:text-xl prose-h1:font-bold prose-h2:text-lg prose-h2:font-semibold prose-h3:text-base prose-h3:font-semibold prose-h4:text-sm prose-h4:font-medium">
            <ReactMarkdown 
              remarkPlugins={[remarkGfm]}
              components={{
                // Custom components for glassmorphism styling
                h1: ({children}) => <h1 className="text-xl font-bold text-white mt-4 mb-2">{children}</h1>,
                h2: ({children}) => <h2 className="text-lg font-semibold text-white mt-3 mb-2">{children}</h2>,
                h3: ({children}) => <h3 className="text-base font-semibold text-white/90 mt-3 mb-1">{children}</h3>,
                h4: ({children}) => <h4 className="text-sm font-medium text-white/90 mt-2 mb-1">{children}</h4>,
                strong: ({children}) => <strong className="font-bold text-white">{children}</strong>,
                em: ({children}) => <em className="italic text-white/90">{children}</em>,
                ul: ({children}) => <ul className="list-disc list-inside space-y-1 my-2 text-white/90">{children}</ul>,
                ol: ({children}) => <ol className="list-decimal list-inside space-y-1 my-2 text-white/90">{children}</ol>,
                li: ({children}) => <li className="text-white/90 leading-relaxed">{children}</li>,
                p: ({children}) => <p className="text-white/90 leading-relaxed my-2">{children}</p>,
                blockquote: ({children}) => <blockquote className="border-l-4 border-blue-400 pl-4 italic text-white/80 my-2 glass rounded-r-lg py-2">{children}</blockquote>,
                code: ({inline, children}) => 
                  inline ? 
                    <code className="glass px-2 py-1 rounded text-sm font-mono text-white">{children}</code> :
                    <code className="block glass p-3 rounded-lg text-sm font-mono text-white overflow-x-auto my-2">{children}</code>
              }}
            >
              {formatAuditText(message.content)}
            </ReactMarkdown>
          </div>
        )}

        {/* Confidence score for AI responses */}
        {!isUser && message.confidence !== undefined && (
          <div className="mt-4 flex items-center justify-between">
            <ConfidenceBadge confidence={message.confidence} />
            <div className="text-xs text-white/60">
              {new Date(message.timestamp).toLocaleTimeString([], { 
                hour: '2-digit', 
                minute: '2-digit' 
              })}
            </div>
          </div>
        )}

        {/* Source attribution for AI responses */}
        {!isUser && message.sources && (
          <SourceAttribution sources={message.sources} />
        )}

        {/* Low confidence warning */}
        {!isUser && showLowConfidenceWarning && (
          <LowConfidenceWarning />
        )}

        {/* Timestamp for user messages */}
        {isUser && (
          <div className="text-xs mt-2 text-white/60">
            {new Date(message.timestamp).toLocaleTimeString([], { 
              hour: '2-digit', 
              minute: '2-digit' 
            })}
          </div>
        )}
      </div>

      {isUser && (
        <div className="flex-shrink-0 w-10 h-10 glass rounded-xl flex items-center justify-center">
          <User className="h-6 w-6 text-white" />
        </div>
      )}
    </div>
  );
};

export default ChatMessage;