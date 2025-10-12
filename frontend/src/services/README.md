# API Services

This directory contains the centralized API configuration and request handling system for the Audit Chatbot Frontend.

## Files

- `api.config.ts` - Centralized API configuration with environment variables
- `apiClient.ts` - Main API client class with Axios integration
- `documentService.ts` - Document-related API calls
- `queryService.ts` - Query-related API calls
- `apiTest.ts` - Test utilities for API client
- `index.ts` - Main exports

## Usage

### Basic API Client Usage

```typescript
import { apiClient } from './services';

// GET request
const data = await apiClient.get<MyType>('/api/endpoint');

// POST request
const result = await apiClient.post<ResponseType>('/api/endpoint', { data });

// File upload with progress
const uploadResult = await apiClient.uploadFile(
  '/api/upload',
  file,
  (progress) => console.log(`Upload progress: ${progress}%`)
);
```

### Using Service Modules

```typescript
import { documentService, queryService } from './services';

// Upload a document
const uploadResponse = await documentService.uploadDocument(
  file,
  (progress) => setUploadProgress(progress)
);

// Submit a query
const queryResponse = await queryService.submitQuery({
  question: 'What are the SOX requirements?',
  framework: 'SOX'
});
```

### Using with React Hooks

```typescript
import { useApiRequest } from '../hooks/useApiRequest';
import { documentService } from '../services';

function MyComponent() {
  const { data, isLoading, error, execute } = useApiRequest<Document[]>();

  const loadDocuments = () => {
    execute(() => documentService.getDocuments());
  };

  return (
    <div>
      {isLoading && <p>Loading...</p>}
      {error && <p>Error: {error}</p>}
      {data && <p>Loaded {data.length} documents</p>}
      <button onClick={loadDocuments}>Load Documents</button>
    </div>
  );
}
```

## Configuration

The API client uses environment variables for configuration:

- `VITE_API_BASE_URL` - Backend API base URL (default: http://localhost:8000)

## Features

- ✅ Centralized API configuration
- ✅ Automatic retry logic with exponential backoff
- ✅ Request/response interceptors
- ✅ Error handling and normalization
- ✅ File upload with progress tracking
- ✅ Multiple file upload support
- ✅ Authentication token management
- ✅ Loading states and error handling hooks
- ✅ TypeScript support with proper typing