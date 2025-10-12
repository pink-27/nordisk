import React, { useState, useEffect } from 'react';
import { documentService, queryService, dashboardService } from '../services';
import { testBackendConnection, BackendTestResult } from '../utils/backendTest';
import Button from './ui/Button';

interface TestResult {
  name: string;
  status: 'pending' | 'success' | 'error' | 'running';
  message: string;
  duration?: number;
}

const BackendIntegrationTest: React.FC = () => {
  // For now, we'll use a hardcoded user ID. In a real app, this would come from auth context
  const userId = 'demo-user';
  const [connectionStatus, setConnectionStatus] = useState<BackendTestResult | null>(null);
  const [testResults, setTestResults] = useState<TestResult[]>([]);
  const [isRunning, setIsRunning] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const updateTestResult = (name: string, status: TestResult['status'], message: string, duration?: number) => {
    setTestResults(prev => {
      const existing = prev.find(t => t.name === name);
      if (existing) {
        return prev.map(t => t.name === name ? { ...t, status, message, duration } : t);
      } else {
        return [...prev, { name, status, message, duration }];
      }
    });
  };

  const runTest = async (name: string, testFn: () => Promise<void>) => {
    const startTime = Date.now();
    updateTestResult(name, 'running', 'Running...');
    
    try {
      await testFn();
      const duration = Date.now() - startTime;
      updateTestResult(name, 'success', 'Passed', duration);
    } catch (error: any) {
      const duration = Date.now() - startTime;
      updateTestResult(name, 'error', error.message || 'Test failed', duration);
    }
  };

  const testBackendHealth = async () => {
    const result = await testBackendConnection();
    setConnectionStatus(result);
    
    if (!result.isConnected) {
      throw new Error(`Backend not accessible: ${result.error}`);
    }
  };

  const testDocumentStats = async () => {
    const stats = await dashboardService.getDocumentStats();
    if (typeof stats.totalDocuments !== 'number') {
      throw new Error('Invalid document stats response');
    }
  };

  const testVectorStats = async () => {
    const stats = await dashboardService.getVectorStats();
    if (typeof stats.totalChunks !== 'number') {
      throw new Error('Invalid vector stats response');
    }
  };

  const testDocumentUpload = async () => {
    if (!selectedFile) {
      throw new Error('No file selected for upload test');
    }

    let uploadProgress = 0;
    const result = await documentService.uploadDocument(
      selectedFile,
      userId,
      (progress) => {
        uploadProgress = progress;
        updateTestResult('Document Upload', 'running', `Uploading... ${progress}%`);
      }
    );

    if (!result.document || !result.document.id) {
      throw new Error('Upload did not return valid document');
    }
  };

  const testQueryProcessing = async () => {
    const response = await queryService.submitQuery({
      query: 'What is the purpose of this system?',
      framework: 'general'
    });

    if (!response.response || typeof response.confidence !== 'number') {
      throw new Error('Invalid query response format');
    }

    if (response.confidence < 0 || response.confidence > 1) {
      throw new Error('Confidence score out of valid range');
    }
  };

  const testComplianceFrameworks = async () => {
    const frameworks = await queryService.getComplianceFrameworks();
    
    if (!Array.isArray(frameworks)) {
      throw new Error('Frameworks response is not an array');
    }
  };

  const testQueryHistory = async () => {
    const history = await queryService.getQueryHistory();
    
    if (!Array.isArray(history)) {
      throw new Error('Query history response is not an array');
    }
  };

  const runAllTests = async () => {
    setIsRunning(true);
    setTestResults([]);

    const tests = [
      { name: 'Backend Health', fn: testBackendHealth },
      { name: 'Document Stats', fn: testDocumentStats },
      { name: 'Vector Stats', fn: testVectorStats },
      { name: 'Compliance Frameworks', fn: testComplianceFrameworks },
      { name: 'Query Processing', fn: testQueryProcessing },
      { name: 'Query History', fn: testQueryHistory },
    ];

    // Add upload test if file is selected
    if (selectedFile) {
      tests.push({ name: 'Document Upload', fn: testDocumentUpload });
    }

    for (const test of tests) {
      await runTest(test.name, test.fn);
    }

    setIsRunning(false);
  };

  const getStatusIcon = (status: TestResult['status']) => {
    switch (status) {
      case 'success': return '✅';
      case 'error': return '❌';
      case 'running': return '🔄';
      case 'pending': return '⏳';
      default: return '❓';
    }
  };

  const getStatusColor = (status: TestResult['status']) => {
    switch (status) {
      case 'success': return 'text-green-600';
      case 'error': return 'text-red-600';
      case 'running': return 'text-blue-600';
      case 'pending': return 'text-gray-600';
      default: return 'text-gray-600';
    }
  };

  useEffect(() => {
    // Test connection on component mount
    testBackendConnection().then(setConnectionStatus);
  }, []);

  return (
    <div className="max-w-4xl mx-auto p-6 space-y-6">
      <div className="bg-white rounded-lg shadow-md p-6">
        <h2 className="text-2xl font-bold text-gray-900 mb-4">
          Backend Integration Test Suite
        </h2>
        
        {/* Connection Status */}
        <div className="mb-6 p-4 rounded-lg bg-gray-50">
          <h3 className="text-lg font-semibold mb-2">Connection Status</h3>
          {connectionStatus ? (
            <div className="space-y-2">
              <div className={`flex items-center space-x-2 ${connectionStatus.isConnected ? 'text-green-600' : 'text-red-600'}`}>
                <span>{connectionStatus.isConnected ? '✅' : '❌'}</span>
                <span>Backend: {connectionStatus.isConnected ? 'Connected' : 'Disconnected'}</span>
              </div>
              
              <div className="grid grid-cols-3 gap-4 mt-3">
                <div className={`flex items-center space-x-2 ${connectionStatus.endpoints.health ? 'text-green-600' : 'text-red-600'}`}>
                  <span>{connectionStatus.endpoints.health ? '✅' : '❌'}</span>
                  <span>Health</span>
                </div>
                <div className={`flex items-center space-x-2 ${connectionStatus.endpoints.documents ? 'text-green-600' : 'text-red-600'}`}>
                  <span>{connectionStatus.endpoints.documents ? '✅' : '❌'}</span>
                  <span>Documents</span>
                </div>
                <div className={`flex items-center space-x-2 ${connectionStatus.endpoints.query ? 'text-green-600' : 'text-red-600'}`}>
                  <span>{connectionStatus.endpoints.query ? '✅' : '❌'}</span>
                  <span>Query</span>
                </div>
              </div>
              
              {connectionStatus.error && (
                <div className="text-red-600 text-sm mt-2">
                  Error: {connectionStatus.error}
                </div>
              )}
            </div>
          ) : (
            <div className="text-gray-600">Checking connection...</div>
          )}
        </div>

        {/* File Upload for Testing */}
        <div className="mb-6 p-4 rounded-lg bg-gray-50">
          <h3 className="text-lg font-semibold mb-2">Test File Upload (Optional)</h3>
          <input
            type="file"
            accept=".pdf,.docx,.txt,.csv,.xlsx"
            onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
            className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
          />
          {selectedFile && (
            <div className="mt-2 text-sm text-gray-600">
              Selected: {selectedFile.name} ({(selectedFile.size / 1024).toFixed(1)} KB)
            </div>
          )}
        </div>

        {/* Test Controls */}
        <div className="mb-6">
          <Button
            onClick={runAllTests}
            disabled={isRunning || !connectionStatus?.isConnected}
            className="mr-4"
          >
            {isRunning ? 'Running Tests...' : 'Run All Tests'}
          </Button>
          
          <Button
            variant="outline"
            onClick={() => testBackendConnection().then(setConnectionStatus)}
            disabled={isRunning}
          >
            Refresh Connection
          </Button>
        </div>

        {/* Test Results */}
        {testResults.length > 0 && (
          <div className="space-y-3">
            <h3 className="text-lg font-semibold">Test Results</h3>
            
            <div className="space-y-2">
              {testResults.map((result, index) => (
                <div
                  key={index}
                  className="flex items-center justify-between p-3 rounded-lg border"
                >
                  <div className="flex items-center space-x-3">
                    <span className="text-xl">{getStatusIcon(result.status)}</span>
                    <div>
                      <div className="font-medium">{result.name}</div>
                      <div className={`text-sm ${getStatusColor(result.status)}`}>
                        {result.message}
                      </div>
                    </div>
                  </div>
                  
                  {result.duration && (
                    <div className="text-sm text-gray-500">
                      {result.duration}ms
                    </div>
                  )}
                </div>
              ))}
            </div>

            {/* Summary */}
            <div className="mt-4 p-3 rounded-lg bg-gray-50">
              <div className="text-sm text-gray-600">
                Total: {testResults.length} | 
                Passed: {testResults.filter(r => r.status === 'success').length} | 
                Failed: {testResults.filter(r => r.status === 'error').length} | 
                Running: {testResults.filter(r => r.status === 'running').length}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default BackendIntegrationTest;