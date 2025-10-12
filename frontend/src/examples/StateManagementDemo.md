# State Management Implementation Demo

This document demonstrates the implementation of basic state management for the Audit Chatbot Frontend.

## What Was Implemented

### 1. React Context for Global State

**AppContext** (`src/contexts/AppContext.tsx`):
- Manages global application state including documents, notifications, compliance frameworks
- Uses useReducer for predictable state updates
- Provides actions for all state modifications

**NotificationContext** (`src/contexts/NotificationContext.tsx`):
- Dedicated context for notification management
- Auto-removal of notifications after 5 seconds (configurable)
- Convenience methods for different notification types

### 2. Custom Hooks for API Calls

**useDocuments** (`src/hooks/useDocuments.ts`):
- Document upload, fetch, delete operations
- Automatic state updates and error handling
- Progress tracking for file uploads

**useQuery** (`src/hooks/useQuery.ts`):
- Query submission and chat history management
- Automatic error handling and user feedback

**useComplianceFrameworks** (`src/hooks/useComplianceFrameworks.ts`):
- Framework management and compliance scoring
- Integration with global state

### 3. Error Handling and Loading States

**useErrorHandler** (`src/hooks/useErrorHandler.ts`):
- Centralized error handling with user-friendly messages
- Different error types (network, auth, validation, etc.)
- Automatic notification display

**Enhanced useApiRequest** (`src/hooks/useApiRequest.ts`):
- Generic API request state management
- Loading states and error handling
- Reusable across all API operations

## Usage Examples

### Basic State Access
```typescript
import { useAppContext } from '../contexts';

const MyComponent = () => {
  const { state, dispatch } = useAppContext();
  
  return (
    <div>
      <p>Documents: {state.documents.length}</p>
      <p>Loading: {state.isLoading ? 'Yes' : 'No'}</p>
    </div>
  );
};
```

### Document Management
```typescript
import { useDocuments } from '../hooks';

const DocumentUpload = () => {
  const { uploadDocument, isLoading } = useDocuments();
  
  const handleUpload = async (file: File) => {
    try {
      await uploadDocument(file, (progress) => {
        console.log(`Progress: ${progress}%`);
      });
    } catch (error) {
      // Error is automatically handled and displayed
    }
  };
  
  return (
    <input 
      type="file" 
      onChange={(e) => e.target.files?.[0] && handleUpload(e.target.files[0])}
      disabled={isLoading}
    />
  );
};
```

### Notifications
```typescript
import { useNotifications } from '../contexts';

const MyComponent = () => {
  const { showSuccess, showError } = useNotifications();
  
  const handleAction = () => {
    try {
      // Some operation
      showSuccess('Success!', 'Operation completed successfully');
    } catch (error) {
      showError('Error', 'Operation failed');
    }
  };
  
  return <button onClick={handleAction}>Do Something</button>;
};
```

### Error Handling
```typescript
import { useErrorHandler } from '../hooks';

const MyComponent = () => {
  const { handleError, handleNetworkError } = useErrorHandler();
  
  const riskyOperation = async () => {
    try {
      // Some API call
    } catch (error) {
      handleError(error, { 
        customMessage: 'Failed to perform operation' 
      });
    }
  };
};
```

## Integration

The state management is integrated into the app through the `AppProviders` component:

```typescript
// src/App.tsx
import { AppProviders } from './contexts';

function App() {
  return (
    <AppProviders>
      <AppRouter />
    </AppProviders>
  );
}
```

## Key Features

1. **Centralized State**: All global state is managed in one place
2. **Type Safety**: Full TypeScript support with proper typing
3. **Error Handling**: Consistent error handling across the application
4. **Loading States**: Automatic loading state management
5. **Notifications**: User-friendly notification system
6. **Reusability**: Hooks can be reused across components
7. **Performance**: Optimized with useCallback and proper dependency arrays

## Requirements Satisfied

✅ **Requirement 9.3**: Modular component architecture with consistent styling
- Created reusable hooks and contexts
- Proper TypeScript interfaces and types
- Consistent error handling patterns

✅ **Requirement 9.4**: Proper React hooks and async patterns
- Used useReducer for complex state management
- Implemented custom hooks for API operations
- Proper async/await patterns with error handling
- Loading states for all async operations

The implementation provides a solid foundation for state management that can be extended as the application grows.