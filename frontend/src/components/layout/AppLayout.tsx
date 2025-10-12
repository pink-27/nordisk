import React from 'react';
import { Outlet } from 'react-router-dom';
import Header from './Header';

interface AppLayoutProps {
  children?: React.ReactNode;
}

const AppLayout: React.FC<AppLayoutProps> = ({ children }) => {
  return (
    <div className="min-h-screen gradient-bg">
      <Header />
      <main className="pt-20">
        {children || <Outlet />}
      </main>
    </div>
  );
};

export default AppLayout;