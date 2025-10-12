import { useCallback } from 'react';
import { useNotifications } from '../contexts';
import { ApiError } from '../types/api';

interface ErrorHandlerOptions {
  showNotification?: boolean;
  logError?: boolean;
  customMessage?: string;
}

export const useErrorHandler = () => {
  const { showError } = useNotifications();

  const handleError = useCallback((
    error: any,
    options: ErrorHandlerOptions = {}
  ) => {
    const {
      showNotification = true,
      logError = true,
      customMessage
    } = options;

    // Log error for debugging
    if (logError) {
      console.error('Error occurred:', error);
    }

    // Determine error message
    let errorMessage = customMessage || 'An unexpected error occurred';
    let errorTitle = 'Error';

    if (error && typeof error === 'object') {
      if ('message' in error) {
        errorMessage = error.message;
      }
      
      if ('status' in error) {
        const apiError = error as ApiError;
        switch (apiError.status) {
          case 400:
            errorTitle = 'Bad Request';
            errorMessage = apiError.message || 'Invalid request data';
            break;
          case 401:
            errorTitle = 'Unauthorized';
            errorMessage = 'Please log in to continue';
            break;
          case 403:
            errorTitle = 'Forbidden';
            errorMessage = 'You do not have permission to perform this action';
            break;
          case 404:
            errorTitle = 'Not Found';
            errorMessage = 'The requested resource was not found';
            break;
          case 429:
            errorTitle = 'Too Many Requests';
            errorMessage = 'Please wait a moment before trying again';
            break;
          case 500:
            errorTitle = 'Server Error';
            errorMessage = 'Internal server error. Please try again later';
            break;
          case 0:
            errorTitle = 'Network Error';
            errorMessage = 'Unable to connect to the server. Please check your internet connection';
            break;
          default:
            errorTitle = `Error ${apiError.status}`;
            errorMessage = apiError.message || 'An error occurred';
        }
      }
    }

    // Show notification if requested
    if (showNotification) {
      showError(errorTitle, errorMessage);
    }

    return {
      title: errorTitle,
      message: errorMessage,
      originalError: error,
    };
  }, [showError]);

  // Specific error handlers for common scenarios
  const handleNetworkError = useCallback(() => {
    return handleError(
      { status: 0, message: 'Network connection failed' },
      { customMessage: 'Please check your internet connection and try again' }
    );
  }, [handleError]);

  const handleAuthError = useCallback(() => {
    return handleError(
      { status: 401, message: 'Authentication failed' },
      { customMessage: 'Your session has expired. Please log in again' }
    );
  }, [handleError]);

  const handleValidationError = useCallback((validationErrors: Record<string, string[]>) => {
    const errorMessages = Object.entries(validationErrors)
      .map(([field, errors]) => `${field}: ${errors.join(', ')}`)
      .join('\n');
    
    return handleError(
      { status: 400, message: errorMessages },
      { customMessage: 'Please correct the following errors:\n' + errorMessages }
    );
  }, [handleError]);

  const handleFileUploadError = useCallback((fileName: string, error: any) => {
    return handleError(error, {
      customMessage: `Failed to upload ${fileName}. Please check the file format and size.`
    });
  }, [handleError]);

  return {
    handleError,
    handleNetworkError,
    handleAuthError,
    handleValidationError,
    handleFileUploadError,
  };
};