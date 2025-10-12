// Error handling utilities for better user experience

export interface ApiError {
  message: string;
  status: number;
  details?: any;
}

export const getErrorMessage = (error: any): string => {
  // Handle API errors from our custom ApiClient
  if (error && typeof error === 'object') {
    if (error.message) {
      return error.message;
    }
    
    // Handle Axios errors
    if (error.response) {
      const status = error.response.status;
      const data = error.response.data;
      
      // Handle specific HTTP status codes
      switch (status) {
        case 400:
          return data?.detail || data?.message || 'Invalid request. Please check your input.';
        case 401:
          return 'Authentication required. Please log in.';
        case 403:
          return 'Access denied. You do not have permission to perform this action.';
        case 404:
          return 'The requested resource was not found.';
        case 413:
          return 'File too large. Please upload a smaller file.';
        case 422:
          return data?.detail || 'Invalid data provided. Please check your input.';
        case 429:
          return 'Too many requests. Please wait a moment and try again.';
        case 500:
          return 'Server error. Please try again later.';
        case 502:
        case 503:
        case 504:
          return 'Service temporarily unavailable. Please try again later.';
        default:
          return data?.detail || data?.message || `Server error (${status}). Please try again.`;
      }
    }
    
    // Handle network errors
    if (error.request) {
      return 'Unable to connect to the server. Please check your internet connection.';
    }
  }
  
  // Handle string errors
  if (typeof error === 'string') {
    return error;
  }
  
  // Fallback
  return 'An unexpected error occurred. Please try again.';
};

export const isNetworkError = (error: any): boolean => {
  return error && error.request && !error.response;
};

export const isServerError = (error: any): boolean => {
  return error && error.response && error.response.status >= 500;
};

export const isClientError = (error: any): boolean => {
  return error && error.response && error.response.status >= 400 && error.response.status < 500;
};

export const shouldRetry = (error: any): boolean => {
  // Retry on network errors or server errors (5xx)
  return isNetworkError(error) || isServerError(error);
};

export const getRetryDelay = (attempt: number): number => {
  // Exponential backoff: 1s, 2s, 4s, 8s, etc.
  return Math.min(1000 * Math.pow(2, attempt), 30000);
};

export const createErrorNotification = (error: any) => {
  const message = getErrorMessage(error);
  const isRetryable = shouldRetry(error);
  
  return {
    type: 'error' as const,
    title: 'Error',
    message,
    autoClose: !isRetryable, // Don't auto-close if user might want to retry
    actions: isRetryable ? [
      {
        label: 'Retry',
        action: 'retry'
      }
    ] : undefined
  };
};