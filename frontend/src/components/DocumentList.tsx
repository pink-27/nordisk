import React, { useState, useEffect } from 'react';
import { 
  FileText, 
  Image, 
  FileSpreadsheet, 
  File,
  Search,
  Filter,
  Download,
  Trash2,
  RefreshCw,
  Clock,
  CheckCircle,
  AlertCircle,
  Loader2
} from 'lucide-react';
import { documentService } from '../services/documentService';
import type { Document } from '../types';

interface DocumentListProps {
  refreshTrigger?: number; // Used to trigger refresh from parent
  onDocumentSelect?: (document: Document) => void;
  showActions?: boolean;
  userId?: string; // User ID for fetching documents
}

const DocumentList: React.FC<DocumentListProps> = ({
  refreshTrigger = 0,
  onDocumentSelect,
  showActions = true,
  userId = 'demo-user' // Default user ID
}) => {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [sortBy, setSortBy] = useState<'name' | 'date' | 'size'>('date');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc');

  const fileTypeIcons = {
    'application/pdf': { icon: FileText, color: 'text-red-500' },
    'text/plain': { icon: FileText, color: 'text-gray-500' },
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': { 
      icon: FileText, color: 'text-blue-500' 
    },
    'application/vnd.ms-excel': { icon: FileSpreadsheet, color: 'text-green-500' },
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': { 
      icon: FileSpreadsheet, color: 'text-green-500' 
    },
    'text/csv': { icon: FileSpreadsheet, color: 'text-green-500' },
    'image/jpeg': { icon: Image, color: 'text-purple-500' },
    'image/png': { icon: Image, color: 'text-purple-500' },
    'image/gif': { icon: Image, color: 'text-purple-500' },
  };

  const formatFileSize = (bytes: number): string => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const formatDate = (dateString: string): string => {
    return new Date(dateString).toLocaleString();
  };

  const loadDocuments = async () => {
    try {
      setLoading(true);
      setError(null);
      const docs = await documentService.getDocuments(userId);
      setDocuments(docs);
    } catch (err: any) {
      setError(err.message || 'Failed to load documents');
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (documentId: string) => {
    if (!window.confirm('Are you sure you want to delete this document?')) {
      return;
    }

    try {
      await documentService.deleteDocument(documentId);
      setDocuments(prev => prev.filter(doc => doc.id !== documentId));
    } catch (err: any) {
      setError(err.message || 'Failed to delete document');
    }
  };

  const getStatusIcon = (status: Document['processingStatus']) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className="h-4 w-4 text-green-500" />;
      case 'processing':
        return <Loader2 className="h-4 w-4 text-blue-500 animate-spin" />;
      case 'failed':
        return <AlertCircle className="h-4 w-4 text-red-500" />;
      case 'pending':
        return <Clock className="h-4 w-4 text-yellow-500" />;
      default:
        return <Clock className="h-4 w-4 text-gray-500" />;
    }
  };

  const getStatusColor = (status: Document['processingStatus']) => {
    switch (status) {
      case 'completed':
        return 'bg-green-100 text-green-800';
      case 'processing':
        return 'bg-blue-100 text-blue-800';
      case 'failed':
        return 'bg-red-100 text-red-800';
      case 'pending':
        return 'bg-yellow-100 text-yellow-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  // Filter and sort documents
  const filteredAndSortedDocuments = documents
    .filter(doc => {
      const matchesSearch = doc.originalName.toLowerCase().includes(searchTerm.toLowerCase()) ||
                           doc.normalizedName.toLowerCase().includes(searchTerm.toLowerCase());
      const matchesStatus = statusFilter === 'all' || doc.processingStatus === statusFilter;
      return matchesSearch && matchesStatus;
    })
    .sort((a, b) => {
      let comparison = 0;
      
      switch (sortBy) {
        case 'name':
          comparison = a.originalName.localeCompare(b.originalName);
          break;
        case 'date':
          comparison = new Date(a.uploadDate).getTime() - new Date(b.uploadDate).getTime();
          break;
        case 'size':
          comparison = a.fileSize - b.fileSize;
          break;
      }
      
      return sortOrder === 'asc' ? comparison : -comparison;
    });

  useEffect(() => {
    loadDocuments();
  }, [refreshTrigger, userId]);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-8">
        <Loader2 className="h-8 w-8 animate-spin text-blue-500" />
        <span className="ml-2 text-gray-600">Loading documents...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-4">
        <div className="flex items-center">
          <AlertCircle className="h-5 w-5 text-red-500 mr-2" />
          <p className="text-red-800">{error}</p>
        </div>
        <button
          onClick={loadDocuments}
          className="mt-2 text-sm text-red-600 hover:text-red-800 underline"
        >
          Try again
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Search and Filter Controls */}
      <div className="flex flex-col sm:flex-row gap-4">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
          <input
            type="text"
            placeholder="Search documents..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          />
        </div>
        
        <div className="flex gap-2">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          >
            <option value="all">All Status</option>
            <option value="completed">Completed</option>
            <option value="processing">Processing</option>
            <option value="pending">Pending</option>
            <option value="failed">Failed</option>
          </select>
          
          <select
            value={`${sortBy}-${sortOrder}`}
            onChange={(e) => {
              const [field, order] = e.target.value.split('-');
              setSortBy(field as 'name' | 'date' | 'size');
              setSortOrder(order as 'asc' | 'desc');
            }}
            className="px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          >
            <option value="date-desc">Newest First</option>
            <option value="date-asc">Oldest First</option>
            <option value="name-asc">Name A-Z</option>
            <option value="name-desc">Name Z-A</option>
            <option value="size-desc">Largest First</option>
            <option value="size-asc">Smallest First</option>
          </select>
          
          <button
            onClick={loadDocuments}
            className="px-3 py-2 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
            title="Refresh"
          >
            <RefreshCw className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* Document Count */}
      <div className="text-sm text-gray-600">
        {filteredAndSortedDocuments.length} of {documents.length} documents
        {searchTerm && ` matching "${searchTerm}"`}
      </div>

      {/* Document List */}
      {filteredAndSortedDocuments.length === 0 ? (
        <div className="text-center py-8 text-gray-500">
          {documents.length === 0 ? (
            <div>
              <FileText className="h-12 w-12 mx-auto mb-4 text-gray-300" />
              <p>No documents uploaded yet</p>
            </div>
          ) : (
            <p>No documents match your search criteria</p>
          )}
        </div>
      ) : (
        <div className="space-y-2">
          {filteredAndSortedDocuments.map((document) => {
            // Determine file type for icon (this would need to be added to Document type or inferred)
            const fileExtension = document.originalName.split('.').pop()?.toLowerCase();
            let fileType = 'application/octet-stream';
            
            if (fileExtension === 'pdf') fileType = 'application/pdf';
            else if (fileExtension === 'docx') fileType = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document';
            else if (fileExtension === 'txt') fileType = 'text/plain';
            else if (['xls', 'xlsx'].includes(fileExtension || '')) fileType = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet';
            else if (fileExtension === 'csv') fileType = 'text/csv';
            else if (['jpg', 'jpeg'].includes(fileExtension || '')) fileType = 'image/jpeg';
            else if (fileExtension === 'png') fileType = 'image/png';
            else if (fileExtension === 'gif') fileType = 'image/gif';

            const iconInfo = fileTypeIcons[fileType as keyof typeof fileTypeIcons] || { 
              icon: File, color: 'text-gray-500' 
            };
            const IconComponent = iconInfo.icon;

            return (
              <div
                key={document.id}
                className={`flex items-center justify-between p-4 border rounded-lg transition-colors ${
                  onDocumentSelect 
                    ? 'hover:bg-gray-50 cursor-pointer' 
                    : ''
                } ${document.processingStatus === 'failed' ? 'border-red-200 bg-red-50' : 'border-gray-200 bg-white'}`}
                onClick={() => onDocumentSelect?.(document)}
              >
                <div className="flex items-center space-x-3 flex-1 min-w-0">
                  <IconComponent className={`h-8 w-8 ${iconInfo.color} flex-shrink-0`} />
                  
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center space-x-2">
                      <p className="text-sm font-medium text-gray-900 truncate">
                        {document.originalName}
                      </p>
                      {document.isLatestVersion && (
                        <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                          Latest
                        </span>
                      )}
                    </div>
                    
                    <div className="flex items-center space-x-4 mt-1 text-xs text-gray-500">
                      <span>Version {document.version}</span>
                      <span>{formatFileSize(document.fileSize)}</span>
                      <span>{formatDate(document.uploadDate)}</span>
                    </div>
                  </div>
                </div>
                
                <div className="flex items-center space-x-3 ml-4">
                  {/* Processing Status */}
                  <div className="flex items-center space-x-1">
                    {getStatusIcon(document.processingStatus)}
                    <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${getStatusColor(document.processingStatus)}`}>
                      {document.processingStatus}
                    </span>
                  </div>
                  
                  {/* Actions */}
                  {showActions && (
                    <div className="flex items-center space-x-1">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          // Handle download - would need to implement download endpoint
                          console.log('Download document:', document.id);
                        }}
                        className="p-1 hover:bg-gray-100 rounded-full transition-colors"
                        title="Download"
                      >
                        <Download className="h-4 w-4 text-gray-500" />
                      </button>
                      
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDelete(document.id);
                        }}
                        className="p-1 hover:bg-gray-100 rounded-full transition-colors"
                        title="Delete"
                      >
                        <Trash2 className="h-4 w-4 text-gray-500" />
                      </button>
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

export default DocumentList;