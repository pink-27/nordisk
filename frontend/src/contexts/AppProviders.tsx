import React, { ReactNode } from 'react';
import { AppProvider } from './AppContext';
import { NotificationProvider } from './NotificationContext';

interface AppProvidersProps {
  children: ReactNode;
}

/**
 * Combined provider component that wraps the entire application
 * with all necessary context providers in the correct order.
 */
export const AppProviders: React.FC<AppProvidersProps> = ({ children }) => {
  return (
    <AppProvider>
      <NotificationProvider>
        {children}
      </NotificationProvider>
    </AppProvider>
  );
};