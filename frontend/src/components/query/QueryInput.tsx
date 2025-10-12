import React, { useState, useRef, useEffect } from 'react';
import { Send, Loader2 } from 'lucide-react';

interface QueryInputProps {
  onSubmit: (query: string) => void;
  isLoading: boolean;
  placeholder?: string;
  disabled?: boolean;
}

const QueryInput: React.FC<QueryInputProps> = ({
  onSubmit,
  isLoading,
  placeholder = "Ask me anything about your documents...",
  disabled = false
}) => {
  const [inputValue, setInputValue] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = Math.min(textareaRef.current.scrollHeight, 120) + 'px';
    }
  }, [inputValue]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputValue.trim() || isLoading || disabled) return;

    onSubmit(inputValue.trim());
    setInputValue('');
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const canSubmit = inputValue.trim() && !isLoading && !disabled;

  return (
    <form onSubmit={handleSubmit} className="glass-nav mx-4 mb-4 rounded-2xl">
      <div className="px-6 py-4">
        <div className="flex items-end space-x-3">
          <div className="flex-1 relative">
            <textarea
              ref={textareaRef}
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder={placeholder}
              className="w-full resize-none glass rounded-xl px-4 py-3 pr-12 text-white placeholder-white/60 focus:glow disabled:opacity-50"
              style={{
                background: 'rgba(255, 255, 255, 0.1)',
                backdropFilter: 'blur(10px)',
                border: '1px solid rgba(255, 255, 255, 0.2)'
              }}
              rows={1}
              disabled={disabled || isLoading}
              maxLength={2000}
            />
            {inputValue.length > 1800 && (
              <div className="absolute bottom-2 right-3 text-xs text-white/60">
                {inputValue.length}/2000
              </div>
            )}
          </div>
          <button
            type="submit"
            disabled={!canSubmit}
            className="flex-shrink-0 glass p-3 rounded-xl text-white hover:glow-hover disabled:opacity-50 disabled:cursor-not-allowed transition-all"
            aria-label="Send message"
          >
            {isLoading ? (
              <Loader2 className="h-5 w-5 animate-spin" />
            ) : (
              <Send className="h-5 w-5" />
            )}
          </button>
        </div>
        <div className="mt-2 text-xs text-white/60">
          Press Enter to send, Shift+Enter for new line
        </div>
      </div>
    </form>
  );
};

export default QueryInput;