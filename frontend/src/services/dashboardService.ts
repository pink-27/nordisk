import { apiClient } from './apiClient';

// Dashboard-specific types
export interface DashboardStats {
  documentStats: DocumentStats;
  vectorStats: VectorStats;
  recentActivity: ActivityItem[];
  complianceScore?: ComplianceScore;
}

export interface DocumentStats {
  total_documents: number;
  by_status: Record<string, number>;
  by_mime_type: Record<string, number>;
  latest_versions_only: number;
}

export interface VectorStats {
  total_chunks: number;
  unique_documents: number;
  collection_name: string;
  embedding_dimension: number;
}

export interface ActivityItem {
  id: string;
  type: 'document_upload' | 'query_processed' | 'gap_analysis' | 'compliance_check';
  message: string;
  timestamp: string;
  status: 'success' | 'warning' | 'error' | 'info';
}

export interface ComplianceScore {
  overallScore: number;
  frameworkScores: Record<string, number>;
  lastUpdated: string;
}

class DashboardService {
  /**
   * Get document processing statistics
   */
  async getDocumentStats(userId?: string): Promise<DocumentStats> {
    const params = userId ? `?user_id=${userId}` : '';
    const url = `/api/documents/stats/processing${params}`;
    
    try {
      const result = await apiClient.get<DocumentStats>(url);
      return result;
    } catch (error) {
      console.error('Error fetching document stats:', error);
      throw error;
    }
  }

  /**
   * Get vector store statistics
   */
  async getVectorStats(): Promise<VectorStats> {
    const url = '/api/vector/stats';
    
    try {
      const result = await apiClient.get<VectorStats>(url);
      return result;
    } catch (error) {
      console.error('Error fetching vector stats:', error);
      throw error;
    }
  }

  /**
   * Get recent activity (mock implementation for now)
   * TODO: Replace with actual backend endpoint when available
   */
  async getRecentActivity(limit: number = 10): Promise<ActivityItem[]> {
    // Mock data for now - replace with actual API call when endpoint is available
    const mockActivity: ActivityItem[] = [
      {
        id: '1',
        type: 'document_upload',
        message: 'Document "SOX Compliance Report.pdf" uploaded successfully',
        timestamp: new Date(Date.now() - 2 * 60 * 60 * 1000).toISOString(), // 2 hours ago
        status: 'success'
      },
      {
        id: '2',
        type: 'query_processed',
        message: 'Query about "Internal Controls" processed with 85% confidence',
        timestamp: new Date(Date.now() - 4 * 60 * 60 * 1000).toISOString(), // 4 hours ago
        status: 'success'
      },
      {
        id: '3',
        type: 'gap_analysis',
        message: 'Gap analysis completed for GDPR framework - 3 gaps identified',
        timestamp: new Date(Date.now() - 1 * 24 * 60 * 60 * 1000).toISOString(), // 1 day ago
        status: 'warning'
      },
      {
        id: '4',
        type: 'document_upload',
        message: 'Document "Risk Assessment Matrix.xlsx" processing failed',
        timestamp: new Date(Date.now() - 2 * 24 * 60 * 60 * 1000).toISOString(), // 2 days ago
        status: 'error'
      },
      {
        id: '5',
        type: 'compliance_check',
        message: 'SOX compliance score updated to 87%',
        timestamp: new Date(Date.now() - 3 * 24 * 60 * 60 * 1000).toISOString(), // 3 days ago
        status: 'info'
      }
    ];

    return mockActivity.slice(0, limit);
  }

  /**
   * Get compliance scores (placeholder implementation)
   * TODO: Connect to actual compliance scoring endpoint when available
   */
  async getComplianceScore(): Promise<ComplianceScore | null> {
    // Placeholder implementation - replace with actual API call
    try {
      // This would be replaced with actual API call to compliance endpoint
      return {
        overallScore: 85,
        frameworkScores: {
          'SOX': 87,
          'GDPR': 82,
          'ISO27001': 88,
          'HIPAA': 79
        },
        lastUpdated: new Date().toISOString()
      };
    } catch (error) {
      console.warn('Compliance scoring not available yet:', error);
      return null;
    }
  }

  /**
   * Get comprehensive dashboard data
   */
  async getDashboardData(userId?: string): Promise<DashboardStats> {
    try {
      const [documentStats, vectorStats, recentActivity, complianceScore] = await Promise.allSettled([
        this.getDocumentStats(userId),
        this.getVectorStats(),
        this.getRecentActivity(),
        this.getComplianceScore()
      ]);

      const result = {
        documentStats: documentStats.status === 'fulfilled' ? documentStats.value : {
          total_documents: 0,
          by_status: {},
          by_mime_type: {},
          latest_versions_only: 0
        },
        vectorStats: vectorStats.status === 'fulfilled' ? vectorStats.value : {
          total_chunks: 0,
          unique_documents: 0,
          collection_name: 'document_chunks',
          embedding_dimension: 0
        },
        recentActivity: recentActivity.status === 'fulfilled' ? recentActivity.value : [],
        complianceScore: complianceScore.status === 'fulfilled' ? complianceScore.value || undefined : undefined
      };

      return result;
    } catch (error) {
      console.error('Error fetching dashboard data:', error);
      throw error;
    }
  }

  /**
   * Format timestamp for display
   */
  formatTimestamp(timestamp: string): string {
    const date = new Date(timestamp);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
    const diffDays = Math.floor(diffHours / 24);

    if (diffHours < 1) {
      const diffMinutes = Math.floor(diffMs / (1000 * 60));
      return `${diffMinutes} minute${diffMinutes !== 1 ? 's' : ''} ago`;
    } else if (diffHours < 24) {
      return `${diffHours} hour${diffHours !== 1 ? 's' : ''} ago`;
    } else if (diffDays < 7) {
      return `${diffDays} day${diffDays !== 1 ? 's' : ''} ago`;
    } else {
      return date.toLocaleDateString();
    }
  }

  /**
   * Get activity status color for UI
   */
  getActivityStatusColor(status: ActivityItem['status']): string {
    switch (status) {
      case 'success':
        return 'text-green-600 bg-green-100';
      case 'warning':
        return 'text-yellow-600 bg-yellow-100';
      case 'error':
        return 'text-red-600 bg-red-100';
      case 'info':
        return 'text-blue-600 bg-blue-100';
      default:
        return 'text-gray-600 bg-gray-100';
    }
  }

  /**
   * Get activity icon based on type
   */
  getActivityIcon(type: ActivityItem['type']): string {
    switch (type) {
      case 'document_upload':
        return '📄';
      case 'query_processed':
        return '💬';
      case 'gap_analysis':
        return '🔍';
      case 'compliance_check':
        return '✅';
      default:
        return '📋';
    }
  }
}

export const dashboardService = new DashboardService();