// API-related type definitions

export interface LoadingState {
  isLoading: boolean;
  error: string | null;
}

export interface ApiRequestState<T = any> extends LoadingState {
  data: T | null;
}

// Generic API response wrapper
export interface ApiResponse<T = any> {
  data: T;
  message?: string;
  success: boolean;
}

// Error response structure
export interface ApiError {
  message: string;
  status: number;
  details?: any;
}

// File upload progress
export interface UploadProgress {
  fileIndex: number;
  progress: number;
  fileName: string;
}

// Health check response
export interface HealthCheckResponse {
  status: string;
  timestamp: string;
}