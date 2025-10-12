import React, { useState, useEffect } from 'react';
import { CheckCircle, XCircle, AlertCircle, RefreshCw } from 'lucide-react';
import { testBackendConnection } from '../utils/backendTest';
import { documentService, queryService, dashboardService } from '../services';
import Button from './ui/Button';

interface TestStatus {
  name: string;
  status: 'success' | 'error' | 'warning' | 'pending';
  message: string;
  details?: string;
}

const IntegrationSummary: React.FC = () => {
  const [tests, setTests] = useState<TestStatus[]>([]);
  const [isRunning, setIsRunning] = useState(false);
  const [lastRun, setLastRun] = useState<Date | null>(null);

  const runTests = async () => {
    setIsRunning(true);
    const testResults: TestStatus[] = [];

    // Test 1: Backend Connection
    try {
      const connectionResult = await testBackendConnection();
      testResults.push({
        name: 'Backend Connection',
        status: connectionResult.isConnected ? 'success' : 'error',
        message: connectionResult.isConnected 
          ? 'Backend is accessible and responding'
          : 'Backend is not accessible',
        details: connectionResult.error
      });
    } catch (error: any) {
      testResults.push({
        name: 'Backend Connection',
        status: 'error',
        message: 'Failed to test backend connection',
        details: error.message
      });
    }

    // Test 2: Document Service
    try {
      await documentService.getDocuments('demo-user');
      testResults.push({
        name: 'Document Service',
        status: 'success',
        message: 'Document service is working correctly'
      });
    } catch (error: any) {
      testResults.push({
        name: 'Document Service',
        status: 'error',
        message: 'Document service failed',
        details: error.message
      });
    }

    // Test 3: Query Service
    try {
      await queryService.getComplianceFrameworks();
      testResults.push({
        name: 'Query Service',
        status: 'success',
        message: 'Query service is working correctly'
      });
    } catch (error: any) {
      testResults.push({
        name: 'Query Service',
        status: 'error',
        message: 'Query service failed',
        details: error.message
      });
    }

    // Test 4: Dashboard Service
    try {
      await dashboardService.getDocumentStats();
      testResults.push({
        name: 'Dashboard Service',
        status: 'success',
        message: 'Dashboard service is working correctly'
      });
    } catch (error: any) {
      testResults.push({
        name: 'Dashboard Service',
        status: 'error',
        message: 'Dashboard service failed',
        details: error.message
      });
    }

    setTests(testResults);
    setLastRun(new Date());
    setIsRunning(false);
  };

  useEffect(() => {
    runTests();
  }, []);

  const getStatusIcon = (status: TestStatus['status']) => {
    switch (status) {
      case 'success':
        return <CheckCircle className="h-5 w-5 text-green-500" />;
      case 'error':
        return <XCircle className="h-5 w-5 text-red-500" />;
      case 'warning':
        return <AlertCircle className="h-5 w-5 text-yellow-500" />;
      case 'pending':
        return <RefreshCw className="h-5 w-5 text-gray-500 animate-spin" />;
      default:
        return <AlertCircle className="h-5 w-5 text-gray-500" />;
    }
  };

  const getStatusColor = (status: TestStatus['status']) => {
    switch (status) {
      case 'success':
        return 'bg-green-50 border-green-200';
      case 'error':
        return 'bg-red-50 border-red-200';
      case 'warning':
        return 'bg-yellow-50 border-yellow-200';
      case 'pending':
        return 'bg-gray-50 border-gray-200';
      default:
        return 'bg-gray-50 border-gray-200';
    }
  };

  const successCount = tests.filter(t => t.status === 'success').length;
  const errorCount = tests.filter(t => t.status === 'error').length;
  const overallStatus = errorCount === 0 ? 'success' : errorCount === tests.length ? 'error' : 'warning';

  return (
    <div className="bg-white rounded-lg shadow-md p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-xl font-semibold text-gray-900">Integration Status</h2>
          <p className="text-gray-600">Current status of backend integration</p>
        </div>
        
        <Button
          onClick={runTests}
          disabled={isRunning}
          variant="outline"
          icon={isRunning ? <RefreshCw className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
        >
          {isRunning ? 'Testing...' : 'Run Tests'}
        </Button>
      </div>

      {/* Overall Status */}
      <div className={`rounded-lg p-4 mb-6 border ${getStatusColor(overallStatus)}`}>
        <div className="flex items-center space-x-3">
          {getStatusIcon(overallStatus)}
          <div>
            <h3 className="font-medium">
              Overall Status: {overallStatus === 'success' ? 'All Systems Operational' : 
                              overallStatus === 'error' ? 'System Issues Detected' : 
                              'Partial System Issues'}
            </h3>
            <p className="text-sm opacity-75">
              {successCount}/{tests.length} services working correctly
            </p>
          </div>
        </div>
      </div>

      {/* Individual Test Results */}
      <div className="space-y-3">
        {tests.map((test, index) => (
          <div
            key={index}
            className={`rounded-lg p-4 border ${getStatusColor(test.status)}`}
          >
            <div className="flex items-start space-x-3">
              {getStatusIcon(test.status)}
              <div className="flex-1">
                <h4 className="font-medium">{test.name}</h4>
                <p className="text-sm opacity-75 mt-1">{test.message}</p>
                {test.details && (
                  <p className="text-xs opacity-60 mt-2 font-mono bg-white bg-opacity-50 p-2 rounded">
                    {test.details}
                  </p>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Last Run Info */}
      {lastRun && (
        <div className="mt-6 pt-4 border-t border-gray-200">
          <p className="text-sm text-gray-500">
            Last tested: {lastRun.toLocaleString()}
          </p>
        </div>
      )}

      {/* Quick Actions */}
      {errorCount > 0 && (
        <div className="mt-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
          <h4 className="font-medium text-blue-900 mb-2">Quick Fixes</h4>
          <ul className="text-sm text-blue-800 space-y-1">
            <li>• Ensure the backend server is running: <code>cd backend && python run.py</code></li>
            <li>• Check that the backend is accessible at <code>http://localhost:8000</code></li>
            <li>• If you see CORS errors, restart the backend server</li>
            <li>• Verify all Python dependencies are installed: <code>pip install -r requirements.txt</code></li>
          </ul>
        </div>
      )}
    </div>
  );
};

export default IntegrationSummary;