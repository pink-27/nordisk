import axios, { AxiosInstance, AxiosRequestConfig, AxiosResponse } from 'axios';
import apiConfig from './api.config';

// Response wrapper for consistent API responses
interface ApiResponse<T = any> {
  data: T;
  message?: string;
  success: boolean;
}

// Error response structure
interface ApiError {
  message: string;
  status: number;
  details?: any;
}

class ApiClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: apiConfig.baseURL,
      timeout: apiConfig.timeout,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    this.setupInterceptors();
  }

  private setupInterceptors() {
    // Request interceptor
    this.client.interceptors.request.use(
      (config) => {
        // Add auth token if available
        const token = localStorage.getItem('authToken');
        if (token) {
          config.headers.Authorization = `Bearer ${token}`;
        }
        

        
        return config;
      },
      (error) => {
        console.error('Request interceptor error:', error);
        return Promise.reject(this.handleError(error));
      }
    ); 
   // Response interceptor
    this.client.interceptors.response.use(
      (response: AxiosResponse) => {
        return response;
      },
      async (error) => {
        // Handle specific error cases
        if (error.response?.status === 401) {
          // Handle unauthorized access
          localStorage.removeItem('authToken');
          // Redirect to login if needed
          if (window.location.pathname !== '/login') {
            window.location.href = '/login';
          }
        }
        
        return Promise.reject(this.handleError(error));
      }
    );
  }

  private handleError(error: any): ApiError {
    if (error.response) {
      // Server responded with error status
      const status = error.response.status;
      const data = error.response.data;
      
      let message = 'Server error occurred';
      
      // Handle specific status codes with user-friendly messages
      switch (status) {
        case 400:
          message = data?.detail || data?.message || 'Invalid request. Please check your input.';
          break;
        case 401:
          message = 'Authentication required. Please log in.';
          break;
        case 403:
          message = 'Access denied. You do not have permission to perform this action.';
          break;
        case 404:
          message = 'The requested resource was not found.';
          break;
        case 413:
          message = 'File too large. Please upload a smaller file.';
          break;
        case 422:
          message = data?.detail || 'Invalid data provided. Please check your input.';
          break;
        case 429:
          message = 'Too many requests. Please wait a moment and try again.';
          break;
        case 500:
          message = 'Internal server error. Please try again later.';
          break;
        case 502:
        case 503:
        case 504:
          message = 'Service temporarily unavailable. Please try again later.';
          break;
        default:
          message = data?.detail || data?.message || `Server error (${status}). Please try again.`;
      }
      
      return {
        message,
        status,
        details: data,
      };
    } else if (error.request) {
      // Request was made but no response received
      const errorMessage = error.message?.toLowerCase().includes('cors') || 
                          error.message?.toLowerCase().includes('access-control-allow-origin')
        ? 'CORS error: The backend server needs to be restarted to allow connections from this port. Please restart the backend server.'
        : 'Unable to connect to the server. Please check that the backend is running on http://localhost:8000 and try again.';
      
      return {
        message: errorMessage,
        status: 0,
        details: error.request,
      };
    } else {
      // Something else happened
      return {
        message: error.message || 'An unexpected error occurred. Please try again.',
        status: -1,
        details: error,
      };
    }
  }  

private async retryRequest<T>(
    requestFn: () => Promise<T>,
    attempts: number = apiConfig.retryAttempts
  ): Promise<T> {
    try {
      return await requestFn();
    } catch (error: any) {
      if (attempts > 1 && this.shouldRetry(error)) {
        console.log(`Retrying request, ${attempts - 1} attempts remaining`);
        await this.delay(apiConfig.retryDelay);
        return this.retryRequest(requestFn, attempts - 1);
      }
      throw error;
    }
  }

  private shouldRetry(error: any): boolean {
    // Retry on network errors or 5xx server errors
    return !error.response || (error.response.status >= 500 && error.response.status < 600);
  }

  private delay(ms: number): Promise<void> {
    return new Promise(resolve => setTimeout(resolve, ms));
  }

  // GET request
  async get<T>(url: string, config?: AxiosRequestConfig): Promise<T> {
    return this.retryRequest(async () => {
      const response = await this.client.get<T>(url, config);
      return response.data;
    });
  }

  // POST request
  async post<T>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T> {
    return this.retryRequest(async () => {
      const response = await this.client.post<T>(url, data, config);
      return response.data;
    });
  }  
  // PUT request
  async put<T>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T> {
    return this.retryRequest(async () => {
      const response = await this.client.put<T>(url, data, config);
      return response.data;
    });
  }

  // DELETE request
  async delete<T>(url: string, config?: AxiosRequestConfig): Promise<T> {
    return this.retryRequest(async () => {
      const response = await this.client.delete<T>(url, config);
      return response.data;
    });
  }

  // File upload with progress tracking
  async uploadFile<T>(
    url: string, 
    file: File, 
    onProgress?: (progress: number) => void,
    additionalData?: Record<string, any>
  ): Promise<T> {
    const formData = new FormData();
    formData.append('file', file);
    
    // Add any additional form data
    if (additionalData) {
      Object.entries(additionalData).forEach(([key, value]) => {
        formData.append(key, value);
      });
    }

    return this.retryRequest(async () => {
      const response = await this.client.post<T>(url, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
        onUploadProgress: (progressEvent) => {
          if (onProgress && progressEvent.total) {
            const progress = Math.round((progressEvent.loaded * 100) / progressEvent.total);
            onProgress(progress);
          }
        },
      });
      
      return response.data;
    });
  }  
  //Multiple file upload
  async uploadMultipleFiles<T>(
    url: string,
    files: File[],
    onProgress?: (fileIndex: number, progress: number) => void,
    additionalData?: Record<string, any>
  ): Promise<T[]> {
    const uploadPromises = files.map((file, index) => 
      this.uploadFile<T>(
        url,
        file,
        onProgress ? (progress) => onProgress(index, progress) : undefined,
        additionalData
      )
    );

    return Promise.all(uploadPromises);
  }

  // Health check endpoint
  async healthCheck(): Promise<{ status: string; timestamp: string }> {
    return this.get('/health');
  }

  // Get base URL for external use
  getBaseURL(): string {
    return apiConfig.baseURL;
  }

  // Update auth token
  setAuthToken(token: string | null) {
    if (token) {
      localStorage.setItem('authToken', token);
    } else {
      localStorage.removeItem('authToken');
    }
  }

  // Get current auth token
  getAuthToken(): string | null {
    return localStorage.getItem('authToken');
  }
}

// Create and export singleton instance
export const apiClient = new ApiClient();

// Export types for use in other files
export type { ApiError, ApiResponse };