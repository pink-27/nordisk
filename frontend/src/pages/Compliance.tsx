import React from 'react';
import { Shield, CheckCircle, AlertTriangle, XCircle, TrendingUp, Award, FileCheck } from 'lucide-react';

const Compliance: React.FC = () => {
  const frameworks = [
    {
      name: 'SOX Compliance',
      score: 85,
      status: 'good',
      icon: <Shield className="w-6 h-6" />,
      color: 'from-green-400 to-emerald-500',
      requirements: 24,
      completed: 20
    },
    {
      name: 'GDPR',
      score: 72,
      status: 'warning',
      icon: <Shield className="w-6 h-6" />,
      color: 'from-amber-400 to-orange-500',
      requirements: 18,
      completed: 13
    },
    {
      name: 'ISO 27001',
      score: 58,
      status: 'critical',
      icon: <Shield className="w-6 h-6" />,
      color: 'from-red-400 to-pink-500',
      requirements: 32,
      completed: 18
    },
    {
      name: 'HIPAA',
      score: 91,
      status: 'excellent',
      icon: <Shield className="w-6 h-6" />,
      color: 'from-blue-400 to-indigo-500',
      requirements: 16,
      completed: 15
    }
  ];

  const complianceItems = [
    {
      title: 'Data Privacy Controls',
      status: 'compliant',
      icon: <CheckCircle className="w-5 h-5" />,
      description: 'All data privacy measures are properly implemented and documented.'
    },
    {
      title: 'Access Management',
      status: 'review',
      icon: <AlertTriangle className="w-5 h-5" />,
      description: 'User access controls need review for compliance with latest standards.'
    },
    {
      title: 'Incident Response',
      status: 'non-compliant',
      icon: <XCircle className="w-5 h-5" />,
      description: 'Incident response procedures require immediate attention and updates.'
    },
    {
      title: 'Data Encryption',
      status: 'compliant',
      icon: <CheckCircle className="w-5 h-5" />,
      description: 'All sensitive data is properly encrypted at rest and in transit.'
    },
    {
      title: 'Audit Logging',
      status: 'compliant',
      icon: <CheckCircle className="w-5 h-5" />,
      description: 'Comprehensive audit logs are maintained for all system activities.'
    },
    {
      title: 'Risk Assessment',
      status: 'review',
      icon: <AlertTriangle className="w-5 h-5" />,
      description: 'Annual risk assessment documentation needs to be updated.'
    }
  ];

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'compliant': return 'text-green-400';
      case 'review': return 'text-amber-400';
      case 'non-compliant': return 'text-red-400';
      default: return 'text-gray-400';
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'compliant': return 'glass text-green-300 border-green-400/30';
      case 'review': return 'glass text-amber-300 border-amber-400/30';
      case 'non-compliant': return 'glass text-red-300 border-red-400/30';
      default: return 'glass text-gray-300 border-gray-400/30';
    }
  };

  const getStatusText = (status: string) => {
    switch (status) {
      case 'compliant': return 'Compliant';
      case 'review': return 'Needs Review';
      case 'non-compliant': return 'Non-Compliant';
      default: return 'Unknown';
    }
  };

  return (
    <div className="min-h-screen p-6 space-y-8">
      {/* Page Header */}
      <div className="max-w-7xl mx-auto">
        <div className="glass-card rounded-2xl p-8">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-4xl font-bold text-white mb-2">Compliance Dashboard</h1>
              <p className="text-white/70 text-lg">Monitor and manage compliance across all frameworks</p>
            </div>
            <div className="flex items-center space-x-4">
              <div className="glass rounded-xl p-4 text-center">
                <TrendingUp className="w-8 h-8 text-green-400 mx-auto mb-2" />
                <div className="text-2xl font-bold text-white">76%</div>
                <div className="text-white/70 text-sm">Overall Score</div>
              </div>
              <div className="glass rounded-xl p-4 text-center">
                <Award className="w-8 h-8 text-blue-400 mx-auto mb-2" />
                <div className="text-2xl font-bold text-white">4</div>
                <div className="text-white/70 text-sm">Frameworks</div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Framework Cards */}
      <div className="max-w-7xl mx-auto">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {frameworks.map((framework, index) => (
            <div key={index} className="glass-card rounded-2xl p-6 hover:glow-hover group">
              <div className="flex items-center justify-between mb-6">
                <div className={`p-3 rounded-xl bg-gradient-to-r ${framework.color} text-white`}>
                  {framework.icon}
                </div>
                <div className="text-right">
                  <div className="text-2xl font-bold text-white">{framework.score}%</div>
                  <div className="text-white/70 text-sm">Score</div>
                </div>
              </div>
              
              <h3 className="text-lg font-semibold text-white mb-4">{framework.name}</h3>
              
              <div className="space-y-3">
                <div className="flex justify-between text-sm">
                  <span className="text-white/70">Progress</span>
                  <span className="text-white">{framework.completed}/{framework.requirements}</span>
                </div>
                <div className="w-full glass rounded-full h-2">
                  <div 
                    className={`h-2 rounded-full bg-gradient-to-r ${framework.color} transition-all duration-500`}
                    style={{ width: `${framework.score}%` }}
                  />
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Compliance Status Overview */}
      <div className="max-w-7xl mx-auto">
        <div className="glass-card rounded-2xl p-8">
          <div className="flex items-center mb-8">
            <FileCheck className="w-8 h-8 text-white mr-3" />
            <h2 className="text-2xl font-bold text-white">Compliance Status Overview</h2>
          </div>
          
          <div className="grid gap-4">
            {complianceItems.map((item, index) => (
              <div key={index} className="glass rounded-xl p-6 hover:glow-hover group">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-4">
                    <div className={`${getStatusColor(item.status)}`}>
                      {item.icon}
                    </div>
                    <div>
                      <h3 className="text-lg font-semibold text-white">{item.title}</h3>
                      <p className="text-white/70 text-sm">{item.description}</p>
                    </div>
                  </div>
                  <div className={`px-4 py-2 rounded-full text-sm font-medium ${getStatusBadge(item.status)}`}>
                    {getStatusText(item.status)}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="max-w-7xl mx-auto">
        <div className="grid md:grid-cols-3 gap-6">
          <div className="glass-card rounded-2xl p-6 text-center hover:glow-hover group">
            <Shield className="w-12 h-12 text-blue-400 mx-auto mb-4 group-hover:scale-110 transition-transform" />
            <h3 className="text-xl font-bold text-white mb-2">Run Audit</h3>
            <p className="text-white/70 mb-4">Perform a comprehensive compliance audit</p>
            <button className="glass px-6 py-2 rounded-xl text-white hover:glow-hover">
              Start Audit
            </button>
          </div>
          
          <div className="glass-card rounded-2xl p-6 text-center hover:glow-hover group">
            <FileCheck className="w-12 h-12 text-green-400 mx-auto mb-4 group-hover:scale-110 transition-transform" />
            <h3 className="text-xl font-bold text-white mb-2">Generate Report</h3>
            <p className="text-white/70 mb-4">Create detailed compliance reports</p>
            <button className="glass px-6 py-2 rounded-xl text-white hover:glow-hover">
              Generate
            </button>
          </div>
          
          <div className="glass-card rounded-2xl p-6 text-center hover:glow-hover group">
            <TrendingUp className="w-12 h-12 text-purple-400 mx-auto mb-4 group-hover:scale-110 transition-transform" />
            <h3 className="text-xl font-bold text-white mb-2">View Trends</h3>
            <p className="text-white/70 mb-4">Analyze compliance trends over time</p>
            <button className="glass px-6 py-2 rounded-xl text-white hover:glow-hover">
              View Trends
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Compliance;