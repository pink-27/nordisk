import { useCallback } from 'react';
import { useAppContext } from '../contexts';
import { useNotifications } from '../contexts';
import { apiClient } from '../services/apiClient';
import { ComplianceFramework, ComplianceScore } from '../types';
import { useApiRequest } from './useApiRequest';

export const useComplianceFrameworks = () => {
  const { state, dispatch } = useAppContext();
  const { showError, showSuccess } = useNotifications();
  const { execute, isLoading, error } = useApiRequest<ComplianceFramework[]>();

  // Fetch all compliance frameworks
  const fetchFrameworks = useCallback(async () => {
    try {
      dispatch({ type: 'SET_LOADING', payload: true });
      const frameworks = await execute(() => 
        apiClient.get<ComplianceFramework[]>('/api/compliance/frameworks')
      );
      dispatch({ type: 'SET_COMPLIANCE_FRAMEWORKS', payload: frameworks });
      return frameworks;
    } catch (error: any) {
      showError('Failed to fetch frameworks', error.message);
      dispatch({ type: 'SET_ERROR', payload: error.message });
      throw error;
    } finally {
      dispatch({ type: 'SET_LOADING', payload: false });
    }
  }, [execute, dispatch, showError]);

  // Set current framework
  const setCurrentFramework = useCallback((frameworkId: string | null) => {
    dispatch({ type: 'SET_CURRENT_FRAMEWORK', payload: frameworkId });
    if (frameworkId) {
      const framework = state.complianceFrameworks.find(f => f.id === frameworkId);
      if (framework) {
        showSuccess('Framework selected', `Switched to ${framework.name}`);
      }
    }
  }, [dispatch, state.complianceFrameworks, showSuccess]);

  // Get compliance score for a framework
  const getComplianceScore = useCallback(async (frameworkId: string) => {
    try {
      const score = await apiClient.get<ComplianceScore>(
        `/api/compliance/frameworks/${frameworkId}/score`
      );
      return score;
    } catch (error: any) {
      showError('Failed to get compliance score', error.message);
      throw error;
    }
  }, [showError]);

  // Get framework questions
  const getFrameworkQuestions = useCallback(async (frameworkId: string) => {
    try {
      const questions = await apiClient.get(
        `/api/compliance/frameworks/${frameworkId}/questions`
      );
      return questions;
    } catch (error: any) {
      showError('Failed to get framework questions', error.message);
      throw error;
    }
  }, [showError]);

  return {
    frameworks: state.complianceFrameworks,
    currentFramework: state.currentFramework,
    isLoading: state.isLoading || isLoading,
    error: state.error || error,
    fetchFrameworks,
    setCurrentFramework,
    getComplianceScore,
    getFrameworkQuestions,
  };
};