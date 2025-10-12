import React, { useState, useEffect } from 'react';
import { ChatInterface } from '../components/query';
import { Document } from '../types';
import { documentService } from '../services';
import { 
  Loader2
} from 'lucide-react';

const Query: React.FC = () => {
  const userId = 'demo-user';
  const [uploadedFiles, setUploadedFiles] = useState<Document[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);

  useEffect(() => {
    const fetchDocuments = async () => {
      try {
        setIsLoading(true);
        const documents = await documentService.getDocuments(userId);
        setUploadedFiles(documents);
      } catch (err: any) {
        console.error('Error fetching documents:', err);
        const errorMessage = err.message?.includes('CORS') || err.message?.includes('connect')
          ? 'Cannot connect to backend server. Please ensure the backend is running on http://localhost:8000 and restart it if you see CORS errors.'
          : 'Failed to load documents. Please refresh the page.';
        setError(errorMessage);
      } finally {
        setIsLoading(false);
      }
    };

    fetchDocuments();
  }, [userId]);

  const handleNewChat = () => {
    setSessionId(`session_${Date.now()}`);
    console.log('Starting new chat session');
  };



  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center p-6">
        <div className="glass-card rounded-2xl p-8 flex items-center space-x-4">
          <Loader2 className="h-12 w-12 animate-spin text-white" />
          <span className="text-white text-xl font-medium">Loading documents...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="h-[calc(100vh-5rem)] flex flex-col">
      {/* Chat Interface - Takes up full available space */}
      <div className="flex-1 p-4">
        <div className="max-w-7xl mx-auto h-full">
          <div className="glass-card rounded-2xl overflow-hidden h-full">
            <ChatInterface 
              sessionId={sessionId}
              uploadedFiles={uploadedFiles}
              onNewChat={handleNewChat}
            />
          </div>
        </div>
      </div>
    </div>
  );
};

export default Query;