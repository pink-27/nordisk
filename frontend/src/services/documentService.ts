import { apiClient } from "./apiClient";
import { Document } from "../types";

// Document-related API calls
export interface BackendUploadResponse {
  document_id: string;
  original_name: string;
  normalized_name: string;
  version: number;
  processing_status: "pending" | "processing" | "completed" | "failed";
  file_size: number;
  mime_type: string;
  checksum: string;
  message: string;
}

export interface UploadResponse {
  document: Document;
  message: string;
}

// Backend document response format
interface BackendDocument {
  id: string;
  original_name: string;
  normalized_name: string;
  version: number;
  file_path: string;
  extracted_text: string;
  processing_status: "pending" | "processing" | "completed" | "failed";
  embeddings: number[] | null;
  is_latest_version: boolean;
  created_at: string;
  updated_at: string;
  user_id: string;
  document_metadata: {
    file_size: number;
    mime_type: string;
    page_count: number | null;
    checksum: string;
    id: string;
    upload_date: string;
  };
}

export const documentService = {
  // Get all documents for a user
  async getDocuments(userId: string = "demo-user"): Promise<Document[]> {
    const backendDocuments = await apiClient.get<BackendDocument[]>(
      `/api/documents/user/${userId}`
    );

    // Convert backend format to frontend format
    return backendDocuments.map((doc) => ({
      id: doc.id,
      originalName: doc.original_name,
      normalizedName: doc.normalized_name,
      version: doc.version,
      fileSize: doc.document_metadata.file_size,
      uploadDate: doc.document_metadata.upload_date,
      processingStatus: doc.processing_status,
      isLatestVersion: doc.is_latest_version,
    }));
  },

  // Upload a single document
  async uploadDocument(
    file: File,
    userId: string,
    onProgress?: (progress: number) => void
  ): Promise<UploadResponse> {
    const backendResponse = await apiClient.uploadFile<BackendUploadResponse>(
      "/api/documents/upload",
      file,
      onProgress,
      { user_id: userId }
    );

    // Convert backend response to frontend format
    const document: Document = {
      id: backendResponse.document_id,
      originalName: backendResponse.original_name,
      normalizedName: backendResponse.normalized_name,
      version: backendResponse.version,
      fileSize: backendResponse.file_size,
      uploadDate: new Date().toISOString(), // Backend doesn't return this in upload response
      processingStatus: backendResponse.processing_status,
      isLatestVersion: true, // Assume new uploads are latest version
    };

    return {
      document,
      message: backendResponse.message,
    };
  },

  // Upload multiple documents
  async uploadMultipleDocuments(
    files: File[],
    userId: string,
    onProgress?: (fileIndex: number, progress: number) => void
  ): Promise<UploadResponse[]> {
    const uploadPromises = files.map((file, index) =>
      this.uploadDocument(
        file,
        userId,
        onProgress ? (progress) => onProgress(index, progress) : undefined
      )
    );

    return Promise.all(uploadPromises);
  },

  // Delete a document
  async deleteDocument(documentId: string): Promise<{ message: string }> {
    return apiClient.delete(`/api/documents/${documentId}`);
  },

  // Get document by ID
  async getDocument(documentId: string): Promise<Document> {
    return apiClient.get<Document>(`/api/documents/${documentId}`);
  },
};
