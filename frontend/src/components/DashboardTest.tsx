import React from 'react';
import { useDashboard } from '../hooks/useDashboard';

// Simple test component to verify dashboard functionality
const DashboardTest: React.FC = () => {
  const { data, loading, error } = useDashboard('test-user');

  if (loading) return <div>Loading...</div>;
  if (error) return <div>Error: {error}</div>;
  if (!data) return <div>No data</div>;

  return (
    <div>
      <h2>Dashboard Test</h2>
      <p>Total Documents: {data.documentStats.totalDocuments}</p>
      <p>Vector Chunks: {data.vectorStats.totalChunks}</p>
      <p>Recent Activities: {data.recentActivity.length}</p>
    </div>
  );
};

export default DashboardTest;