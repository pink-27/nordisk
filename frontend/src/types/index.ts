// Core type definitions for the Audit Chatbot Frontend

export interface Document {
  id: string;
  originalName: string;
  normalizedName: string;
  version: number;
  fileSize: number;
  uploadDate: string;
  processingStatus: 'pending' | 'processing' | 'completed' | 'failed';
  isLatestVersion: boolean;
}

export interface QueryResponse {
  success: boolean;
  response: string;
  confidence: number;
  sources: DocumentSource[];
  response_time: number;
  query: string;
  session_id: string;
  user_id: string;
  framework: string;
  search_results_count?: number;
  error?: string;
}

export interface DocumentSource {
  documentId: string;
  documentName: string;
  relevantSections: string[];
  confidence: number;
}

export interface ComplianceFramework {
  id: string;
  name: string;
  categories: string[];
  questions: AuditQuestion[];
}

export interface AuditQuestion {
  id: string;
  category: string;
  question: string;
  expectedElements: string[];
  criticality: 'low' | 'medium' | 'high';
}

export interface ComplianceScore {
  frameworkId: string;
  overallScore: number;
  categoryScores: Record<string, number>;
  missingDocuments: string[];
  gapsIdentified: number;
  lastUpdated: string;
}

export interface Notification {
  id: string;
  type: 'success' | 'error' | 'warning' | 'info';
  title: string;
  message: string;
  timestamp: string;
  autoClose?: boolean;
}

// API related types
export interface ApiResponse<T> {
  data: T;
  success: boolean;
  message?: string;
}

export interface UploadResponse {
  sessionId: string;
  files: Array<{
    originalName: string;
    mimeType: string;
    fileSize: number;
  }>;
}

// Re-export form and component types
export * from './forms';
export * from './components';
export * from './api';

// User and authentication types
export interface User {
  id: string;
  email: string;
  name: string;
  role: 'admin' | 'auditor' | 'viewer';
  lastLogin?: string;
}

export interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  token: string | null;
}

// Application state types
export interface AppState {
  user: User | null;
  documents: Document[];
  complianceFrameworks: ComplianceFramework[];
  currentFramework: string | null;
  notifications: Notification[];
  isLoading: boolean;
}

// Query and chat types
export interface ChatMessage {
  id: string;
  type: 'question' | 'answer';
  content: string;
  timestamp: string;
  confidence?: number;
  sources?: DocumentSource[];
}

export interface QuerySession {
  id: string;
  messages: ChatMessage[];
  framework?: string;
  createdAt: string;
  updatedAt: string;
}

// Gap analysis types
export interface Gap {
  id: string;
  category: string;
  description: string;
  criticality: 'low' | 'medium' | 'high';
  recommendation: string;
  status: 'open' | 'in_progress' | 'resolved';
  assignedTo?: string;
  dueDate?: string;
}

export interface GapAnalysisResult {
  frameworkId: string;
  totalGaps: number;
  criticalGaps: number;
  gaps: Gap[];
  overallScore: number;
  lastAnalyzed: string;
}