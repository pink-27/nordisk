import React from 'react';
import { 
  Clock, 
  User, 
  FileText, 
  MessageSquare, 
  Download, 
  Shield,
  Activity,
  Filter,
  Calendar,
  Search,
  Eye
} from 'lucide-react';

const AuditTrail: React.FC = () => {
  const auditEvents = [
    {
      id: 1,
      type: 'document_upload',
      user: 'John Doe',
      action: 'Uploaded document "SOX Compliance Report.pdf"',
      timestamp: '2024-01-15 14:30:00',
      details: 'File size: 2.3MB, Status: Processed',
      severity: 'info'
    },
    {
      id: 2,
      type: 'query',
      user: 'Jane Smith',
      action: 'Queried about internal controls',
      timestamp: '2024-01-15 13:45:00',
      details: 'Confidence: 92%, Sources: 3 documents',
      severity: 'info'
    },
    {
      id: 3,
      type: 'compliance_check',
      user: 'System',
      action: 'Automated compliance check completed',
      timestamp: '2024-01-15 12:00:00',
      details: 'Framework: SOX, Score: 85%',
      severity: 'success'
    },
    {
      id: 4,
      type: 'document_delete',
      user: 'Admin User',
      action: 'Deleted document "Old Policy v1.0.docx"',
      timestamp: '2024-01-15 11:15:00',
      details: 'Reason: Superseded by newer version',
      severity: 'warning'
    },
    {
      id: 5,
      type: 'login',
      user: 'Sarah Johnson',
      action: 'User logged into the system',
      timestamp: '2024-01-15 10:30:00',
      details: 'IP: 192.168.1.100, Browser: Chrome',
      severity: 'info'
    },
    {
      id: 6,
      type: 'export',
      user: 'Michael Chen',
      action: 'Exported compliance report',
      timestamp: '2024-01-15 09:45:00',
      details: 'Format: PDF, Size: 1.2MB',
      severity: 'info'
    }
  ];

  const getIcon = (type: string) => {
    switch (type) {
      case 'document_upload':
        return <FileText className="w-5 h-5" />;
      case 'document_delete':
        return <FileText className="w-5 h-5" />;
      case 'query':
        return <MessageSquare className="w-5 h-5" />;
      case 'compliance_check':
        return <Shield className="w-5 h-5" />;
      case 'login':
        return <User className="w-5 h-5" />;
      case 'export':
        return <Download className="w-5 h-5" />;
      default:
        return <Activity className="w-5 h-5" />;
    }
  };

  const getIconColor = (type: string) => {
    switch (type) {
      case 'document_upload':
        return 'text-green-400 bg-green-400/20';
      case 'document_delete':
        return 'text-red-400 bg-red-400/20';
      case 'query':
        return 'text-blue-400 bg-blue-400/20';
      case 'compliance_check':
        return 'text-purple-400 bg-purple-400/20';
      case 'login':
        return 'text-indigo-400 bg-indigo-400/20';
      case 'export':
        return 'text-amber-400 bg-amber-400/20';
      default:
        return 'text-gray-400 bg-gray-400/20';
    }
  };

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'success':
        return 'border-l-4 border-green-400 bg-green-400/5';
      case 'warning':
        return 'border-l-4 border-amber-400 bg-amber-400/5';
      case 'error':
        return 'border-l-4 border-red-400 bg-red-400/5';
      default:
        return 'border-l-4 border-blue-400 bg-blue-400/5';
    }
  };

  return (
    <div className="min-h-screen p-6 space-y-8">
      {/* Page Header */}
      <div className="max-w-7xl mx-auto">
        <div className="glass-card rounded-2xl p-8">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-4xl font-bold text-white mb-2">Audit Trail</h1>
              <p className="text-white/70 text-lg">Complete history of system activities and user actions</p>
            </div>
            <div className="flex items-center space-x-4">
              <div className="glass rounded-xl p-4 text-center">
                <Eye className="w-8 h-8 text-blue-400 mx-auto mb-2" />
                <div className="text-2xl font-bold text-white">{auditEvents.length}</div>
                <div className="text-white/70 text-sm">Events Today</div>
              </div>
              <button className="glass px-6 py-3 rounded-xl text-white hover:glow-hover flex items-center space-x-2 font-medium">
                <Download className="w-5 h-5" />
                <span>Export Trail</span>
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Filters */}
      <div className="max-w-7xl mx-auto">
        <div className="glass-card rounded-2xl p-6">
          <div className="flex items-center mb-4">
            <Filter className="w-5 h-5 text-blue-400 mr-2" />
            <h3 className="text-lg font-semibold text-white">Filters</h3>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="space-y-2">
              <label className="text-sm font-medium text-white/80">Event Type</label>
              <select className="w-full glass px-4 py-3 rounded-xl text-white bg-white/10 border border-white/20 focus:glow">
                <option>All Events</option>
                <option>Document Upload</option>
                <option>Queries</option>
                <option>Compliance Checks</option>
                <option>System Events</option>
              </select>
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium text-white/80">User</label>
              <select className="w-full glass px-4 py-3 rounded-xl text-white bg-white/10 border border-white/20 focus:glow">
                <option>All Users</option>
                <option>John Doe</option>
                <option>Jane Smith</option>
                <option>Admin User</option>
                <option>System</option>
              </select>
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium text-white/80">From Date</label>
              <input 
                type="date" 
                className="w-full glass px-4 py-3 rounded-xl text-white bg-white/10 border border-white/20 focus:glow"
              />
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium text-white/80">To Date</label>
              <input 
                type="date" 
                className="w-full glass px-4 py-3 rounded-xl text-white bg-white/10 border border-white/20 focus:glow"
              />
            </div>
          </div>
          <div className="mt-4 flex items-center space-x-3">
            <button className="glass px-4 py-2 rounded-xl text-white hover:glow-hover flex items-center space-x-2">
              <Search className="w-4 h-4" />
              <span>Apply Filters</span>
            </button>
            <button className="px-4 py-2 rounded-xl text-white/70 hover:text-white border border-white/20 hover:glass">
              Clear All
            </button>
          </div>
        </div>
      </div>

      {/* Audit Events */}
      <div className="max-w-7xl mx-auto">
        <div className="glass-card rounded-2xl p-8">
          <div className="flex items-center mb-6">
            <Activity className="w-6 h-6 text-blue-400 mr-3" />
            <h2 className="text-2xl font-bold text-white">Recent Activities</h2>
          </div>
          <div className="space-y-4">
            {auditEvents.map((event) => (
              <div key={event.id} className={`glass rounded-xl p-6 hover:glow-hover ${getSeverityColor(event.severity)}`}>
                <div className="flex items-start space-x-4">
                  <div className={`p-3 rounded-xl glass ${getIconColor(event.type)}`}>
                    {getIcon(event.type)}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-start justify-between">
                      <div className="flex-1">
                        <p className="text-sm font-medium text-white mb-1">{event.action}</p>
                        <div className="flex items-center space-x-4 text-sm">
                          <div className="flex items-center space-x-2">
                            <User className="w-4 h-4 text-white/60" />
                            <span className="text-white/80">{event.user}</span>
                          </div>
                          <div className="flex items-center space-x-2">
                            <Clock className="w-4 h-4 text-white/60" />
                            <span className="text-white/70">{event.timestamp}</span>
                          </div>
                        </div>
                        <p className="text-sm text-white/70 mt-2">{event.details}</p>
                      </div>
                      <div className="flex items-center space-x-2 ml-4">
                        <button className="glass p-2 rounded-lg hover:glow-hover">
                          <Eye className="w-4 h-4 text-white" />
                        </button>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Pagination */}
      <div className="max-w-7xl mx-auto">
        <div className="glass-card rounded-2xl p-6">
          <div className="flex items-center justify-between">
            <p className="text-sm text-white/70">
              Showing <span className="font-medium text-white">1</span> to <span className="font-medium text-white">{auditEvents.length}</span> of{' '}
              <span className="font-medium text-white">97</span> results
            </p>
            <div className="flex space-x-2">
              <button className="px-4 py-2 text-sm glass rounded-xl hover:glow-hover text-white">
                Previous
              </button>
              <button className="px-4 py-2 text-sm glass rounded-xl glow text-white">
                1
              </button>
              <button className="px-4 py-2 text-sm glass rounded-xl hover:glow-hover text-white">
                2
              </button>
              <button className="px-4 py-2 text-sm glass rounded-xl hover:glow-hover text-white">
                3
              </button>
              <button className="px-4 py-2 text-sm glass rounded-xl hover:glow-hover text-white">
                Next
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Summary Stats */}
      <div className="max-w-7xl mx-auto">
        <div className="grid md:grid-cols-4 gap-6">
          <div className="glass-card rounded-2xl p-6 text-center">
            <FileText className="w-8 h-8 text-green-400 mx-auto mb-3" />
            <div className="text-2xl font-bold text-white mb-1">24</div>
            <div className="text-white/70 text-sm">Documents Uploaded</div>
          </div>
          <div className="glass-card rounded-2xl p-6 text-center">
            <MessageSquare className="w-8 h-8 text-blue-400 mx-auto mb-3" />
            <div className="text-2xl font-bold text-white mb-1">156</div>
            <div className="text-white/70 text-sm">Queries Processed</div>
          </div>
          <div className="glass-card rounded-2xl p-6 text-center">
            <Shield className="w-8 h-8 text-purple-400 mx-auto mb-3" />
            <div className="text-2xl font-bold text-white mb-1">12</div>
            <div className="text-white/70 text-sm">Compliance Checks</div>
          </div>
          <div className="glass-card rounded-2xl p-6 text-center">
            <User className="w-8 h-8 text-indigo-400 mx-auto mb-3" />
            <div className="text-2xl font-bold text-white mb-1">8</div>
            <div className="text-white/70 text-sm">Active Users</div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AuditTrail;