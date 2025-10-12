import React, { createContext, useContext, useReducer, ReactNode, useEffect } from 'react';
import { Notification } from '../types';

// Notification state
interface NotificationState {
  notifications: Notification[];
}

// Notification actions
type NotificationAction =
  | { type: 'ADD_NOTIFICATION'; payload: Notification }
  | { type: 'REMOVE_NOTIFICATION'; payload: string }
  | { type: 'CLEAR_ALL_NOTIFICATIONS' };

// Initial state
const initialState: NotificationState = {
  notifications: [],
};

// Reducer
function notificationReducer(state: NotificationState, action: NotificationAction): NotificationState {
  switch (action.type) {
    case 'ADD_NOTIFICATION':
      return {
        ...state,
        notifications: [...state.notifications, action.payload],
      };

    case 'REMOVE_NOTIFICATION':
      return {
        ...state,
        notifications: state.notifications.filter(n => n.id !== action.payload),
      };

    case 'CLEAR_ALL_NOTIFICATIONS':
      return {
        ...state,
        notifications: [],
      };

    default:
      return state;
  }
}

// Context type
interface NotificationContextType {
  notifications: Notification[];
  addNotification: (notification: Omit<Notification, 'id' | 'timestamp'>) => void;
  removeNotification: (id: string) => void;
  clearAllNotifications: () => void;
  showSuccess: (title: string, message: string, autoClose?: boolean) => void;
  showError: (title: string, message: string, autoClose?: boolean) => void;
  showWarning: (title: string, message: string, autoClose?: boolean) => void;
  showInfo: (title: string, message: string, autoClose?: boolean) => void;
}

// Create context
const NotificationContext = createContext<NotificationContextType | undefined>(undefined);

// Provider component
interface NotificationProviderProps {
  children: ReactNode;
}

export const NotificationProvider: React.FC<NotificationProviderProps> = ({ children }) => {
  const [state, dispatch] = useReducer(notificationReducer, initialState);

  // Auto-remove notifications after 5 seconds if autoClose is true
  useEffect(() => {
    const timers: Record<string, NodeJS.Timeout> = {};

    state.notifications.forEach((notification) => {
      if (notification.autoClose && !timers[notification.id]) {
        timers[notification.id] = setTimeout(() => {
          dispatch({ type: 'REMOVE_NOTIFICATION', payload: notification.id });
          delete timers[notification.id];
        }, 5000);
      }
    });

    return () => {
      Object.values(timers).forEach(clearTimeout);
    };
  }, [state.notifications]);

  const addNotification = (notification: Omit<Notification, 'id' | 'timestamp'>) => {
    const newNotification: Notification = {
      ...notification,
      id: Date.now().toString() + Math.random().toString(36).substr(2, 9),
      timestamp: new Date().toISOString(),
    };
    dispatch({ type: 'ADD_NOTIFICATION', payload: newNotification });
  };

  const removeNotification = (id: string) => {
    dispatch({ type: 'REMOVE_NOTIFICATION', payload: id });
  };

  const clearAllNotifications = () => {
    dispatch({ type: 'CLEAR_ALL_NOTIFICATIONS' });
  };

  // Convenience methods for different notification types
  const showSuccess = (title: string, message: string, autoClose: boolean = true) => {
    addNotification({ type: 'success', title, message, autoClose });
  };

  const showError = (title: string, message: string, autoClose: boolean = false) => {
    addNotification({ type: 'error', title, message, autoClose });
  };

  const showWarning = (title: string, message: string, autoClose: boolean = true) => {
    addNotification({ type: 'warning', title, message, autoClose });
  };

  const showInfo = (title: string, message: string, autoClose: boolean = true) => {
    addNotification({ type: 'info', title, message, autoClose });
  };

  const value: NotificationContextType = {
    notifications: state.notifications,
    addNotification,
    removeNotification,
    clearAllNotifications,
    showSuccess,
    showError,
    showWarning,
    showInfo,
  };

  return (
    <NotificationContext.Provider value={value}>
      {children}
    </NotificationContext.Provider>
  );
};

// Custom hook to use notifications
export const useNotifications = () => {
  const context = useContext(NotificationContext);
  if (context === undefined) {
    throw new Error('useNotifications must be used within a NotificationProvider');
  }
  return context;
};