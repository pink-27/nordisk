// Utility functions for consistent styling across components

export const colors = {
  primary: {
    50: '#fffbeb',
    100: '#fef3c7',
    200: '#fde68a',
    300: '#fcd34d',
    400: '#fbbf24',
    500: '#f59e0b',
    600: '#d97706',
    700: '#b45309',
    800: '#92400e',
    900: '#78350f',
  },
  secondary: {
    50: '#fafafa',
    100: '#f4f4f5',
    200: '#e4e4e7',
    300: '#d4d4d8',
    400: '#a1a1aa',
    500: '#71717a',
    600: '#52525b',
    700: '#3f3f46',
    800: '#27272a',
    900: '#18181b',
  },
  accent: {
    yellow: '#fbbf24',
    orange: '#f97316',
    red: '#ef4444',
    green: '#22c55e',
    blue: '#3b82f6',
    purple: '#a855f7',
    pink: '#ec4899',
  },
  brutal: {
    black: '#000000',
    white: '#ffffff',
    yellow: '#fbbf24',
    shadow: '#000000',
  }
};

export const fonts = {
  sans: 'system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
  mono: 'ui-monospace, SFMono-Regular, "SF Mono", Monaco, Consolas, "Liberation Mono", "Courier New", monospace',
  display: 'system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
};

export const shadows = {
  brutal: '4px 4px 0px 0px #000000',
  brutalSm: '2px 2px 0px 0px #000000',
  brutalLg: '8px 8px 0px 0px #000000',
  brutalXl: '12px 12px 0px 0px #000000',
  brutal2xl: '16px 16px 0px 0px #000000',
  brutalYellow: '4px 4px 0px 0px #fbbf24',
  brutalYellowLg: '8px 8px 0px 0px #fbbf24',
};

export const borders = {
  brutal: '3px solid #000000',
  brutal2: '2px solid #000000',
  brutal4: '4px solid #000000',
  brutal5: '5px solid #000000',
};

// Common style objects
export const styles = {
  // Container styles
  containerBrutal: {
    border: borders.brutal,
    backgroundColor: colors.brutal.white,
    boxShadow: shadows.brutalLg,
    padding: '32px',
  },

  // Card styles
  cardBrutal: {
    border: borders.brutal,
    backgroundColor: colors.brutal.white,
    boxShadow: shadows.brutal,
    padding: '24px',
  },

  cardBrutalYellow: {
    border: borders.brutal,
    backgroundColor: colors.primary[100],
    boxShadow: shadows.brutal,
    padding: '24px',
  },

  cardBrutalAccent: {
    border: borders.brutal,
    backgroundColor: colors.primary[400],
    boxShadow: shadows.brutal,
    padding: '24px',
  },

  // Button styles
  btnBrutal: {
    fontWeight: 'bold',
    textTransform: 'uppercase' as const,
    letterSpacing: '0.05em',
    border: borders.brutal,
    backgroundColor: colors.brutal.white,
    color: colors.brutal.black,
    padding: '12px 24px',
    boxShadow: shadows.brutal,
    transition: 'all 0.15s ease-out',
    cursor: 'pointer',
    fontFamily: fonts.sans,
  },

  btnPrimary: {
    fontWeight: 'bold',
    textTransform: 'uppercase' as const,
    letterSpacing: '0.05em',
    border: borders.brutal,
    backgroundColor: colors.primary[400],
    color: colors.brutal.black,
    padding: '12px 24px',
    boxShadow: shadows.brutal,
    transition: 'all 0.15s ease-out',
    cursor: 'pointer',
    fontFamily: fonts.sans,
  },

  btnSecondary: {
    fontWeight: 'bold',
    textTransform: 'uppercase' as const,
    letterSpacing: '0.05em',
    border: borders.brutal,
    backgroundColor: colors.secondary[200],
    color: colors.brutal.black,
    padding: '12px 24px',
    boxShadow: shadows.brutal,
    transition: 'all 0.15s ease-out',
    cursor: 'pointer',
    fontFamily: fonts.sans,
  },

  // Input styles
  inputBrutal: {
    border: borders.brutal,
    backgroundColor: colors.brutal.white,
    padding: '12px 16px',
    fontFamily: fonts.mono,
    fontSize: '18px',
    boxShadow: shadows.brutal,
    transition: 'all 0.15s ease-out',
  },

  // Alert styles
  alertSuccess: {
    border: borders.brutal,
    backgroundColor: colors.accent.green,
    color: colors.brutal.white,
    padding: '16px',
    fontWeight: 'bold',
    textTransform: 'uppercase' as const,
    letterSpacing: '0.05em',
    fontFamily: fonts.mono,
  },

  alertError: {
    border: borders.brutal,
    backgroundColor: colors.accent.red,
    color: colors.brutal.white,
    padding: '16px',
    fontWeight: 'bold',
    textTransform: 'uppercase' as const,
    letterSpacing: '0.05em',
    fontFamily: fonts.mono,
  },

  alertWarning: {
    border: borders.brutal,
    backgroundColor: colors.primary[400],
    color: colors.brutal.black,
    padding: '16px',
    fontWeight: 'bold',
    textTransform: 'uppercase' as const,
    letterSpacing: '0.05em',
    fontFamily: fonts.mono,
  },

  // Badge styles
  badgeBrutal: {
    display: 'inline-block',
    border: borders.brutal2,
    backgroundColor: colors.primary[400],
    padding: '4px 12px',
    fontWeight: 'bold',
    textTransform: 'uppercase' as const,
    letterSpacing: '0.05em',
    fontSize: '12px',
    fontFamily: fonts.mono,
  },

  badgeSuccess: {
    display: 'inline-block',
    border: borders.brutal2,
    backgroundColor: colors.accent.green,
    color: colors.brutal.white,
    padding: '4px 12px',
    fontWeight: 'bold',
    textTransform: 'uppercase' as const,
    letterSpacing: '0.05em',
    fontSize: '12px',
    fontFamily: fonts.mono,
  },

  badgeError: {
    display: 'inline-block',
    border: borders.brutal2,
    backgroundColor: colors.accent.red,
    color: colors.brutal.white,
    padding: '4px 12px',
    fontWeight: 'bold',
    textTransform: 'uppercase' as const,
    letterSpacing: '0.05em',
    fontSize: '12px',
    fontFamily: fonts.mono,
  },

  // Typography styles
  heading1: {
    fontSize: '2.5rem',
    fontFamily: fonts.display,
    fontWeight: '900',
    color: colors.brutal.black,
    textTransform: 'uppercase' as const,
    letterSpacing: '0.025em',
  },

  heading2: {
    fontSize: '2rem',
    fontFamily: fonts.display,
    fontWeight: 'bold',
    color: colors.brutal.black,
    textTransform: 'uppercase' as const,
    letterSpacing: '0.025em',
  },

  heading3: {
    fontSize: '1.5rem',
    fontFamily: fonts.display,
    fontWeight: 'bold',
    color: colors.brutal.black,
    textTransform: 'uppercase' as const,
    letterSpacing: '0.025em',
  },

  bodyMono: {
    fontFamily: fonts.mono,
    color: colors.brutal.black,
  },

  labelBrutal: {
    fontWeight: 'bold',
    textTransform: 'uppercase' as const,
    letterSpacing: '0.05em',
    fontSize: '14px',
    fontFamily: fonts.mono,
    color: colors.brutal.black,
  },
};

// Hover effect handlers
export const createHoverHandlers = (baseStyle: React.CSSProperties, hoverStyle?: Partial<React.CSSProperties>) => ({
  onMouseEnter: (e: React.MouseEvent<HTMLElement>) => {
    Object.assign(e.currentTarget.style, {
      boxShadow: shadows.brutalLg,
      transform: 'translate(1px, 1px)',
      ...hoverStyle,
    });
  },
  onMouseLeave: (e: React.MouseEvent<HTMLElement>) => {
    Object.assign(e.currentTarget.style, {
      boxShadow: baseStyle.boxShadow || shadows.brutal,
      transform: 'translate(0px, 0px)',
    });
  },
  onMouseDown: (e: React.MouseEvent<HTMLElement>) => {
    Object.assign(e.currentTarget.style, {
      transform: 'translate(2px, 2px)',
      boxShadow: 'none',
    });
  },
  onMouseUp: (e: React.MouseEvent<HTMLElement>) => {
    Object.assign(e.currentTarget.style, {
      transform: 'translate(1px, 1px)',
      boxShadow: shadows.brutalLg,
    });
  },
});