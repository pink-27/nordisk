import React, { useState } from 'react';
import Button from './ui/Button';
import DocumentUpload from './DocumentUpload';
import { ChatInterface } from './query';
import { Document } from '../types';
import { documentService, dashboardService } from '../services';

interface WorkflowStep {
  id: string;
  title: string;
  description: string;
  status: 'pending' | 'active' | 'completed' | 'error';
  error?: string;
}

const WorkflowTest: React.FC = () => {
  // For now, we'll use a hardcoded user ID. In a real app, this would come from auth context
  const userId = 'demo-user';
  const [currentStep, setCurrentStep] = useState(0);
  const [uploadedDocuments, setUploadedDocuments] = useState<Document[]>([]);
  const [dashboardStats, setDashboardStats] = useState<any>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);

  const [steps, setSteps] = useState<WorkflowStep[]>([
    {
      id: 'upload',
      title: 'Document Upload',
      description: 'Upload documents to the system',
      status: 'active'
    },
    {
      id: 'processing',
      title: 'Document Processing',
      description: 'Wait for documents to be processed and indexed',
      status: 'pending'
    },
    {
      id: 'dashboard',
      title: 'Dashboard Update',
      description: 'Verify dashboard statistics are updated',
      status: 'pending'
    },
    {
      id: 'query',
      title: 'Query Testing',
      description: 'Test querying the uploaded documents',
      status: 'pending'
    }
  ]);

  const updateStepStatus = (stepId: string, status: WorkflowStep['status'], error?: string) => {
    setSteps(prev => prev.map(step => 
      step.id === stepId ? { ...step, status, error } : step
    ));
  };

  const handleUploadSuccess = async (documents: Document[]) => {
    console.log('Documents uploaded successfully:', documents);
    setUploadedDocuments(prev => [...prev, ...documents]);
    
    // Mark upload step as completed
    updateStepStatus('upload', 'completed');
    
    // Start processing step
    updateStepStatus('processing', 'active');
    setCurrentStep(1);
    
    // Wait for processing (simulate processing time)
    setTimeout(async () => {
      try {
        // Check if documents are processed by fetching stats
        const stats = await dashboardService.getDocumentStats();
        console.log('Document stats after upload:', stats);
        
        updateStepStatus('processing', 'completed');
        updateStepStatus('dashboard', 'active');
        setCurrentStep(2);
        
        // Update dashboard
        setDashboardStats(stats);
        updateStepStatus('dashboard', 'completed');
        
        // Move to query step
        updateStepStatus('query', 'active');
        setCurrentStep(3);
        
      } catch (error) {
        console.error('Error checking document processing:', error);
        updateStepStatus('processing', 'error', 'Failed to verify document processing');
      }
    }, 3000); // Wait 3 seconds for processing
  };

  const handleUploadError = (error: string) => {
    console.error('Upload error:', error);
    updateStepStatus('upload', 'error', error);
  };

  const handleNewChat = () => {
    setSessionId(`workflow_test_${Date.now()}`);
  };

  const resetWorkflow = () => {
    setCurrentStep(0);
    setUploadedDocuments([]);
    setDashboardStats(null);
    setSessionId(null);
    setSteps([
      {
        id: 'upload',
        title: 'Document Upload',
        description: 'Upload documents to the system',
        status: 'active'
      },
      {
        id: 'processing',
        title: 'Document Processing',
        description: 'Wait for documents to be processed and indexed',
        status: 'pending'
      },
      {
        id: 'dashboard',
        title: 'Dashboard Update',
        description: 'Verify dashboard statistics are updated',
        status: 'pending'
      },
      {
        id: 'query',
        title: 'Query Testing',
        description: 'Test querying the uploaded documents',
        status: 'pending'
      }
    ]);
  };

  const getStepIcon = (status: WorkflowStep['status']) => {
    switch (status) {
      case 'completed': return '✅';
      case 'active': return '🔄';
      case 'error': return '❌';
      case 'pending': return '⏳';
      default: return '❓';
    }
  };

  const getStepColor = (status: WorkflowStep['status']) => {
    switch (status) {
      case 'completed': return 'text-green-600 bg-green-50 border-green-200';
      case 'active': return 'text-blue-600 bg-blue-50 border-blue-200';
      case 'error': return 'text-red-600 bg-red-50 border-red-200';
      case 'pending': return 'text-gray-600 bg-gray-50 border-gray-200';
      default: return 'text-gray-600 bg-gray-50 border-gray-200';
    }
  };

  return (
    <div className="max-w-6xl mx-auto p-6 space-y-8">
      {/* Header */}
      <div className="text-center">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">
          Complete Workflow Test
        </h1>
        <p className="text-gray-600">
          Test the complete document upload and query workflow
        </p>
      </div>

      {/* Progress Steps */}
      <div className="bg-white rounded-lg shadow-md p-6">
        <h2 className="text-xl font-semibold mb-4">Workflow Progress</h2>
        
        <div className="space-y-4">
          {steps.map((step, index) => (
            <div
              key={step.id}
              className={`flex items-center p-4 rounded-lg border ${getStepColor(step.status)}`}
            >
              <div className="flex items-center space-x-4 flex-1">
                <span className="text-2xl">{getStepIcon(step.status)}</span>
                <div>
                  <h3 className="font-medium">{step.title}</h3>
                  <p className="text-sm opacity-75">{step.description}</p>
                  {step.error && (
                    <p className="text-sm text-red-600 mt-1">Error: {step.error}</p>
                  )}
                </div>
              </div>
              
              <div className="text-sm font-medium">
                Step {index + 1}
              </div>
            </div>
          ))}
        </div>

        <div className="mt-6 flex justify-between items-center">
          <div className="text-sm text-gray-600">
            Progress: {steps.filter(s => s.status === 'completed').length} / {steps.length} completed
          </div>
          
          <Button
            onClick={resetWorkflow}
            variant="outline"
          >
            Reset Workflow
          </Button>
        </div>
      </div>

      {/* Step Content */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Upload Section */}
        <div className="bg-white rounded-lg shadow-md p-6">
          <h2 className="text-xl font-semibold mb-4">Document Upload</h2>
          
          {currentStep === 0 && (
            <DocumentUpload
              onUploadSuccess={handleUploadSuccess}
              onUploadError={handleUploadError}
              maxFiles={5}
              userId={userId}
            />
          )}
          
          {currentStep > 0 && (
            <div className="space-y-4">
              <div className="text-green-600 font-medium">
                ✅ {uploadedDocuments.length} document(s) uploaded successfully
              </div>
              
              <div className="space-y-2">
                {uploadedDocuments.map((doc, index) => (
                  <div key={doc.id || index} className="flex items-center space-x-2 text-sm">
                    <span className="w-2 h-2 bg-green-500 rounded-full"></span>
                    <span>{doc.originalName}</span>
                    <span className="text-gray-500">v{doc.version}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Dashboard Stats */}
        <div className="bg-white rounded-lg shadow-md p-6">
          <h2 className="text-xl font-semibold mb-4">Dashboard Statistics</h2>
          
          {dashboardStats ? (
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="bg-blue-50 p-3 rounded-lg">
                  <div className="text-2xl font-bold text-blue-600">
                    {dashboardStats.totalDocuments}
                  </div>
                  <div className="text-sm text-blue-800">Total Documents</div>
                </div>
                
                <div className="bg-green-50 p-3 rounded-lg">
                  <div className="text-2xl font-bold text-green-600">
                    {dashboardStats.latestVersionsOnly}
                  </div>
                  <div className="text-sm text-green-800">Latest Versions</div>
                </div>
              </div>
              
              {dashboardStats.byStatus && (
                <div>
                  <h4 className="font-medium mb-2">Processing Status</h4>
                  <div className="space-y-1">
                    {Object.entries(dashboardStats.byStatus).map(([status, count]) => (
                      <div key={status} className="flex justify-between text-sm">
                        <span className="capitalize">{status}:</span>
                        <span className="font-medium">{count as number}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="text-gray-500 text-center py-8">
              {currentStep < 2 ? 'Waiting for documents to be processed...' : 'Loading statistics...'}
            </div>
          )}
        </div>
      </div>

      {/* Query Interface */}
      {currentStep >= 3 && (
        <div className="bg-white rounded-lg shadow-md overflow-hidden">
          <div className="p-6 border-b border-gray-200">
            <h2 className="text-xl font-semibold">Query Interface Test</h2>
            <p className="text-gray-600 mt-1">
              Test querying your uploaded documents
            </p>
          </div>
          
          <div className="h-96">
            <ChatInterface
              sessionId={sessionId}
              uploadedFiles={uploadedDocuments}
              onNewChat={handleNewChat}
            />
          </div>
        </div>
      )}

      {/* Test Suggestions */}
      {currentStep >= 3 && (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-6">
          <h3 className="text-lg font-semibold text-yellow-800 mb-2">
            Suggested Test Queries
          </h3>
          <div className="space-y-2 text-sm text-yellow-700">
            <p>• "What is the main purpose of the uploaded documents?"</p>
            <p>• "Summarize the key points from the documents"</p>
            <p>• "What compliance requirements are mentioned?"</p>
            <p>• "Are there any risk factors identified?"</p>
            <p>• "What are the main recommendations?"</p>
          </div>
        </div>
      )}
    </div>
  );
};

export default WorkflowTest;