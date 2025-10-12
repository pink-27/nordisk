import React from 'react';
import { NavLink } from 'react-router-dom';
import { 
  Home,
  LayoutDashboard, 
  Upload, 
  MessageSquare, 
  FileText,
  BarChart3,
  History,
  TestTube,
  Users,
  Bell,
  Settings,
  HelpCircle,
  ChevronRight,
  User
} from 'lucide-react';

interface NavItem {
  to: string;
  icon: React.ReactNode;
  label: string;
}

const navItems: NavItem[] = [
  {
    to: '/',
    icon: <Home className="w-5 h-5" />,
    label: 'Home'
  },
  {
    to: '/analytics',
    icon: <LayoutDashboard className="w-5 h-5" />,
    label: 'Analytics'
  },
  {
    to: '/upload',
    icon: <Upload className="w-5 h-5" />,
    label: 'Upload'
  },
  {
    to: '/query',
    icon: <MessageSquare className="w-5 h-5" />,
    label: 'Query'
  },
  {
    to: '/audit-trail',
    icon: <Users className="w-5 h-5" />,
    label: 'Audit Trail'
  },
  // {
  //   to: '/integration-test',
  //   icon: <Bell className="w-5 h-5" />,
  //   label: 'Integration Test'
  // },
  // {
  //   to: '/test',
  //   icon: <Settings className="w-5 h-5" />,
  //   label: 'Test Page'
  // },
  {
    to: '/help',
    icon: <HelpCircle className="w-5 h-5" />,
    label: 'Help'
  }
];

const Sidebar: React.FC = () => {
  return (
    <aside className="bg-white w-64 min-h-screen border-r border-gray-200">
      {/* Header */}
      <div className="px-4 py-4 border-b border-gray-200 flex items-center justify-between">
        <h2 className="text-base font-semibold text-black">
          AuditorAI
        </h2>
        <button className="w-8 h-8 border border-black rounded flex items-center justify-center hover:bg-gray-50">
          <ChevronRight className="w-4 h-4" />
        </button>
      </div>

      {/* User Profile */}
      <div className="px-4 py-4 border-b border-gray-200 flex items-center gap-3">
        <div className="w-12 h-12 rounded-full bg-gradient-to-br from-indigo-400 to-purple-400 flex items-center justify-center">
          <User className="w-6 h-6 text-white" />
        </div>
        <div className="flex-1">
          <p className="text-sm font-semibold text-black">Sarah Johnson</p>
          <span className="inline-block mt-1 px-2 py-0.5 bg-black text-white text-xs font-medium rounded">
            Admin
          </span>
        </div>
      </div>
      
      {/* Navigation */}
      <nav className="py-2">
        <ul>
          {navItems.map((item) => (
            <li key={item.to}>
              <NavLink
                to={item.to}
                className={({ isActive }) => `
                  flex items-center gap-3 px-4 py-3
                  text-sm font-medium transition-colors
                  ${isActive 
                    ? 'bg-gray-100 text-black border-l-2 border-black' 
                    : 'text-gray-700 hover:bg-gray-50'
                  }
                `}
              >
                {item.icon}
                <span>{item.label}</span>
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
    </aside>
  );
};

export default Sidebar;