import React, { useState, useEffect } from 'react';
import { 
  Shield, 
  FileText, 
  AlertTriangle, 
  CheckCircle, 
  TrendingUp, 
  Clock,
  BarChart3,
  PieChart,
  Download,
  RefreshCw
} from 'lucide-react';

const AuditDashboard = ({ sessionId, apiBaseUrl }) => {
  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedFramework, setSelectedFramework] = useState('SOX');

  useEffect(() => {
    fetchDashboardData();
  }, [sessionId, selectedFramework, fetchDashboardData]);

  const fetchDashboardData = useCallback(async () => {
    setLoading(true);
    try {
      const response = await fetch(`${apiBaseUrl}/api/audit/dashboard`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          sessionId,
          framework: selectedFramework
        })
      });
      
      if (response.ok) {
        const data = await response.json();
        setDashboardData(data);
      }
    } catch (error) {
      console.error('Error fetching dashboard data:', error);
    } finally {
      setLoading(false);
    }
  });

  const ComplianceScoreCard = ({ title, score, maxScore, color, icon: Icon }) => (
    <div className="glass-card rounded-2xl p-6 hover:glow-hover transition-all duration-300">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-white/80">{title}</p>
          <p className="text-3xl font-bold text-white mt-1">
            {score}/{maxScore}
          </p>
          <p className="text-sm text-white/70 mt-1">
            {Math.round((score / maxScore) * 100)}% Complete
          </p>
        </div>
        <div className={`p-3 rounded-xl glass ${color}`}>
          <Icon className="h-6 w-6 text-white" />
        </div>
      </div>
      <div className="mt-6">
        <div className="w-full glass rounded-full h-2">
          <div 
            className={`h-2 rounded-full bg-gradient-to-r ${color} transition-all duration-500`}
            style={{ width: `${(score / maxScore) * 100}%` }}
          />
        </div>
      </div>
    </div>
  );

  const GapAnalysisCard = ({ gaps }) => (
    <div className="glass-card rounded-2xl p-6 hover:glow-hover transition-all duration-300">
      <div className="flex items-center justify-between mb-6">
        <h3 className="text-lg font-semibold text-white">Gap Analysis</h3>
        <AlertTriangle className="h-6 w-6 text-amber-400" />
      </div>
      
      {gaps && gaps.length > 0 ? (
        <div className="space-y-4">
          {gaps.slice(0, 5).map((gap, index) => (
            <div key={index} className="flex items-start space-x-4 p-4 glass rounded-xl hover:glow-hover transition-all duration-200">
              <AlertTriangle className="h-4 w-4 text-amber-400 mt-1 flex-shrink-0" />
              <div className="flex-1">
                <p className="text-sm font-medium text-white mb-1">{gap.title}</p>
                <p className="text-xs text-white/70 mb-2">{gap.description}</p>
                <span className={`inline-block px-3 py-1 text-xs font-medium rounded-full glass ${
                  gap.severity === 'high' ? 'text-red-300 border-red-400/30' :
                  gap.severity === 'medium' ? 'text-amber-300 border-amber-400/30' :
                  'text-yellow-300 border-yellow-400/30'
                }`}>
                  {gap.severity} priority
                </span>
              </div>
            </div>
          ))}
          {gaps.length > 5 && (
            <p className="text-sm text-white/60 text-center pt-2">
              +{gaps.length - 5} more gaps identified
            </p>
          )}
        </div>
      ) : (
        <div className="text-center py-8">
          <CheckCircle className="h-12 w-12 text-green-400 mx-auto mb-3" />
          <p className="text-sm text-white/70">No critical gaps identified</p>
        </div>
      )}
    </div>
  );

  const DocumentStatusCard = ({ documents }) => (
    <div className="glass-card rounded-2xl p-6 hover:glow-hover transition-all duration-300">
      <div className="flex items-center justify-between mb-6">
        <h3 className="text-lg font-semibold text-white">Document Status</h3>
        <FileText className="h-6 w-6 text-blue-400" />
      </div>
      
      {documents && documents.length > 0 ? (
        <div className="space-y-4">
          {documents.map((doc, index) => (
            <div key={index} className="flex items-center justify-between p-4 glass rounded-xl hover:glow-hover transition-all duration-200">
              <div className="flex items-center space-x-4">
                <FileText className="h-4 w-4 text-white/70" />
                <div>
                  <p className="text-sm font-medium text-white">{doc.name}</p>
                  <p className="text-xs text-white/60">Version {doc.version}</p>
                </div>
              </div>
              <div className="flex items-center space-x-3">
                {doc.isLatest ? (
                  <CheckCircle className="h-4 w-4 text-green-400" />
                ) : (
                  <AlertTriangle className="h-4 w-4 text-amber-400" />
                )}
                <span className={`text-xs px-3 py-1 font-medium rounded-full glass ${
                  doc.isLatest ? 'text-green-300 border-green-400/30' : 'text-amber-300 border-amber-400/30'
                }`}>
                  {doc.isLatest ? 'Current' : 'Outdated'}
                </span>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="text-center py-8">
          <FileText className="h-12 w-12 text-white/30 mx-auto mb-3" />
          <p className="text-sm text-white/60">No documents uploaded</p>
        </div>
      )}
    </div>
  );

  if (loading) {
    return (
      <div className="min-h-screen p-6 flex items-center justify-center">
        <div className="glass-card rounded-2xl p-8 flex items-center space-x-4">
          <RefreshCw className="h-8 w-8 animate-spin text-blue-400" />
          <span className="text-white font-medium">Loading dashboard...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen p-6 space-y-8">
      {/* Header */}
      <div className="max-w-7xl mx-auto">
        <div className="glass-card rounded-2xl p-8">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-4xl font-bold text-white mb-2">Audit Dashboard</h1>
              <p className="text-white/70 text-lg">Compliance readiness overview</p>
            </div>
            <div className="flex items-center space-x-4">
              <select
                value={selectedFramework}
                onChange={(e) => setSelectedFramework(e.target.value)}
                className="px-4 py-3 glass rounded-xl text-white bg-white/10 border border-white/20 focus:glow"
              >
                <option value="SOX">SOX Compliance</option>
                <option value="ISO">ISO 27001</option>
                <option value="GDPR">GDPR</option>
                <option value="HIPAA">HIPAA</option>
              </select>
              <button
                onClick={fetchDashboardData}
                className="px-6 py-3 glass rounded-xl text-white hover:glow-hover flex items-center space-x-2 font-medium"
              >
                <RefreshCw className="h-4 w-4" />
                <span>Refresh</span>
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Compliance Score Cards */}
      <div className="max-w-7xl mx-auto">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <ComplianceScoreCard
            title="Overall Compliance"
            score={dashboardData?.overallScore || 85}
            maxScore={100}
            color="from-blue-400 to-blue-600"
            icon={Shield}
          />
          <ComplianceScoreCard
            title="Documentation"
            score={dashboardData?.documentationScore || 92}
            maxScore={100}
            color="from-green-400 to-green-600"
            icon={FileText}
          />
          <ComplianceScoreCard
            title="Controls"
            score={dashboardData?.controlsScore || 78}
            maxScore={100}
            color="from-purple-400 to-purple-600"
            icon={CheckCircle}
          />
          <ComplianceScoreCard
            title="Readiness"
            score={dashboardData?.readinessScore || 88}
            maxScore={100}
            color="from-amber-400 to-amber-600"
            icon={TrendingUp}
          />
        </div>
      </div>

      {/* Main Content Grid */}
      <div className="max-w-7xl mx-auto">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          <GapAnalysisCard gaps={dashboardData?.gaps || [
            { title: "Access Control Review", description: "Quarterly access review overdue", severity: "high" },
            { title: "Policy Updates", description: "Security policies need annual review", severity: "medium" }
          ]} />
          <DocumentStatusCard documents={dashboardData?.documents || [
            { name: "SOX Controls Matrix", version: "2.1", isLatest: true },
            { name: "Risk Assessment", version: "1.8", isLatest: false },
            { name: "Audit Procedures", version: "3.0", isLatest: true }
          ]} />
        </div>
      </div>

      {/* Compliance Trend Chart Placeholder */}
      <div className="max-w-7xl mx-auto">
        <div className="glass-card rounded-2xl p-8">
          <div className="flex items-center justify-between mb-6">
            <h3 className="text-2xl font-bold text-white">Compliance Trends</h3>
            <div className="flex items-center space-x-4">
              <BarChart3 className="h-6 w-6 text-blue-400" />
              <button className="glass px-4 py-2 rounded-xl text-white hover:glow-hover flex items-center space-x-2 font-medium">
                <Download className="h-4 w-4" />
                <span>Export Report</span>
              </button>
            </div>
          </div>
          <div className="h-64 glass rounded-2xl flex items-center justify-center">
            <div className="text-center">
              <PieChart className="h-16 w-16 text-white/30 mx-auto mb-4" />
              <p className="text-white font-medium">Compliance trend visualization</p>
              <p className="text-sm text-white/60 mt-1">Chart implementation pending</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AuditDashboard;