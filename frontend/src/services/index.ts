// Export all services and API client
export { apiClient } from './apiClient';
export { documentService } from './documentService';
export { queryService } from './queryService';
export { dashboardService } from './dashboardService';
export type { ApiError, ApiResponse } from './apiClient';
export type { QueryRequest } from './queryService';
export type { 
  DashboardStats, 
  DocumentStats, 
  VectorStats, 
  ActivityItem, 
  ComplianceScore 
} from './dashboardService';