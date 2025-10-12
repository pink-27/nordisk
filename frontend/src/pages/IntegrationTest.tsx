import React, { useState } from 'react';
import BackendIntegrationTest from '../components/BackendIntegrationTest';
import WorkflowTest from '../components/WorkflowTest';
import BackendStatus from '../components/BackendStatus';
import IntegrationSummary from '../components/IntegrationSummary';
import Button from '../components/ui/Button';

const IntegrationTest: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'connection' | 'workflow'>('connection');

  return (
    <div className="min-h-screen bg-gray-50 py-8">
      <div className="max-w-6xl mx-auto px-4">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">
            Backend Integration Test
          </h1>
          <p className="text-gray-600">
            Test the connection and functionality between the frontend and FastAPI backend
          </p>
        </div>
        
        {/* Integration Summary */}
        <IntegrationSummary />
        
        {/* Tab Navigation */}
        <div className="flex justify-center mb-8">
          <div className="bg-white rounded-lg p-1 shadow-sm border border-gray-200">
            <Button
              variant={activeTab === 'connection' ? 'primary' : 'ghost'}
              onClick={() => setActiveTab('connection')}
              className="mr-1"
            >
              Connection Tests
            </Button>
            <Button
              variant={activeTab === 'workflow' ? 'primary' : 'ghost'}
              onClick={() => setActiveTab('workflow')}
            >
              Workflow Test
            </Button>
          </div>
        </div>
        
        {/* Backend Status */}
        <BackendStatus />
        
        {/* Tab Content */}
        {activeTab === 'connection' && <BackendIntegrationTest />}
        {activeTab === 'workflow' && <WorkflowTest />}
      </div>
    </div>
  );
};

export default IntegrationTest;