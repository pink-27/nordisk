import React, { useState, useEffect } from 'react';
import { AlertCircle, CheckCircle, RefreshCw, Terminal } from 'lucide-react';
import { testBackendConnection, BackendTestResult } from '../utils/backendTest';
import Button from './ui/Button';

const BackendStatus: React.FC = () => {
  const [status, setStatus] = useState<BackendTestResult | null>(null);
  const [isChecking, setIsChecking] = useState(false);
  const [showInstructions, setShowInstructions] = useState(false);

  const checkStatus = async () => {
    setIsChecking(true);
    try {
      const result = await testBackendConnection();
      setStatus(result);
      setShowInstructions(!result.isConnected);
    } catch (error) {
      console.error('Status check failed:', error);
    } finally {
      setIsChecking(false);
    }
  };

  useEffect(() => {
    checkStatus();
    // Check status every 30 seconds
    const interval = setInterval(checkStatus, 30000);
    return () => clearInterval(interval);
  }, []);

  if (!status && !isChecking) {
    return null;
  }

  return (
    <div className="mb-6">
      {/* Status Banner */}
      <div className={`rounded-lg p-4 border ${
        status?.isConnected 
          ? 'bg-green-50 border-green-200' 
          : 'bg-red-50 border-red-200'
      }`}>
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            {isChecking ? (
              <RefreshCw className="h-5 w-5 text-blue-500 animate-spin" />
            ) : status?.isConnected ? (
              <CheckCircle className="h-5 w-5 text-green-500" />
            ) : (
              <AlertCircle className="h-5 w-5 text-red-500" />
            )}
            
            <div>
              <h3 className={`font-medium ${
                status?.isConnected ? 'text-green-800' : 'text-red-800'
              }`}>
                Backend Status: {isChecking ? 'Checking...' : status?.isConnected ? 'Connected' : 'Disconnected'}
              </h3>
              
              {status?.error && (
                <p className="text-sm text-red-600 mt-1">
                  {status.error}
                </p>
              )}
            </div>
          </div>
          
          <div className="flex items-center space-x-2">
            <Button
              variant="outline"
              size="sm"
              onClick={checkStatus}
              disabled={isChecking}
            >
              {isChecking ? 'Checking...' : 'Refresh'}
            </Button>
            
            {!status?.isConnected && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setShowInstructions(!showInstructions)}
              >
                {showInstructions ? 'Hide' : 'Show'} Instructions
              </Button>
            )}
          </div>
        </div>
      </div>

      {/* Instructions */}
      {showInstructions && !status?.isConnected && (
        <div className="mt-4 bg-yellow-50 border border-yellow-200 rounded-lg p-4">
          <div className="flex items-start space-x-3">
            <Terminal className="h-5 w-5 text-yellow-600 mt-0.5" />
            <div>
              <h4 className="font-medium text-yellow-800 mb-2">
                Backend Setup Instructions
              </h4>
              
              <div className="space-y-3 text-sm text-yellow-700">
                <div>
                  <p className="font-medium">1. Navigate to the backend directory:</p>
                  <code className="block bg-yellow-100 p-2 rounded mt-1 font-mono">
                    cd backend
                  </code>
                </div>
                
                <div>
                  <p className="font-medium">2. Start the backend server:</p>
                  <code className="block bg-yellow-100 p-2 rounded mt-1 font-mono">
                    python run.py
                  </code>
                </div>
                
                <div>
                  <p className="font-medium">3. Verify the server is running:</p>
                  <p>The server should start on <code>http://localhost:8000</code></p>
                  <p>You should see a message like "Uvicorn running on http://0.0.0.0:8000"</p>
                </div>
                
                <div className="pt-2 border-t border-yellow-300">
                  <p className="font-medium text-yellow-800">Common Issues:</p>
                  <ul className="list-disc list-inside space-y-1 mt-1">
                    <li>Make sure Python dependencies are installed: <code>pip install -r requirements.txt</code></li>
                    <li>Check if port 8000 is already in use</li>
                    <li>Ensure you're in the correct backend directory</li>
                    <li>If you see CORS errors, restart the backend server</li>
                  </ul>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default BackendStatus;