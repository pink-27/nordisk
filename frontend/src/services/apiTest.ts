// Simple test to verify API client functionality
import { apiClient } from './apiClient';

// Test function to verify the API client is working
export async function testApiClient() {
  try {
    console.log('Testing API Client...');
    console.log('Base URL:', apiClient.getBaseURL());
    
    // Test health check (if available)
    try {
      const health = await apiClient.healthCheck();
      console.log('Health check successful:', health);
    } catch (error) {
      console.log('Health check failed (expected if backend is not running):', error);
    }
    
    console.log('API Client test completed');
  } catch (error) {
    console.error('API Client test failed:', error);
  }
}

// Export for testing purposes
export { apiClient };