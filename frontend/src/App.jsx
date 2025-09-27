import { useState } from 'react';
import './App.css';
import FileUpload from './components/FileUpload';
import ChatInterface from './components/ChatInterface';

// Define the base URL for your backend API
const API_BASE_URL = 'http://localhost:5001';

function App() {
  // State to manage the current view: 'upload' or 'chat'
  const [currentView, setCurrentView] = useState('upload');
  
  // State to store session data (ID and files) from the backend
  const [sessionData, setSessionData] = useState({
    sessionId: null,
    files: [],
  });

  /**
   * This function is called by FileUpload after a successful API call.
   * It stores the new session data and switches the view to the chat interface.
   * @param {object} data - The response data from the /api/upload endpoint.
   */
  const handleUploadSuccess = (data) => {
    setSessionData({
      sessionId: data.sessionId,
      // We only need the name and type for the chat interface display
      files: data.files.map(f => ({ name: f.originalName, type: f.mimeType })),
    });
    setCurrentView('chat'); // Switch to the chat view
  };

  /**
   * This function allows the user to end the current session and start a new chat,
   * returning them to the file upload screen.
   */
  const handleNewChat = () => {
    // Here you might want to call an API to delete the session on the server
    // fetch(`${API_BASE_URL}/api/session/${sessionData.sessionId}`, { method: 'DELETE' });
    
    setSessionData({ sessionId: null, files: [] });
    setCurrentView('upload');
  };

  return (
    <div className="App">
      {currentView === 'upload' ? (
        <FileUpload 
          onUploadSuccess={handleUploadSuccess} 
          apiBaseUrl={API_BASE_URL} 
        />
      ) : (
        <ChatInterface 
          sessionId={sessionData.sessionId}
          uploadedFiles={sessionData.files} 
          onNewChat={handleNewChat}
          apiBaseUrl={API_BASE_URL}
        />
      )}
    </div>
  );
}

export default App;