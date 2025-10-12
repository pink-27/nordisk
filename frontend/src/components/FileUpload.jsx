// src/components/FileUpload.jsx

import { useState, useCallback } from 'react';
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

  const validateFile = useCallback((file) => {
    if (!supportedTypes[file.type]) {
      return { valid: false, error: 'Unsupported file type' };
    }
    if (file.size > 50 * 1024 * 1024) { // 50MB limit
      return { valid: false, error: 'File too large (max 50MB)' };
    }
    return { valid: true };
  }, [supportedTypes]);

  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };



  const handleFiles = useCallback((fileList) => {
    const newFiles = Array.from(fileList).map(file => {
      const validation = validateFile(file);
      return {
        id: Math.random().toString(36).substring(2, 11),
        file,
        name: file.name,
        size: file.size,
        type: file.type,
        ...validation
      };
    });

    setFiles(prev => [...prev, ...newFiles]);
  }, [validateFile]);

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

  return (
    <div className="max-w-4xl mx-auto p-6 space-y-8">
      {/* Header */}
      <div className="text-center space-y-4">
        <h1 className="text-3xl md:text-4xl font-semibold text-gray-900">
          Create New Chat
        </h1>
        <p className="text-gray-600 max-w-2xl mx-auto">
          Upload your documents to start an intelligent conversation with AI. 
          Supported formats include PDFs, Word documents, spreadsheets, and images.
        </p>
      </div>

      {/* Upload Area */}
      <div
        className={`relative p-12 text-center transition-all duration-300 rounded-xl border-2 border-dashed ${
          dragActive 
            ? 'border-blue-400 bg-blue-50' 
            : 'border-gray-300 bg-gray-50 hover:border-gray-400 hover:bg-gray-100'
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

        <Upload className={`mx-auto h-12 w-12 mb-4 ${dragActive ? 'text-blue-500' : 'text-gray-400'}`} />
        <h3 className="text-xl font-medium text-gray-900 mb-2">
          Drop files here or click to browse
        </h3>
        <p className="text-sm text-gray-500 mb-4">
          PDF, DOCX, TXT, CSV, XLSX, Images (max 50MB each)
        </p>
        <div className="flex flex-wrap justify-center gap-2 text-xs text-gray-400">
          {Object.entries(supportedTypes).map(([type, info]) => (
            <span key={type} className="px-2 py-1 bg-white rounded-md border">
              {info.label}
            </span>
          ))}
        </div>
      </div>

      {/* File List */}
      {files.length > 0 && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-medium text-gray-900">
              Uploaded Files ({files.length})
            </h3>
            <button
              onClick={() => setFiles([])}
              className="text-sm text-gray-500 hover:text-gray-700 transition-colors"
            >
              Clear all
            </button>
          </div>

          <div className="space-y-3">
            {files.map((fileItem) => {
              const typeInfo = supportedTypes[fileItem.type] || { icon: File, label: 'Unknown', color: 'text-gray-500' };
              const IconComponent = typeInfo.icon;

              return (
                <div
                  key={fileItem.id}
                  className={`flex items-center justify-between p-4 rounded-lg border transition-all duration-200 ${
                    fileItem.valid 
                      ? 'bg-white border-gray-200 hover:border-gray-300' 
                      : 'bg-red-50 border-red-200'
                  }`}
                >
                  <div className="flex items-center space-x-3">
                    <IconComponent
                      className={`h-8 w-8 ${fileItem.valid ? typeInfo.color : 'text-red-500'}`}
                    />
                    <div className="flex-1 min-w-0">
                      <p className={`font-medium truncate ${fileItem.valid ? 'text-gray-900' : 'text-red-900'}`}>
                        {fileItem.name}
                      </p>
                      <div className="flex items-center space-x-3 mt-1">
                        <p className={`text-sm ${fileItem.valid ? 'text-gray-500' : 'text-red-700'}`}>
                          {formatFileSize(fileItem.size)}
                        </p>
                        {fileItem.valid ? (
                          <div className="flex items-center space-x-1">
                            <CheckCircle className="h-4 w-4 text-green-500" />
                            <span className="text-xs text-green-600">Valid</span>
                          </div>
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
                    className="p-2 text-gray-400 hover:text-red-500 hover:bg-red-50 rounded-md transition-colors"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Action Buttons */}
      {files.length > 0 && (
        <div className="space-y-4">
          {error && (
            <div className="p-4 bg-red-50 border border-red-200 rounded-lg" role="alert">
              <div className="flex items-center space-x-2">
                <AlertCircle className="h-5 w-5 text-red-500" />
                <p className="text-sm text-red-800">
                  <span className="font-medium">Upload failed:</span> {error}
                </p>
              </div>
            </div>
          )}
          
          <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
            <div className="flex items-center space-x-4">
              <div className="text-sm text-gray-600">
                {validFiles.length} valid file{validFiles.length !== 1 ? 's' : ''} ready
                {invalidFiles.length > 0 && (
                  <span className="text-red-600 ml-2">
                    ({invalidFiles.length} invalid)
                  </span>
                )}
              </div>
            </div>
            
            <button
              onClick={handleCreateChat}
              disabled={validFiles.length === 0 || uploading}
              className={`px-6 py-2.5 rounded-lg font-medium transition-all duration-200 ${
                validFiles.length === 0 || uploading
                  ? 'bg-gray-300 text-gray-500 cursor-not-allowed'
                  : 'bg-blue-600 text-white hover:bg-blue-700 focus:ring-2 focus:ring-blue-500 focus:ring-offset-2'
              }`}
            >
              {uploading ? (
                <div className="flex items-center space-x-2">
                  <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                  <span>Creating chat...</span>
                </div>
              ) : (
                'Create Chat'
              )}
            </button>
          </div>
        </div>
      )}


    </div>
  );
};

export default FileUpload;