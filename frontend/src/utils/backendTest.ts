// Backend connectivity test utility
import { apiClient } from '../services/apiClient';

export interface BackendTestResult {
  isConnected: boolean;
  error?: string;
  endpoints: {
    health: boolean;
    documents: boolean;
    query: boolean;
  };
}

export const testBackendConnection = async (): Promise<BackendTestResult> => {
  const result: BackendTestResult = {
    isConnected: false,
    endpoints: {
      health: false,
      documents: false,
      query: false
    }
  };

  try {
    // Test health endpoint
    try {
      await apiClient.get('/health');
      result.endpoints.health = true;
    } catch (error) {
      console.warn('Health endpoint failed:', error);
    }

    // Test documents endpoint (stats)
    try {
      await apiClient.get('/api/documents/stats/processing');
      result.endpoints.documents = true;
    } catch (error) {
      console.warn('Documents endpoint failed:', error);
    }

    // Test query health endpoint
    try {
      await apiClient.get('/api/query/health');
      result.endpoints.query = true;
    } catch (error) {
      console.warn('Query endpoint failed:', error);
    }

    // Consider connected if at least health endpoint works
    result.isConnected = result.endpoints.health;

  } catch (error: any) {
    result.error = error.message || 'Unknown connection error';
  }

  return result;
};

export const logBackendStatus = async (): Promise<void> => {
  console.log('🔍 Testing backend connection...');
  
  const result = await testBackendConnection();
  
  if (result.isConnected) {
    console.log('✅ Backend connection successful!');
    console.log('📊 Endpoint status:', result.endpoints);
  } else {
    console.error('❌ Backend connection failed:', result.error);
    console.log('📊 Endpoint status:', result.endpoints);
  }
};