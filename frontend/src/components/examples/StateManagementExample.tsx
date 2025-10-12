import React from 'react';
import { useAppContext, useNotifications } from '../../contexts';
import { useDocuments, useErrorHandler } from '../../hooks';

/**
 * Example component demonstrating the usage of state management hooks
 * This component shows how to:
 * - Access global state
 * - Use notification system
 * - Handle document operations
 * - Manage errors
 */
export const StateManagementExample: React.FC = () => {
  const { state } = useAppContext();
  const { showSuccess, showError, showInfo } = useNotifications();
  const { documents, isLoading, fetchDocuments, uploadDocument } = useDocuments('demo-user');
  const { handleError } = useErrorHandler();

  const handleTestNotifications = () => {
    showSuccess('Success!', 'This is a success notification');
    setTimeout(() => {
      showInfo('Info', 'This is an info notification');
    }, 1000);
    setTimeout(() => {
      showError('Error', 'This is an error notification');
    }, 2000);
  };

  const handleTestError = () => {
    try {
      throw new Error('This is a test error');
    } catch (error) {
      handleError(error, { customMessage: 'Custom error message for testing' });
    }
  };

  const handleFileUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    try {
      await uploadDocument(file, (progress) => {
        console.log(`Upload progress: ${progress}%`);
      });
    } catch (error) {
      // Error is already handled by the hook
      console.log('Upload failed');
    }
  };

  return (
    <div className="p-6 max-w-2xl mx-auto">
      <h2 className="text-2xl font-bold mb-6">State Management Example</h2>
      
      {/* Global State Display */}
      <div className="mb-6 p-4 bg-gray-100 rounded-lg">
        <h3 className="text-lg font-semibold mb-2">Global State</h3>
        <p>Documents: {state.documents.length}</p>
        <p>Current Framework: {state.currentFramework || 'None'}</p>
        <p>Loading: {state.isLoading ? 'Yes' : 'No'}</p>
        <p>Error: {state.error || 'None'}</p>
      </div>

      {/* Notification Testing */}
      <div className="mb-6">
        <h3 className="text-lg font-semibold mb-2">Notification System</h3>
        <button
          onClick={handleTestNotifications}
          className="px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600 mr-2"
        >
          Test Notifications
        </button>
        <button
          onClick={handleTestError}
          className="px-4 py-2 text-white rounded hover:bg-red-600"
        >
          Test Error Handling
        </button>
      </div>

      {/* Document Management */}
      <div className="mb-6">
        <h3 className="text-lg font-semibold mb-2">Document Management</h3>
        <div className="mb-4">
          <button
            onClick={fetchDocuments}
            disabled={isLoading}
            className="px-4 py-2 bg-green-500 text-white rounded hover:bg-green-600 disabled:opacity-50 mr-2"
          >
            {isLoading ? 'Loading...' : 'Fetch Documents'}
          </button>
          <input
            type="file"
            onChange={handleFileUpload}
            className="ml-2"
            accept=".pdf,.docx,.txt,.xlsx"
          />
        </div>
        
        {documents.length > 0 && (
          <div className="bg-gray-50 p-4 rounded">
            <h4 className="font-medium mb-2">Documents ({documents.length})</h4>
            <ul className="space-y-1">
              {documents.slice(0, 5).map((doc) => (
                <li key={doc.id} className="text-sm">
                  {doc.originalName} - {doc.processingStatus}
                </li>
              ))}
              {documents.length > 5 && (
                <li className="text-sm text-gray-500">
                  ... and {documents.length - 5} more
                </li>
              )}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
};