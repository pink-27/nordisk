import React, { useState } from 'react';
import DocumentUpload from '../components/DocumentUpload';
import DocumentList from '../components/DocumentList';
import type { Document } from '../types';
import { 
  Upload as UploadIcon, 
  FileText, 
  CheckCircle, 
  AlertCircle, 
  Clock,
  Shield,
  Zap,
  Database
} from 'lucide-react';

const Upload: React.FC = () => {
  const userId = 'demo-user';
  const [uploadedDocuments, setUploadedDocuments] = useState<Document[]>([]);
  const [refreshTrigger, setRefreshTrigger] = useState(0);
  const [notification, setNotification] = useState<{
    type: 'success' | 'error';
    message: string;
  } | null>(null);

  const handleUploadSuccess = (documents: Document[]) => {
    const validDocuments = documents.filter(doc => doc && doc.id);
    setUploadedDocuments(prev => [...prev, ...validDocuments]);
    setRefreshTrigger(prev => prev + 1);
    setNotification({
      type: 'success',
      message: `Successfully uploaded ${validDocuments.length} document${validDocuments.length > 1 ? 's' : ''}`
    });
    setTimeout(() => setNotification(null), 5000);
  };

  const handleUploadError = (error: string) => {
    setNotification({
      type: 'error',
      message: error
    });
    setTimeout(() => setNotification(null), 5000);
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'completed': return <CheckCircle className="w-4 h-4 text-green-400" />;
      case 'processing': return <Clock className="w-4 h-4 text-blue-400 animate-spin" />;
      case 'failed': return <AlertCircle className="w-4 h-4 text-red-400" />;
      default: return <FileText className="w-4 h-4 text-gray-400" />;
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'glass text-green-300 border-green-400/30';
      case 'processing': return 'glass text-blue-300 border-blue-400/30';
      case 'failed': return 'glass text-red-300 border-red-400/30';
      default: return 'glass text-gray-300 border-gray-400/30';
    }
  };

  const features = [
    {
      icon: <Shield className="w-6 h-6" />,
      title: "Secure Upload",
      description: "End-to-end encryption for all document transfers"
    },
    {
      icon: <Zap className="w-6 h-6" />,
      title: "Fast Processing",
      description: "AI-powered document analysis in seconds"
    },
    {
      icon: <Database className="w-6 h-6" />,
      title: "Smart Indexing",
      description: "Automatic categorization and searchable content"
    }
  ];

  return (
    <div className="min-h-screen p-6 space-y-8">
      {/* Page Header */}
      <div className="max-w-7xl mx-auto">
        <div className="glass-card rounded-2xl p-8">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-4xl font-bold text-white mb-2">Upload Documents</h1>
              <p className="text-white/70 text-lg">Upload your audit documents for AI-powered analysis</p>
            </div>
            <div className="glass rounded-xl p-4">
              <UploadIcon className="w-12 h-12 text-white" />
            </div>
          </div>
        </div>
      </div>

      {/* Notification */}
      {notification && (
        <div className="max-w-7xl mx-auto">
          <div className={`glass-card rounded-xl p-4 border-l-4 ${
            notification.type === 'success' 
              ? 'border-green-400 bg-green-400/10' 
              : 'border-red-400 bg-red-400/10'
          }`}>
            <p className="text-white font-medium">{notification.message}</p>
          </div>
        </div>
      )}

      {/* Features */}
      <div className="max-w-7xl mx-auto">
        <div className="grid md:grid-cols-3 gap-6 mb-8">
          {features.map((feature, index) => (
            <div key={index} className="glass-card rounded-xl p-6 text-center">
              <div className="text-white mb-4 flex justify-center">
                {feature.icon}
              </div>
              <h3 className="text-lg font-semibold text-white mb-2">{feature.title}</h3>
              <p className="text-white/70 text-sm">{feature.description}</p>
            </div>
          ))}
        </div>
      </div>

      {/* File Upload Component */}
      <div className="max-w-7xl mx-auto">
        <DocumentUpload 
          onUploadSuccess={handleUploadSuccess}
          onUploadError={handleUploadError}
          maxFiles={10}
          maxFileSize={50 * 1024 * 1024}
          userId={userId}
        />
      </div>

      {/* Recently Uploaded Documents */}
      {uploadedDocuments.length > 0 && (
        <div className="max-w-7xl mx-auto">
          <div className="glass-card rounded-2xl p-8">
            <h3 className="text-2xl font-bold text-white mb-6">Recently Uploaded</h3>
            <div className="space-y-4">
              {uploadedDocuments.filter(doc => doc && doc.id).map((doc) => (
                <div key={doc.id} className="glass rounded-xl p-4 hover:glow-hover">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-4">
                      <FileText className="w-8 h-8 text-white/70" />
                      <div>
                        <p className="text-lg font-semibold text-white">{doc.originalName}</p>
                        <p className="text-white/70 text-sm">
                          Version {doc.version} • Uploaded {new Date(doc.uploadDate).toLocaleString()}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center space-x-3">
                      <div className={`px-3 py-1 rounded-full text-sm font-medium flex items-center space-x-2 ${getStatusColor(doc.processingStatus)}`}>
                        {getStatusIcon(doc.processingStatus)}
                        <span>{doc.processingStatus}</span>
                      </div>
                      {doc.isLatestVersion && (
                        <div className="glass px-3 py-1 rounded-full text-sm font-medium text-blue-300 border-blue-400/30">
                          Latest
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* All Documents List */}
      <div className="max-w-7xl mx-auto">
        <div className="glass-card rounded-2xl p-8">
          <h3 className="text-2xl font-bold text-white mb-6">All Documents</h3>
          <DocumentList 
            refreshTrigger={refreshTrigger}
            onDocumentSelect={(document) => {
              console.log('Selected document:', document);
            }}
            showActions={true}
            userId={userId}
          />
        </div>
      </div>

      {/* Upload Guidelines */}
      <div className="max-w-7xl mx-auto">
        <div className="glass-card rounded-2xl p-8">
          <h3 className="text-2xl font-bold text-white mb-6">Upload Guidelines</h3>
          <div className="grid md:grid-cols-2 gap-6">
            <div className="space-y-4">
              <div className="flex items-center space-x-3">
                <CheckCircle className="w-5 h-5 text-green-400" />
                <span className="text-white">Supported formats: PDF, DOCX, TXT, Excel, Images</span>
              </div>
              <div className="flex items-center space-x-3">
                <CheckCircle className="w-5 h-5 text-green-400" />
                <span className="text-white">Maximum file size: 50MB per file</span>
              </div>
              <div className="flex items-center space-x-3">
                <CheckCircle className="w-5 h-5 text-green-400" />
                <span className="text-white">Upload up to 10 files at once</span>
              </div>
              <div className="flex items-center space-x-3">
                <CheckCircle className="w-5 h-5 text-green-400" />
                <span className="text-white">Automatic processing and indexing</span>
              </div>
            </div>
            <div className="space-y-4">
              <div className="flex items-center space-x-3">
                <CheckCircle className="w-5 h-5 text-green-400" />
                <span className="text-white">Duplicate detection and versioning</span>
              </div>
              <div className="flex items-center space-x-3">
                <CheckCircle className="w-5 h-5 text-green-400" />
                <span className="text-white">Failed uploads can be retried</span>
              </div>
              <div className="flex items-center space-x-3">
                <CheckCircle className="w-5 h-5 text-green-400" />
                <span className="text-white">Real-time processing status</span>
              </div>
              <div className="flex items-center space-x-3">
                <CheckCircle className="w-5 h-5 text-green-400" />
                <span className="text-white">Secure encrypted storage</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Upload;