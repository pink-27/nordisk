import { useCallback } from 'react';
import { useAppContext } from '../contexts';
import { useNotifications } from '../contexts';
import { documentService } from '../services';
import { Document } from '../types';
import { useApiRequest } from './useApiRequest';

export const useDocuments = (userId: string = 'demo-user') => {
  const { state, dispatch } = useAppContext();
  const { showError, showSuccess } = useNotifications();
  const { execute, isLoading, error } = useApiRequest<Document[]>();

  // Fetch all documents
  const fetchDocuments = useCallback(async () => {
    try {
      dispatch({ type: 'SET_LOADING', payload: true });
      const documents = await execute(() => documentService.getDocuments(userId));
      dispatch({ type: 'SET_DOCUMENTS', payload: documents });
      return documents;
    } catch (error: any) {
      showError('Failed to fetch documents', error.message);
      dispatch({ type: 'SET_ERROR', payload: error.message });
      throw error;
    } finally {
      dispatch({ type: 'SET_LOADING', payload: false });
    }
  }, [execute, dispatch, showError, userId]);

  // Upload single document
  const uploadDocument = useCallback(async (
    file: File,
    onProgress?: (progress: number) => void
  ) => {
    try {
      dispatch({ type: 'SET_LOADING', payload: true });
      const result = await documentService.uploadDocument(file, userId, onProgress);
      dispatch({ type: 'ADD_DOCUMENT', payload: result.document });
      showSuccess('Document uploaded', `${file.name} has been uploaded successfully`);
      return result.document;
    } catch (error: any) {
      showError('Upload failed', `Failed to upload ${file.name}: ${error.message}`);
      throw error;
    } finally {
      dispatch({ type: 'SET_LOADING', payload: false });
    }
  }, [dispatch, showError, showSuccess, userId]);

  // Upload multiple documents
  const uploadMultipleDocuments = useCallback(async (
    files: File[],
    onProgress?: (fileIndex: number, progress: number) => void
  ) => {
    try {
      dispatch({ type: 'SET_LOADING', payload: true });
      const results = await documentService.uploadMultipleDocuments(files, userId, onProgress);
      
      results.forEach(result => {
        dispatch({ type: 'ADD_DOCUMENT', payload: result.document });
      });
      
      showSuccess(
        'Documents uploaded', 
        `${files.length} document(s) uploaded successfully`
      );
      return results.map(r => r.document);
    } catch (error: any) {
      showError('Upload failed', `Failed to upload documents: ${error.message}`);
      throw error;
    } finally {
      dispatch({ type: 'SET_LOADING', payload: false });
    }
  }, [dispatch, showError, showSuccess, userId]);

  // Delete document
  const deleteDocument = useCallback(async (documentId: string) => {
    try {
      dispatch({ type: 'SET_LOADING', payload: true });
      await documentService.deleteDocument(documentId);
      dispatch({ type: 'REMOVE_DOCUMENT', payload: documentId });
      showSuccess('Document deleted', 'Document has been deleted successfully');
    } catch (error: any) {
      showError('Delete failed', `Failed to delete document: ${error.message}`);
      throw error;
    } finally {
      dispatch({ type: 'SET_LOADING', payload: false });
    }
  }, [dispatch, showError, showSuccess]);

  // Update document processing status
  const updateDocumentStatus = useCallback((
    documentId: string, 
    status: Document['processingStatus']
  ) => {
    dispatch({
      type: 'UPDATE_DOCUMENT',
      payload: { id: documentId, updates: { processingStatus: status } }
    });
  }, [dispatch]);

  return {
    documents: state.documents,
    isLoading: state.isLoading || isLoading,
    error: state.error || error,
    fetchDocuments,
    uploadDocument,
    uploadMultipleDocuments,
    deleteDocument,
    updateDocumentStatus,
  };
};