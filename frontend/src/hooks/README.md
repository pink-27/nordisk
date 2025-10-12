# Hooks Directory

This directory contains custom React hooks for the Audit Chatbot Frontend application.

## Current Hooks

- `useApiRequest.ts` - Generic hook for managing API request states
- `useAppActions.ts` - Hook for managing application state actions
- `useComplianceFrameworks.ts` - Hook for compliance framework operations
- `useDashboard.ts` - Hook for dashboard-specific functionality
- `useDocuments.ts` - Hook for document management operations
- `useErrorHandler.ts` - Hook for centralized error handling
- `useQuery.ts` - Hook for query operations and chat history
- `useQuerySession.ts` - Hook for managing query sessions

## Usage

Import hooks from this directory to use in your components:

```typescript
import { useApiRequest } from '../hooks/useApiRequest';
import { useDocuments } from '../hooks/useDocuments';
import { useNotifications } from '../contexts';
```