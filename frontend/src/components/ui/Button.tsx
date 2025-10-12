import React from 'react';

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'outline' | 'ghost';
  size?: 'sm' | 'md' | 'lg';
  loading?: boolean;
  icon?: React.ReactNode;
}

const Button: React.FC<ButtonProps> = ({
  variant = 'primary',
  size = 'md',
  loading = false,
  icon,
  children,
  className = '',
  disabled,
  style,
  onMouseEnter,
  onMouseLeave,
  onMouseDown,
  onMouseUp,
  ...props
}) => {
  const getVariantStyles = () => {
    switch (variant) {
      case 'primary':
        return {
          backgroundColor: '#3b82f6',
          color: '#ffffff',
          border: '3px solid #000000',
          boxShadow: '4px 4px 0px 0px #000000'
        };
      case 'secondary':
        return {
          backgroundColor: '#6b7280',
          color: '#ffffff',
          border: '3px solid #000000',
          boxShadow: '4px 4px 0px 0px #000000'
        };
      case 'outline':
        return {
          backgroundColor: '#ffffff',
          color: '#374151',
          border: '3px solid #000000',
          boxShadow: '4px 4px 0px 0px #000000'
        };
      case 'ghost':
        return {
          backgroundColor: 'transparent',
          color: '#6b7280',
          border: '3px solid transparent',
          boxShadow: 'none'
        };
      default:
        return {
          backgroundColor: '#3b82f6',
          color: '#ffffff',
          border: '3px solid #000000',
          boxShadow: '4px 4px 0px 0px #000000'
        };
    }
  };

  const getSizeStyles = () => {
    switch (size) {
      case 'sm':
        return { padding: '6px 12px', fontSize: '0.875rem' };
      case 'md':
        return { padding: '8px 16px', fontSize: '0.875rem' };
      case 'lg':
        return { padding: '12px 24px', fontSize: '1rem' };
      default:
        return { padding: '8px 16px', fontSize: '0.875rem' };
    }
  };

  const baseStyles = {
    display: 'inline-flex',
    alignItems: 'center',
    justifyContent: 'center',
    fontWeight: 'bold',
    textTransform: 'uppercase' as const,
    letterSpacing: '0.05em',
    transition: 'all 0.15s ease-out',
    cursor: disabled || loading ? 'not-allowed' : 'pointer',
    opacity: disabled || loading ? 0.6 : 1,
    fontFamily: 'system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
    ...getVariantStyles(),
    ...getSizeStyles(),
    ...style
  };

  const handleMouseEnter = (e: React.MouseEvent<HTMLButtonElement>) => {
    if (!disabled && !loading && variant !== 'ghost') {
      e.currentTarget.style.boxShadow = '8px 8px 0px 0px #000000';
      e.currentTarget.style.transform = 'translate(1px, 1px)';
    }
    onMouseEnter?.(e);
  };

  const handleMouseLeave = (e: React.MouseEvent<HTMLButtonElement>) => {
    if (!disabled && !loading && variant !== 'ghost') {
      e.currentTarget.style.boxShadow = '4px 4px 0px 0px #000000';
      e.currentTarget.style.transform = 'translate(0px, 0px)';
    }
    onMouseLeave?.(e);
  };

  const handleMouseDown = (e: React.MouseEvent<HTMLButtonElement>) => {
    if (!disabled && !loading && variant !== 'ghost') {
      e.currentTarget.style.transform = 'translate(2px, 2px)';
      e.currentTarget.style.boxShadow = 'none';
    }
    onMouseDown?.(e);
  };

  const handleMouseUp = (e: React.MouseEvent<HTMLButtonElement>) => {
    if (!disabled && !loading && variant !== 'ghost') {
      e.currentTarget.style.transform = 'translate(1px, 1px)';
      e.currentTarget.style.boxShadow = '8px 8px 0px 0px #000000';
    }
    onMouseUp?.(e);
  };

  return (
    <button
      className={className}
      style={baseStyles}
      disabled={disabled || loading}
      onMouseEnter={handleMouseEnter}
      onMouseLeave={handleMouseLeave}
      onMouseDown={handleMouseDown}
      onMouseUp={handleMouseUp}
      {...props}
    >
      {loading && (
        <svg 
          className="animate-spin -ml-1 mr-2 h-4 w-4" 
          fill="none" 
          viewBox="0 0 24 24"
          style={{ color: 'currentColor' }}
        >
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
        </svg>
      )}
      {icon && !loading && <span className="mr-2">{icon}</span>}
      {children}
    </button>
  );
};

export default Button;