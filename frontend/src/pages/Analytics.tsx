import React from 'react';
import { 
  TrendingUp, 
  BarChart3, 
  PieChart, 
  Activity, 
  Download,
  Calendar,
  Users,
  FileText,
  MessageSquare,
  Clock,
  Target
} from 'lucide-react';

const Analytics: React.FC = () => {
  const [timePeriod, setTimePeriod] = React.useState('Week');

  const metrics = [
    {
      title: 'Query Volume',
      value: '1,234',
      change: '+18.7%',
      trend: 'up',
      icon: <MessageSquare className="w-6 h-6" />,
      color: 'from-blue-400 to-indigo-500'
    },
    {
      title: 'Avg Confidence',
      value: '87%',
      change: '+12.4%',
      trend: 'up',
      icon: <Target className="w-6 h-6" />,
      color: 'from-green-400 to-emerald-500'
    },
    {
      title: 'Documents',
      value: '456',
      change: '+5.8%',
      trend: 'up',
      icon: <FileText className="w-6 h-6" />,
      color: 'from-purple-400 to-pink-500'
    },
    {
      title: 'Active Sessions',
      value: '23',
      change: '-2.1%',
      trend: 'down',
      icon: <Activity className="w-6 h-6" />,
      color: 'from-amber-400 to-orange-500'
    }
  ];

  const queryBreakdown = [
    { category: 'Compliance Queries', value: 6794, percentage: 75, color: 'from-blue-400 to-blue-600' },
    { category: 'Risk Assessment', value: 1443, percentage: 25, color: 'from-purple-400 to-purple-600' },
    { category: 'Document Analysis', value: 255, percentage: 15, color: 'from-green-400 to-green-600' }
  ];

  const topDocuments = [
    { rank: 1, name: 'Financial Report Q3', count: 42, trend: 'up' },
    { rank: 2, name: 'Compliance Audit 2024', count: 35, trend: 'up' },
    { rank: 3, name: 'Risk Assessment Doc', count: 28, trend: 'down' },
    { rank: 4, name: 'Policy Manual v2', count: 22, trend: 'up' }
  ];

  return (
    <div className="min-h-screen p-6 space-y-8">
      {/* Page Header */}
      <div className="max-w-7xl mx-auto">
        <div className="glass-card rounded-2xl p-8">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-4xl font-bold text-white mb-2">Analytics Dashboard</h1>
              <p className="text-white/70 text-lg">Comprehensive insights into your audit system performance</p>
            </div>
            <div className="flex items-center space-x-4">
              <button className="glass px-6 py-3 rounded-xl text-white hover:glow-hover flex items-center space-x-2">
                <Download className="w-5 h-5" />
                <span>Export Data</span>
              </button>
              <div className="glass rounded-xl p-3">
                <BarChart3 className="w-8 h-8 text-white" />
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Time Period Selector */}
      <div className="max-w-7xl mx-auto">
        <div className="flex items-center space-x-4">
          <Calendar className="w-5 h-5 text-white" />
          <div className="flex space-x-2">
            {['Day', 'Week', 'Month', 'Year'].map((period) => (
              <button
                key={period}
                onClick={() => setTimePeriod(period)}
                className={`px-4 py-2 rounded-xl font-medium transition-all ${
                  timePeriod === period
                    ? 'glass text-white glow'
                    : 'text-white/70 hover:text-white hover:glass'
                }`}
              >
                {period}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Metrics Cards */}
      <div className="max-w-7xl mx-auto">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {metrics.map((metric, index) => (
            <div key={index} className="glass-card rounded-2xl p-6 hover:glow-hover group">
              <div className="flex items-center justify-between mb-4">
                <div className={`p-3 rounded-xl bg-gradient-to-r ${metric.color} text-white`}>
                  {metric.icon}
                </div>
                <div className={`text-sm font-medium ${
                  metric.trend === 'up' ? 'text-green-400' : 'text-red-400'
                }`}>
                  {metric.change}
                </div>
              </div>
              <div className="text-3xl font-bold text-white mb-2">{metric.value}</div>
              <div className="text-white/70 text-sm">{metric.title}</div>
            </div>
          ))}
        </div>
      </div>

      {/* Charts Section */}
      <div className="max-w-7xl mx-auto">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Query Breakdown */}
          <div className="glass-card rounded-2xl p-8">
            <div className="flex items-center justify-between mb-8">
              <div>
                <h2 className="text-2xl font-bold text-white mb-2">Query Breakdown</h2>
                <p className="text-white/70">Distribution by category</p>
              </div>
              <div className="glass px-4 py-2 rounded-xl text-white text-sm">
                This {timePeriod}
              </div>
            </div>
            
            <div className="space-y-6">
              {queryBreakdown.map((item, index) => (
                <div key={index}>
                  <div className="flex items-center justify-between mb-3">
                    <span className="text-white font-medium">{item.category}</span>
                    <span className="glass px-3 py-1 rounded-full text-white text-sm">
                      {item.value.toLocaleString()}
                    </span>
                  </div>
                  <div className="glass rounded-full h-3 overflow-hidden">
                    <div 
                      className={`h-full bg-gradient-to-r ${item.color} transition-all duration-1000 ease-out`}
                      style={{ width: `${item.percentage}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Top Documents */}
          <div className="glass-card rounded-2xl p-8">
            <div className="flex items-center justify-between mb-8">
              <h2 className="text-2xl font-bold text-white">Top Documents</h2>
              <FileText className="w-6 h-6 text-white/70" />
            </div>
            
            <div className="space-y-4">
              {topDocuments.map((item) => (
                <div key={item.rank} className="glass rounded-xl p-4 hover:glow-hover">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-4">
                      <div className="w-10 h-10 glass rounded-xl flex items-center justify-center text-white font-bold">
                        {item.rank}
                      </div>
                      <div>
                        <div className="text-white font-medium">{item.name}</div>
                        <div className="text-white/70 text-sm">{item.count} queries</div>
                      </div>
                    </div>
                    <div className={`flex items-center space-x-1 ${
                      item.trend === 'up' ? 'text-green-400' : 'text-red-400'
                    }`}>
                      <TrendingUp className={`w-4 h-4 ${item.trend === 'down' ? 'rotate-180' : ''}`} />
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Additional Insights */}
      <div className="max-w-7xl mx-auto">
        <div className="grid md:grid-cols-3 gap-6">
          <div className="glass-card rounded-2xl p-6 text-center">
            <Clock className="w-12 h-12 text-blue-400 mx-auto mb-4" />
            <h3 className="text-xl font-bold text-white mb-2">Avg Response Time</h3>
            <div className="text-3xl font-bold text-white mb-2">1.2s</div>
            <p className="text-white/70 text-sm">15% faster than last week</p>
          </div>
          
          <div className="glass-card rounded-2xl p-6 text-center">
            <Users className="w-12 h-12 text-green-400 mx-auto mb-4" />
            <h3 className="text-xl font-bold text-white mb-2">Active Users</h3>
            <div className="text-3xl font-bold text-white mb-2">89</div>
            <p className="text-white/70 text-sm">12 new users this week</p>
          </div>
          
          <div className="glass-card rounded-2xl p-6 text-center">
            <Target className="w-12 h-12 text-purple-400 mx-auto mb-4" />
            <h3 className="text-xl font-bold text-white mb-2">Success Rate</h3>
            <div className="text-3xl font-bold text-white mb-2">94.5%</div>
            <p className="text-white/70 text-sm">Queries resolved successfully</p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Analytics;