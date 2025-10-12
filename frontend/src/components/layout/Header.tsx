import React from 'react';
import { NavLink } from 'react-router-dom';
import { 
  Bell, 
  User, 
  Settings, 
  Home,
  Upload, 
  MessageSquare, 
  BarChart3,
  History,
  Shield
} from 'lucide-react';

const Header: React.FC = () => {
  const navItems = [
    { to: '/', icon: <Home className="w-4 h-4" />, label: 'Home' },
    { to: '/analytics', icon: <BarChart3 className="w-4 h-4" />, label: 'Analytics' },
    { to: '/upload', icon: <Upload className="w-4 h-4" />, label: 'Upload' },
    { to: '/query', icon: <MessageSquare className="w-4 h-4" />, label: 'Query' },
    { to: '/compliance', icon: <Shield className="w-4 h-4" />, label: 'Compliance' },
    { to: '/audit-trail', icon: <History className="w-4 h-4" />, label: 'Audit Trail' },
  ];

  return (
    <header className="glass-nav fixed top-0 left-0 right-0 z-50">
      <div className="max-w-7xl mx-auto px-6 py-4">
        <div className="flex items-center justify-between">
          {/* Logo and Title */}
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 glass rounded-xl flex items-center justify-center glow">
              <span className="text-base font-bold text-white">AC</span>
            </div>
            <div>
              <h1 className="text-lg font-semibold text-white">
                AuditCore
              </h1>
              <p className="text-xs text-white/70">
                AI-Powered Compliance
              </p>
            </div>
          </div>

          {/* Navigation */}
          <nav className="hidden md:flex items-center space-x-1">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) => `
                  flex items-center space-x-2 px-4 py-2 rounded-xl text-sm font-medium
                  transition-all duration-300
                  ${isActive 
                    ? 'glass text-white glow' 
                    : 'text-white/80 hover:text-white hover:glass'
                  }
                `}
              >
                {item.icon}
                <span>{item.label}</span>
              </NavLink>
            ))}
          </nav>

          {/* Action Buttons */}
          <div className="flex items-center space-x-3">
            {/* Status Indicator */}
            <div className="flex items-center space-x-2 px-3 py-1.5 glass rounded-full">
              <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse"></div>
              <span className="text-xs font-medium text-white">
                Online
              </span>
            </div>

            {/* Notifications */}
            <button className="p-2 glass rounded-xl hover:glow-hover text-white">
              <Bell className="w-5 h-5" />
            </button>

            {/* Settings */}
            <button className="p-2 glass rounded-xl hover:glow-hover text-white">
              <Settings className="w-5 h-5" />
            </button>

            {/* User Profile */}
            <button className="flex items-center space-x-2 px-3 py-2 glass rounded-xl hover:glow-hover text-white">
              <User className="w-5 h-5" />
              <span className="text-sm font-medium hidden sm:block">
                Admin
              </span>
            </button>
          </div>
        </div>
      </div>
    </header>
  );
};

export default Header;