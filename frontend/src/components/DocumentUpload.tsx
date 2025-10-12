import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { 
  Upload, 
  File, 
  X, 
  FileText, 
  Image, 
  FileSpreadsheet, 
  AlertCircle, 
  CheckCircle,
  RefreshCw,
  Clock,
  Loader2
} from 'lucide-react';
import { documentService } from '../services';
import type { Document } from '../types';

interface FileItem {
  id: string;
  file: File;
  name: string;
  size: number;
  type: string;
  valid: boolean;
  error?: string;
  uploadProgress?: number;
  uploadStatus: 'pending' | 'uploading' | 'completed' | 'failed';
  document?: Document;
  retryCount: number;
}

interface DocumentUploadProps {
  onUploadSuccess?: (documents: Document[]) => void;
  onUploadError?: (error: string) => void;
  maxFiles?: number;
  maxFileSize?: number; // in bytes
  userId?: string; // User ID for uploads
}

const DocumentUpload: React.FC<DocumentUploadProps> = ({
  onUploadSuccess,
  onUploadError,
  maxFiles = 10,
  maxFileSize = 50 * 1024 * 1024, // 50MB
  userId = 'demo-user' // Default user ID
}) => {
  const [files, setFiles] = useState<FileItem[]>([]);
  const [isUploading, setIsUploading] = useState(false);

  const supportedTypes = {
    'application/pdf': { icon: FileText, label: 'PDF', color: 'text-red-500' },
    'text/plain': { icon: FileText, label: 'TXT', color: 'text-gray-500' },
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': { 
      icon: FileText, label: 'DOCX', color: 'text-blue-500' 
    },
    'application/vnd.ms-excel': { icon: FileSpreadsheet, label: 'XLS', color: 'text-green-500' },
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': { 
      icon: FileSpreadsheet, label: 'XLSX', color: 'text-green-500' 
    },
    'text/csv': { icon: FileSpreadsheet, label: 'CSV', color: 'text-green-500' },
    'image/jpeg': { icon: Image, label: 'JPG', color: 'text-purple-500' },
    'image/png': { icon: Image, label: 'PNG', color: 'text-purple-500' },
    'image/gif': { icon: Image, label: 'GIF', color: 'text-purple-500' },
  };

  const formatFileSize = (bytes: number): string => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const validateFile = (file: File): { valid: boolean; error?: string } => {
    if (!supportedTypes[file.type as keyof typeof supportedTypes]) {
      return { valid: false, error: 'Unsupported file type' };
    }
    if (file.size > maxFileSize) {
      return { valid: false, error: `File too large (max ${formatFileSize(maxFileSize)})` };
    }
    return { valid: true };
  };

  const onDrop = useCallback((acceptedFiles: File[], rejectedFiles: any[]) => {
    // Handle rejected files
    if (rejectedFiles.length > 0) {
      const rejectedMessages = rejectedFiles.map(({ file, errors }) => 
        `${file.name}: ${errors.map((e: any) => e.message).join(', ')}`
      ).join('\n');
      onUploadError?.(rejectedMessages);
    }

    // Process accepted files
    const newFiles: FileItem[] = acceptedFiles.map(file => {
      const validation = validateFile(file);
      return {
        id: Math.random().toString(36).substr(2, 9),
        file,
        name: file.name,
        size: file.size,
        type: file.type,
        ...validation,
        uploadStatus: 'pending' as const,
        retryCount: 0
      };
    });

    setFiles(prev => {
      const combined = [...prev, ...newFiles];
      if (combined.length > maxFiles) {
        onUploadError?.(`Maximum ${maxFiles} files allowed. Some files were not added.`);
        return combined.slice(0, maxFiles);
      }
      return combined;
    });
  }, [maxFiles, maxFileSize, onUploadError]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    maxFiles,
    maxSize: maxFileSize,
    accept: {
      'application/pdf': ['.pdf'],
      'text/plain': ['.txt'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'application/vnd.ms-excel': ['.xls'],
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'],
      'text/csv': ['.csv'],
      'image/jpeg': ['.jpg', '.jpeg'],
      'image/png': ['.png'],
      'image/gif': ['.gif']
    }
  });

  const removeFile = (id: string) => {
    setFiles(prev => prev.filter(f => f.id !== id));
  };

  const retryUpload = async (fileItem: FileItem) => {
    if (fileItem.retryCount >= 3) {
      onUploadError?.(`Maximum retry attempts reached for ${fileItem.name}`);
      return;
    }

    setFiles(prev => prev.map(f => 
      f.id === fileItem.id 
        ? { ...f, uploadStatus: 'uploading', retryCount: f.retryCount + 1 }
        : f
    ));

    try {
      const result = await documentService.uploadDocument(
        fileItem.file,
        userId,
        (progress) => {
          setFiles(prev => prev.map(f => 
            f.id === fileItem.id ? { ...f, uploadProgress: progress } : f
          ));
        }
      );

      setFiles(prev => prev.map(f => 
        f.id === fileItem.id 
          ? { 
              ...f, 
              uploadStatus: 'completed', 
              uploadProgress: 100,
              document: result.document 
            }
          : f
      ));
    } catch (error: any) {
      setFiles(prev => prev.map(f => 
        f.id === fileItem.id 
          ? { 
              ...f, 
              uploadStatus: 'failed', 
              error: error.message || 'Upload failed'
            }
          : f
      ));
    }
  };

  const uploadFiles = async () => {
    const validFiles = files.filter(f => f.valid && f.uploadStatus === 'pending');
    if (validFiles.length === 0) return;

    setIsUploading(true);

    try {
      // Update all valid files to uploading status
      setFiles(prev => prev.map(f => 
        f.valid && f.uploadStatus === 'pending' 
          ? { ...f, uploadStatus: 'uploading' }
          : f
      ));

      // Upload files concurrently with progress tracking
      const uploadPromises = validFiles.map(async (fileItem) => {
        try {
          const result = await documentService.uploadDocument(
            fileItem.file,
            userId,
            (progress) => {
              setFiles(prev => prev.map(f => 
                f.id === fileItem.id ? { ...f, uploadProgress: progress } : f
              ));
            }
          );

          setFiles(prev => prev.map(f => 
            f.id === fileItem.id 
              ? { 
                  ...f, 
                  uploadStatus: 'completed', 
                  uploadProgress: 100,
                  document: result.document 
                }
              : f
          ));

          return result.document;
        } catch (error: any) {
          setFiles(prev => prev.map(f => 
            f.id === fileItem.id 
              ? { 
                  ...f, 
                  uploadStatus: 'failed', 
                  error: error.message || 'Upload failed'
                }
              : f
          ));
          throw error;
        }
      });

      const results = await Promise.allSettled(uploadPromises);
      const successfulUploads = results
        .filter((result): result is PromiseFulfilledResult<Document> => result.status === 'fulfilled')
        .map(result => result.value);

      if (successfulUploads.length > 0) {
        console.log('Successful uploads:', successfulUploads);
        onUploadSuccess?.(successfulUploads);
      }

      const failedUploads = results.filter(result => result.status === 'rejected');
      if (failedUploads.length > 0) {
        onUploadError?.(`${failedUploads.length} files failed to upload`);
      }

    } catch (error: any) {
      onUploadError?.(error.message || 'Upload failed');
    } finally {
      setIsUploading(false);
    }
  };

  const clearAll = () => {
    setFiles([]);
  };

  const validFiles = files.filter(f => f.valid);
  const invalidFiles = files.filter(f => !f.valid);
  const pendingFiles = files.filter(f => f.uploadStatus === 'pending');
  const completedFiles = files.filter(f => f.uploadStatus === 'completed');
  const failedFiles = files.filter(f => f.uploadStatus === 'failed');

  return (
    <div className="space-y-6">
      {/* Upload Area */}
      <div
        {...getRootProps()}
        className={`relative glass-card border-2 border-dashed rounded-2xl p-8 text-center transition-all cursor-pointer ${
          isDragActive 
            ? 'border-blue-400 glow scale-105' 
            : 'border-white/20 hover:border-white/40 hover:glow-hover'
        }`}
      >
        <input {...getInputProps()} />
        
        <Upload className={`mx-auto h-12 w-12 mb-4 transition-colors ${
          isDragActive ? 'text-blue-400' : 'text-white/70'
        }`} />
        
        <h3 className="text-lg font-medium text-white mb-2">
          {isDragActive ? 'Drop files here' : 'Drop files here or click to browse'}
        </h3>
        
        <p className="text-sm text-white/70">
          Support for PDF, DOCX, TXT, CSV, XLSX, and image files up to {formatFileSize(maxFileSize)} each
        </p>
        
        <p className="text-xs text-white/60 mt-2">
          Maximum {maxFiles} files allowed
        </p>
      </div>

      {/* File List */}
      {files.length > 0 && (
        <div className="glass-card rounded-2xl p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-medium text-white">
              Files ({files.length})
            </h3>
            
            <div className="flex items-center space-x-2 text-sm">
              {completedFiles.length > 0 && (
                <span className="glass px-3 py-1 rounded-full text-green-300 border-green-400/30">
                  {completedFiles.length} completed
                </span>
              )}
              {failedFiles.length > 0 && (
                <span className="glass px-3 py-1 rounded-full text-red-300 border-red-400/30">
                  {failedFiles.length} failed
                </span>
              )}
              {invalidFiles.length > 0 && (
                <span className="glass px-3 py-1 rounded-full text-amber-300 border-amber-400/30">
                  {invalidFiles.length} invalid
                </span>
              )}
            </div>
          
          
          <div className="space-y-3">
            {files.map((fileItem) => {
              const typeInfo = supportedTypes[fileItem.type as keyof typeof supportedTypes] || { 
                icon: File, label: 'Unknown', color: 'text-gray-500' 
              };
              const IconComponent = typeInfo.icon;
              
              return (
                <div
                  key={fileItem.id}
                  className={`flex items-center justify-between p-4 glass rounded-xl transition-all hover:glow-hover ${
                    fileItem.valid 
                      ? fileItem.uploadStatus === 'completed'
                        ? 'border-green-400/30 bg-green-400/10'
                        : fileItem.uploadStatus === 'failed'
                        ? 'border-red-400/30 bg-red-400/10'
                        : fileItem.uploadStatus === 'uploading'
                        ? 'border-blue-400/30 bg-blue-400/10'
                        : 'border-white/20'
                      : 'border-red-400/30 bg-red-400/10'
                  }`}
                >
                  <div className="flex items-center space-x-3 flex-1 min-w-0">
                    <IconComponent className={`h-8 w-8 ${typeInfo.color} flex-shrink-0`} />
                    
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-white truncate">
                        {fileItem.name}
                      </p>
                      
                      <div className="flex items-center space-x-2 mt-1">
                        <p className="text-sm text-white/70">
                          {formatFileSize(fileItem.size)}
                        </p>
                        
                        {/* Status indicators */}
                        {fileItem.valid ? (
                          <>
                            {fileItem.uploadStatus === 'completed' && (
                              <div className="flex items-center space-x-1">
                                <CheckCircle className="h-4 w-4 text-green-400" />
                                <span className="text-xs text-green-300">Completed</span>
                                {fileItem.document && (
                                  <span className="text-xs text-white/60">
                                    v{fileItem.document.version}
                                  </span>
                                )}
                              </div>
                            )}
                            
                            {fileItem.uploadStatus === 'uploading' && (
                              <div className="flex items-center space-x-1">
                                <Loader2 className="h-4 w-4 text-blue-400 animate-spin" />
                                <span className="text-xs text-blue-300">
                                  {fileItem.uploadProgress || 0}%
                                </span>
                              </div>
                            )}
                            
                            {fileItem.uploadStatus === 'failed' && (
                              <div className="flex items-center space-x-1">
                                <AlertCircle className="h-4 w-4 text-red-400" />
                                <span className="text-xs text-red-300">
                                  {fileItem.error || 'Upload failed'}
                                </span>
                              </div>
                            )}
                            
                            {fileItem.uploadStatus === 'pending' && (
                              <div className="flex items-center space-x-1">
                                <Clock className="h-4 w-4 text-white/60" />
                                <span className="text-xs text-white/70">Pending</span>
                              </div>
                            )}
                          </>
                        ) : (
                          <div className="flex items-center space-x-1">
                            <AlertCircle className="h-4 w-4 text-red-400" />
                            <span className="text-xs text-red-300">{fileItem.error}</span>
                          </div>
                        )}
                      </div>
                      
                      {/* Progress bar for uploading files */}
                      {fileItem.uploadStatus === 'uploading' && (
                        <div className="mt-2">
                          <div className="w-full glass rounded-full h-2">
                            <div 
                              className="bg-gradient-to-r from-blue-400 to-blue-600 h-2 rounded-full transition-all duration-300"
                              style={{ width: `${fileItem.uploadProgress || 0}%` }}
                            />
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                  
                  <div className="flex items-center space-x-2 ml-4">
                    {/* Retry button for failed uploads */}
                    {fileItem.uploadStatus === 'failed' && fileItem.retryCount < 3 && (
                      <button
                        onClick={() => retryUpload(fileItem)}
                        className="p-2 glass rounded-lg hover:glow-hover transition-all"
                        title="Retry upload"
                      >
                        <RefreshCw className="h-4 w-4 text-white" />
                      </button>
                    )}
                    
                    {/* Remove button */}
                    <button
                      onClick={() => removeFile(fileItem.id)}
                      className="p-2 glass rounded-lg hover:glow-hover transition-all"
                      title="Remove file"
                    >
                      <X className="h-4 w-4 text-white" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        
     

          {/* Action Buttons */}
          <div className="flex justify-between items-center pt-4 border-t border-white/10">
            <div className="text-sm text-white/70">
              {validFiles.length} valid files
              {pendingFiles.length > 0 && (
                <span className="text-blue-300 ml-2">
                  ({pendingFiles.length} ready to upload)
                </span>
              )}
            </div>
            
            <div className="flex space-x-3">
              <button
                onClick={clearAll}
                disabled={isUploading}
                className="px-4 py-2 text-sm font-medium text-white glass rounded-xl hover:glow-hover disabled:opacity-50 disabled:cursor-not-allowed transition-all"
              >
                Clear All
              </button>
              
              <button
                onClick={uploadFiles}
                disabled={pendingFiles.length === 0 || isUploading}
                className="px-6 py-2 text-sm font-medium text-white glass rounded-xl hover:glow-hover disabled:opacity-50 disabled:cursor-not-allowed transition-all flex items-center space-x-2"
              >
                {isUploading && <Loader2 className="h-4 w-4 animate-spin" />}
                <span>
                  {isUploading ? 'Uploading...' : `Upload ${pendingFiles.length} Files`}
                </span>
              </button>
            </div>
          </div>
        </div></div>
      )}

      {/* Supported Formats */}
      <div className="glass-card rounded-2xl p-6">
        <h4 className="text-sm font-medium text-white mb-4">Supported Formats</h4>
        <div className="flex flex-wrap gap-2">
          {Object.entries(supportedTypes).map(([type, info]) => (
            <span
              key={type}
              className="inline-flex items-center px-3 py-1 glass rounded-full text-xs font-medium text-white"
            >
              <info.icon className={`w-3 h-3 mr-1 ${info.color}`} >
              {info.icon.label}
              </info.icon>
            </span>
          ))}
        </div>
      </div>
    </div>
  );
};

export default DocumentUpload;