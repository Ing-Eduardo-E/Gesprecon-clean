// Sistema de colores unificado para GESPRECON
// Basado en la paleta de colores del branding y formularios de autenticación

export const colors = {
  // Colores principales del branding
  primary: {
    50: '#eff6ff',
    100: '#dbeafe', 
    200: '#bfdbfe',
    300: '#93c5fd',
    400: '#60a5fa', // text-blue-400 usado en branding
    500: '#3b82f6',
    600: '#2563eb', // bg-blue-600 usado en botones
    700: '#1d4ed8', // bg-blue-700 usado en hover
    800: '#1e40af',
    900: '#1e3a8a',
    950: '#172554'
  },
  
  // Colores neutros (slate) para texto y fondos
  neutral: {
    50: '#f8fafc',  // bg-slate-50 - fondos suaves
    100: '#f1f5f9',
    200: '#e2e8f0', // border-slate-200 - bordes
    300: '#cbd5e1', // text-slate-300 - texto del branding
    400: '#94a3b8', // text-slate-400 - iconos y texto secundario
    500: '#64748b', // text-slate-500 - texto terciario
    600: '#475569', // text-slate-600 - texto secundario
    700: '#334155', // text-slate-700 - etiquetas
    800: '#1e293b', // bg-slate-800 - fondo del panel, text-slate-800 - títulos
    900: '#0f172a',
    950: '#020617'
  },
  
  // Colores de apoyo para características del sistema
  accent: {
    // Verde para características de cumplimiento y éxito
    green: {
      50: '#f0fdf4',
      100: '#dcfce7', // bg-green-100 - fondos de éxito
      400: '#4ade80', // text-green-400 - iconos de éxito
      500: '#22c55e',
      600: '#16a34a', // text-green-600 - iconos de éxito
      700: '#15803d'
    },
    
    // Púrpura para características de usuarios
    purple: {
      400: '#a855f7', // text-purple-400 - iconos de usuarios
      500: '#8b5cf6', // bg-purple-500/20 - fondos de características
    },
    
    // Índigo para variaciones decorativas
    indigo: {
      400: '#818cf8' // bg-indigo-400/20 - elementos decorativos
    },
    
    // Rojo para errores y alertas
    red: {
      50: '#fef2f2',   // bg-red-50 - fondos de error
      200: '#fecaca', // border-red-200 - bordes de error
      600: '#dc2626', // text-red-600 - iconos de error
      700: '#b91c1c'  // text-red-700 - texto de error
    }
  }
} as const

// Mapeo para clases de Tailwind CSS
export const themeColors = {
  // Colores principales
  'primary': colors.primary[600],
  'primary-foreground': '#ffffff',
  'primary-hover': colors.primary[700],
  
  // Colores de fondo
  'background': '#ffffff',
  'background-secondary': colors.neutral[50],
  'background-muted': colors.neutral[100],
  
  // Colores de superficie (cards, panels)
  'surface': '#ffffff',
  'surface-elevated': '#ffffff',
  
  // Colores de texto
  'text-primary': colors.neutral[800],
  'text-secondary': colors.neutral[600], 
  'text-muted': colors.neutral[500],
  'text-disabled': colors.neutral[400],
  'text-inverse': '#ffffff',
  
  // Colores de bordes
  'border': colors.neutral[200],
  'border-hover': colors.primary[500],
  'border-focus': colors.primary[600],
  
  // Estados
  'success': colors.accent.green[600],
  'success-bg': colors.accent.green[100],
  'warning': '#f59e0b',
  'warning-bg': '#fef3c7',
  'error': colors.accent.red[600],
  'error-bg': colors.accent.red[50],
  'info': colors.primary[600],
  'info-bg': colors.primary[100],
  
  // Branding específico
  'brand-dark': colors.neutral[800],
  'brand-accent': colors.primary[400],
  'brand-text': colors.neutral[300],
  'brand-muted': colors.neutral[400]
} as const

// Utilidades para usar los colores en componentes
export const getColorClass = {
  // Backgrounds
  primary: 'bg-blue-600 hover:bg-blue-700',
  secondary: 'bg-slate-100 hover:bg-slate-200',
  success: 'bg-green-600 hover:bg-green-700',
  error: 'bg-red-600 hover:bg-red-700',
  
  // Text colors
  textPrimary: 'text-slate-800',
  textSecondary: 'text-slate-600',
  textMuted: 'text-slate-500',
  textDisabled: 'text-slate-400',
  textInverse: 'text-white',
  textBrand: 'text-blue-400',
  
  // Borders
  border: 'border-slate-200',
  borderHover: 'border-blue-500',
  borderFocus: 'focus:border-blue-500 focus:ring-blue-500',
  
  // Form elements
  input: 'border-slate-200 focus:border-blue-500 focus:ring-blue-500',
  inputError: 'border-red-300 focus:border-red-500 focus:ring-red-500',
  
  // Interactive states
  linkPrimary: 'text-blue-600 hover:text-blue-700',
  linkSecondary: 'text-slate-600 hover:text-slate-800',
  
  // Backgrounds for different contexts
  brandPanel: 'bg-slate-800',
  surfaceCard: 'bg-white',
  surfaceMuted: 'bg-slate-50',
  
  // Icon colors
  iconPrimary: 'text-slate-400',
  iconBrand: 'text-blue-600',
  iconSuccess: 'text-green-600',
  iconError: 'text-red-600'
} as const

// Función helper para combinar clases de colores
export const combineColorClasses = (...classes: string[]): string => {
  return classes.filter(Boolean).join(' ')
}

// Presets de estilo para componentes comunes
export const componentStyles = {
  // Botones
  button: {
    primary: 'bg-blue-600 hover:bg-blue-700 text-white',
    secondary: 'bg-slate-100 hover:bg-slate-200 text-slate-800',
    ghost: 'bg-transparent hover:bg-slate-100 text-slate-600',
    danger: 'bg-red-600 hover:bg-red-700 text-white'
  },
  
  // Inputs
  input: {
    default: 'border-slate-200 focus:border-blue-500 focus:ring-blue-500',
    error: 'border-red-300 focus:border-red-500 focus:ring-red-500'
  },
  
  // Cards
  card: {
    default: 'bg-white border-slate-200',
    elevated: 'bg-white shadow-xl border-0'
  },
  
  // Alerts
  alert: {
    success: 'bg-green-50 border-green-200 text-green-700',
    error: 'bg-red-50 border-red-200 text-red-700',
    warning: 'bg-yellow-50 border-yellow-200 text-yellow-700',
    info: 'bg-blue-50 border-blue-200 text-blue-700'
  }
} as const

export type ColorKey = keyof typeof colors
export type ThemeColorKey = keyof typeof themeColors
export type ComponentStyleKey = keyof typeof componentStyles