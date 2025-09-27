// src/components/FileUpload.jsx

import React, { useState, useCallback } from 'react';
import { Upload, File, X, FileText, Image, FileSpreadsheet, AlertCircle, CheckCircle } from 'lucide-react';

const FileUpload = ({ onUploadSuccess, apiBaseUrl }) => {
  const [files, setFiles] = useState([]);
  const [dragActive, setDragActive] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState(null); // Added state for API errors

  // ... (keep all your existing functions: supportedTypes, formatFileSize, validateFile, etc.)
  const supportedTypes = {
    'application/pdf': { icon: FileText, label: 'PDF', color: 'text-red-500' },
    'text/plain': { icon: FileText, label: 'TXT', color: 'text-gray-500' },
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': { icon: FileText, label: 'DOCX', color: 'text-blue-500' },
    'application/vnd.ms-excel': { icon: FileSpreadsheet, label: 'XLS', color: 'text-green-500' },
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': { icon: FileSpreadsheet, label: 'XLSX', color: 'text-green-500' },
    'text/csv': { icon: FileSpreadsheet, label: 'CSV', color: 'text-green-500' },
    'image/jpeg': { icon: Image, label: 'JPG', color: 'text-purple-500' },
    'image/png': { icon: Image, label: 'PNG', color: 'text-purple-500' },
    'image/gif': { icon: Image, label: 'GIF', color: 'text-purple-500' },
  };

  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const validateFile = (file) => {
    if (!supportedTypes[file.type]) {
      return { valid: false, error: 'Unsupported file type' };
    }
    if (file.size > 50 * 1024 * 1024) { // 50MB limit
      return { valid: false, error: 'File too large (max 50MB)' };
    }
    return { valid: true };
  };

  const handleFiles = useCallback((fileList) => {
    const newFiles = Array.from(fileList).map(file => {
      const validation = validateFile(file);
      return {
        id: Math.random().toString(36).substr(2, 9),
        file,
        name: file.name,
        size: file.size,
        type: file.type,
        ...validation
      };
    });

    setFiles(prev => [...prev, ...newFiles]);
  }, []);

  const handleDrag = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  }, []);

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFiles(e.dataTransfer.files);
    }
  }, [handleFiles]);

  const handleFileInput = useCallback((e) => {
    if (e.target.files && e.target.files[0]) {
      handleFiles(e.target.files);
    }
  }, [handleFiles]);

  const removeFile = (id) => {
    setFiles(prev => prev.filter(f => f.id !== id));
  };
  
  const handleCreateChat = async () => {
    const validFiles = files.filter(f => f.valid);
    if (validFiles.length === 0) return;

    setUploading(true);
    setError(null); // Clear previous errors

    const formData = new FormData();
    validFiles.forEach(fileItem => {
      // The key 'files' must match the backend (`upload.array('files', 10)`)
      formData.append('files', fileItem.file);
    });

    try {
      const response = await fetch(`${apiBaseUrl}/api/upload`, {
        method: 'POST',
        body: formData,
      });
      
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || `Server error: ${response.status}`);
      }
      
      const data = await response.json();
      
      // Call the success handler passed from App.jsx to switch views
      onUploadSuccess(data); 

    } catch (err) {
      console.error('Error creating chat:', err);
      setError(err.message || 'An unexpected error occurred during upload.');
    } finally {
      setUploading(false);
    }
  };

  const validFiles = files.filter(f => f.valid);
  const invalidFiles = files.filter(f => !f.valid);

  // The entire JSX from your original component remains the same.
  // I've added a small section to display any upload errors.
  return (
    <div className="max-w-4xl mx-auto p-6">
       {/* ... (keep your existing JSX for the header and upload area) */}
       <div className="text-center mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">Create New Chat</h1>
        <p className="text-gray-600">Upload your documents to start a conversation with AI</p>
      </div>

      {/* Upload Area */}
      <div
        className={`relative border-2 border-dashed rounded-lg p-8 text-center transition-colors ${
          dragActive 
            ? 'border-blue-400 bg-blue-50' 
            : 'border-gray-300 hover:border-gray-400'
        }`}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
      >
        <input
          type="file"
          multiple
          onChange={handleFileInput}
          accept=".pdf,.txt,.docx,.xlsx,.xls,.csv,.jpg,.jpeg,.png,.gif"
          className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
        />
        
        <Upload className="mx-auto h-12 w-12 text-gray-400 mb-4" />
        <h3 className="text-lg font-medium text-gray-900 mb-2">
          Drop files here or click to browse
        </h3>
        <p className="text-sm text-gray-500">
          Support for PDF, DOCX, TXT, CSV, XLSX, and image files up to 50MB each
        </p>
      </div>

      {/* File List */}
      {files.length > 0 && (
        <div className="mt-8">
          <h3 className="text-lg font-medium text-gray-900 mb-4">
            Uploaded Files ({files.length})
          </h3>
          
          <div className="space-y-3">
            {files.map((fileItem) => {
              const typeInfo = supportedTypes[fileItem.type] || { icon: File, label: 'Unknown', color: 'text-gray-500' };
              const IconComponent = typeInfo.icon;
              
              return (
                <div
                  key={fileItem.id}
                  className={`flex items-center justify-between p-4 border rounded-lg ${
                    fileItem.valid ? 'border-gray-200 bg-white' : 'border-red-200 bg-red-50'
                  }`}
                >
                  <div className="flex items-center space-x-3">
                    <IconComponent className={`h-8 w-8 ${typeInfo.color}`} />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-gray-900 truncate">
                        {fileItem.name}
                      </p>
                      <div className="flex items-center space-x-2">
                        <p className="text-sm text-gray-500">
                          {formatFileSize(fileItem.size)}
                        </p>
                        {fileItem.valid ? (
                          <CheckCircle className="h-4 w-4 text-green-500" />
                        ) : (
                          <div className="flex items-center space-x-1">
                            <AlertCircle className="h-4 w-4 text-red-500" />
                            <span className="text-xs text-red-600">{fileItem.error}</span>
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                  
                  <button
                    onClick={() => removeFile(fileItem.id)}
                    className="ml-4 p-1 hover:bg-gray-100 rounded-full transition-colors"
                  >
                    <X className="h-4 w-4 text-gray-500" />
                  </button>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Action Buttons */}
      {files.length > 0 && (
        <div className="mt-8">
          {error && (
            <div className="my-4 p-3 bg-red-100 border border-red-400 text-red-700 rounded-lg text-center" role="alert">
              <p><strong>Upload Failed:</strong> {error}</p>
            </div>
          )}
          <div className="flex justify-between items-center">
            <div className="text-sm text-gray-600">
              {validFiles.length} valid files ready
              {invalidFiles.length > 0 && (
                <span className="text-red-600 ml-2">
                  ({invalidFiles.length} invalid)
                </span>
              )}
            </div>
            <div className="flex space-x-3">
              <button
                onClick={() => setFiles([])}
                className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 transition-colors"
              >
                Clear All
              </button>
              <button
                onClick={handleCreateChat}
                disabled={validFiles.length === 0 || uploading}
                className="px-6 py-2 text-sm font-medium text-white bg-blue-600 border border-transparent rounded-md hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
              >
                {uploading ? 'Creating Chat...' : 'Create Chat'}
              </button>
            </div>
          </div>
        </div>
      )}

       {/* Supported Formats */}
       <div className="mt-8 p-4 bg-gray-50 rounded-lg">
        <h4 className="text-sm font-medium text-gray-900 mb-2">Supported Formats</h4>
        <div className="flex flex-wrap gap-2">
          {Object.entries(supportedTypes).map(([type, info]) => (
            <span
              key={type}
              className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-white text-gray-700 border border-gray-200"
            >
              <info.icon className={`w-3 h-3 mr-1 ${info.color}`} />
              {info.label}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
};

export default FileUpload;