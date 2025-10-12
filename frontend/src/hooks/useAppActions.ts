import { useCallback } from 'react';
import { useAppContext } from '../contexts';
import { useNotifications } from '../contexts';
import { User, Document, ComplianceFramework } from '../types';

export const useAppActions = () => {
  const { dispatch } = useAppContext();
  const { showSuccess, showError } = useNotifications();

  // User actions
  const setUser = useCallback((user: User | null) => {
    dispatch({ type: 'SET_USER', payload: user });
    if (user) {
      showSuccess('Welcome', `Hello, ${user.name}!`);
    }
  }, [dispatch, showSuccess]);

  // Document actions
  const addDocument = useCallback((document: Document) => {
    dispatch({ type: 'ADD_DOCUMENT', payload: document });
  }, [dispatch]);

  const updateDocument = useCallback((id: string, updates: Partial<Document>) => {
    dispatch({ type: 'UPDATE_DOCUMENT', payload: { id, updates } });
  }, [dispatch]);

  const removeDocument = useCallback((id: string) => {
    dispatch({ type: 'REMOVE_DOCUMENT', payload: id });
  }, [dispatch]);

  const setDocuments = useCallback((documents: Document[]) => {
    dispatch({ type: 'SET_DOCUMENTS', payload: documents });
  }, [dispatch]);

  // Framework actions
  const setComplianceFrameworks = useCallback((frameworks: ComplianceFramework[]) => {
    dispatch({ type: 'SET_COMPLIANCE_FRAMEWORKS', payload: frameworks });
  }, [dispatch]);

  const setCurrentFramework = useCallback((frameworkId: string | null) => {
    dispatch({ type: 'SET_CURRENT_FRAMEWORK', payload: frameworkId });
  }, [dispatch]);

  // Loading and error actions
  const setLoading = useCallback((isLoading: boolean) => {
    dispatch({ type: 'SET_LOADING', payload: isLoading });
  }, [dispatch]);

  const setError = useCallback((error: string | null) => {
    dispatch({ type: 'SET_ERROR', payload: error });
    if (error) {
      showError('Error', error);
    }
  }, [dispatch, showError]);

  const clearError = useCallback(() => {
    dispatch({ type: 'CLEAR_ERROR' });
  }, [dispatch]);

  // Batch actions for better performance
  const batchActions = useCallback((actions: Array<() => void>) => {
    actions.forEach(action => action());
  }, []);

  return {
    // User actions
    setUser,
    
    // Document actions
    addDocument,
    updateDocument,
    removeDocument,
    setDocuments,
    
    // Framework actions
    setComplianceFrameworks,
    setCurrentFramework,
    
    // Loading and error actions
    setLoading,
    setError,
    clearError,
    
    // Utility actions
    batchActions,
  };
};