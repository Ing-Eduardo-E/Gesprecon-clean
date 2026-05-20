/**
 * theme.ts
 * Sistema GESPRECON - Tema y estilos
 * 
 * Configuración centralizada de estilos y componentes de UI
 */

import { type ClassValue, clsx } from "clsx"
import { twMerge } from "tailwind-merge"

/**
 * Combina clases CSS de Tailwind de forma inteligente
 */
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

// ============================================================================
// GESPRECON THEME - Colores y estilos del sistema
// ============================================================================

export const gespreconTheme = {
  // Colores primarios
  colors: {
    primary: {
      50: '#eff6ff',
      100: '#dbeafe',
      200: '#bfdbfe',
      300: '#93c5fd',
      400: '#60a5fa',
      500: '#3b82f6',
      600: '#2563eb',
      700: '#1d4ed8',
      800: '#1e40af',
      900: '#1e3a8a',
    },
    secondary: {
      50: '#f8fafc',
      100: '#f1f5f9',
      200: '#e2e8f0',
      300: '#cbd5e1',
      400: '#94a3b8',
      500: '#64748b',
      600: '#475569',
      700: '#334155',
      800: '#1e293b',
      900: '#0f172a',
    },
    accent: {
      50: '#fdf4ff',
      100: '#fae8ff',
      200: '#f5d0fe',
      300: '#f0abfc',
      400: '#e879f9',
      500: '#d946ef',
      600: '#c026d3',
      700: '#a21caf',
      800: '#86198f',
      900: '#701a75',
    },
    success: '#22c55e',
    warning: '#f59e0b',
    error: '#ef4444',
    info: '#3b82f6',
  },
  
  // Espaciados
  spacing: {
    xs: '0.25rem',
    sm: '0.5rem',
    md: '1rem',
    lg: '1.5rem',
    xl: '2rem',
    '2xl': '3rem',
  },
  
  // Border radius
  borderRadius: {
    sm: '0.25rem',
    md: '0.375rem',
    lg: '0.5rem',
    xl: '0.75rem',
    '2xl': '1rem',
    full: '9999px',
  },
  
  // Sombras
  shadows: {
    sm: '0 1px 2px 0 rgb(0 0 0 / 0.05)',
    md: '0 4px 6px -1px rgb(0 0 0 / 0.1)',
    lg: '0 10px 15px -3px rgb(0 0 0 / 0.1)',
    xl: '0 20px 25px -5px rgb(0 0 0 / 0.1)',
  },

  // Tipografía (clases de utilidad usadas en componentes)
  text: {
    title: 'text-slate-900 dark:text-white',
    description: 'text-slate-600 dark:text-slate-300',
    muted: 'text-slate-500 dark:text-slate-400',
    label: 'text-slate-700 dark:text-slate-300',
    brand: 'text-gesprecon-primary-600 dark:text-gesprecon-primary-400',
    subtitle: 'text-slate-700 dark:text-slate-300',
    link: 'text-gesprecon-primary-600 hover:text-gesprecon-primary-700 underline-offset-4 hover:underline',
    error: 'text-red-600 dark:text-red-400',
  },

  // Tarjetas (API de compatibilidad)
  card: {
    elevated: 'bg-white dark:bg-slate-800 rounded-xl shadow-md border border-slate-200 dark:border-slate-700',
    gradient: 'bg-gradient-to-r from-slate-50 to-blue-50 dark:from-slate-800 dark:to-slate-700',
  },

  // Botones (API de compatibilidad)
  button: {
    primary: 'bg-gesprecon-primary-600 hover:bg-gesprecon-primary-700 text-white',
  },

  // Iconos (API de compatibilidad)
  icon: {
    small: 'h-3 w-3',
    medium: 'h-4 w-4',
    large: 'h-8 w-8',
    brand: 'text-gesprecon-primary-600',
    primary: 'text-gesprecon-primary-600',
    success: 'text-green-600',
    error: 'text-red-600',
  },

  // Layout
  layout: {
    cardContent: 'p-4 space-y-4',
  },

  // Form components
  form: {
    label: 'text-sm font-medium text-slate-700 dark:text-slate-300',
    input: 'w-full px-3 py-2 text-sm border border-slate-300 rounded-md focus:ring-2 focus:ring-gesprecon-primary-500 focus:border-gesprecon-primary-500',
    inputWithIcon: 'w-full pl-10 pr-3 py-2 text-sm border border-slate-300 rounded-md focus:ring-2 focus:ring-gesprecon-primary-500 focus:border-gesprecon-primary-500',
  },

  // Alert components
  alert: {
    error: 'border-red-200 bg-red-50 text-red-900 dark:border-red-800 dark:bg-red-950 dark:text-red-200',
  },

  // Loading states
  loading: {
    spinner: 'animate-spin rounded-full border-2 border-current border-t-transparent',
  },
}

// ============================================================================
// STATUS CLASSES - Clases para estados
// ============================================================================

export function getStatusClasses(status: string): string {
  const statusMap: Record<string, string> = {
    // Estados generales
    activo: 'bg-green-100 text-green-800 border-green-200',
    inactivo: 'bg-gray-100 text-gray-800 border-gray-200',
    pendiente: 'bg-yellow-100 text-yellow-800 border-yellow-200',
    aprobado: 'bg-green-100 text-green-800 border-green-200',
    rechazado: 'bg-red-100 text-red-800 border-red-200',
    anulado: 'bg-red-100 text-red-800 border-red-200',
    
    // Estados presupuestales
    vigente: 'bg-blue-100 text-blue-800 border-blue-200',
    ejecutado: 'bg-purple-100 text-purple-800 border-purple-200',
    comprometido: 'bg-orange-100 text-orange-800 border-orange-200',
    disponible: 'bg-emerald-100 text-emerald-800 border-emerald-200',
    
    // Estados de vigencia
    abierta: 'bg-green-100 text-green-800 border-green-200',
    cerrada: 'bg-gray-100 text-gray-800 border-gray-200',
    futura: 'bg-blue-100 text-blue-800 border-blue-200',
    
    // Default
    default: 'bg-slate-100 text-slate-800 border-slate-200',
  }
  
  return statusMap[status.toLowerCase()] || statusMap.default
}

// ============================================================================
// FILTER COMPONENTS - Estilos para filtros
// ============================================================================

export const filterComponents = {
  container: {
    base: 'bg-white dark:bg-slate-800 rounded-lg border border-slate-200 dark:border-slate-700 p-4 mb-6',
  },
  header: {
    container: 'flex items-center justify-between mb-4',
    title: 'text-sm font-medium text-slate-700 dark:text-slate-300',
  },
  clearButton: {
    base: 'text-xs text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200',
    icon: 'w-3 h-3 mr-1',
  },
  grid: {
    base: 'grid gap-4',
    cols2: 'grid-cols-1 md:grid-cols-2',
    cols3: 'grid-cols-1 md:grid-cols-2 lg:grid-cols-3',
    cols4: 'grid-cols-1 md:grid-cols-2 lg:grid-cols-4',
    cols5: 'grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5',
  },
  searchInput: {
    container: 'relative',
    icon: 'absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400',
    input: 'pl-10',
  },
  select: {
    trigger: 'w-full',
    content: 'max-h-60',
    item: 'cursor-pointer',
  },
  activeFilters: {
    container: 'flex flex-wrap gap-2 mt-4',
    badge: 'inline-flex items-center gap-1 px-2 py-1 text-xs font-medium rounded-md bg-gesprecon-primary-100 text-gesprecon-primary-800 dark:bg-gesprecon-primary-900 dark:text-gesprecon-primary-200',
    removeIcon: 'h-3 w-3 hover:text-gesprecon-primary-900',
  },
  counter: {
    badge: 'inline-flex items-center px-2 py-1 text-xs font-semibold rounded-full bg-gesprecon-primary-100 text-gesprecon-primary-800',
    label: 'ml-1 text-xs text-slate-600',
  },
}

// ============================================================================
// FORM COMPONENTS - Estilos para formularios
// ============================================================================

export const formComponents = {
  container: {
    base: 'space-y-6',
    card: 'bg-white dark:bg-slate-800 rounded-lg border border-slate-200 dark:border-slate-700 p-6',
  },
  section: {
    base: 'space-y-4',
    title: 'text-lg font-semibold text-slate-900 dark:text-white',
    description: 'text-sm text-slate-500 dark:text-slate-400',
  },
  field: {
    container: 'space-y-2',
    label: 'text-sm font-medium text-slate-700 dark:text-slate-300',
    input: 'w-full',
    error: 'text-sm text-red-600 dark:text-red-400',
    hint: 'text-xs text-slate-500 dark:text-slate-400',
  },
  grid: {
    cols2: 'grid grid-cols-1 md:grid-cols-2 gap-4',
    cols3: 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4',
  },
  actions: {
    container: 'flex items-center justify-end gap-3 pt-4 border-t border-slate-200 dark:border-slate-700',
    primaryButton: 'bg-gesprecon-primary-600 hover:bg-gesprecon-primary-700 text-white',
    secondaryButton: 'bg-slate-100 hover:bg-slate-200 text-slate-700 dark:bg-slate-700 dark:hover:bg-slate-600 dark:text-slate-200',
  },

  // -------------------------------------------------------------------------
  // API usada por los módulos (compatibilidad)
  // -------------------------------------------------------------------------
  form: {
    container: 'space-y-6',
    section: {
      container: 'space-y-4',
      title: 'text-lg font-semibold text-slate-900 dark:text-white',
      highlighted: 'rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50/50 dark:bg-slate-900/30 p-4 space-y-4',
      highlightedTitle: 'text-sm font-semibold text-slate-900 dark:text-white',
    },
    field: {
      container: 'space-y-2',
    },
    fieldGroup: {
      row: 'grid grid-cols-1 md:grid-cols-2 gap-4',
    },
  },
  dialog: {
    content: 'max-h-[90vh] overflow-y-auto',
    contentMedium: 'max-h-[90vh] overflow-y-auto sm:max-w-[600px]',
    title: 'text-lg font-semibold text-slate-900 dark:text-white',
    description: 'text-sm text-slate-500 dark:text-slate-400',
    footer: 'flex items-center justify-end gap-3 pt-4 border-t border-slate-200 dark:border-slate-700',
  },
  alert: {
    container: 'mb-4',
    error: 'mb-4',
  },
  help: {
    text: 'text-xs text-slate-500 dark:text-slate-400',
    error: 'text-xs text-red-600 dark:text-red-400',
  },
  label: {
    default: 'text-sm font-medium text-slate-700 dark:text-slate-300',
    required: 'text-sm font-medium text-slate-700 dark:text-slate-300',
    optional: 'text-sm font-medium text-slate-700 dark:text-slate-300',
    requiredMark: 'text-red-600 dark:text-red-400',
    optionalMark: 'text-slate-500 dark:text-slate-400',
  },
  input: {
    default: 'w-full',
    error: 'w-full border-red-500 focus-visible:ring-red-500',
    disabled: 'w-full opacity-60 cursor-not-allowed',
  },
  select: {
    trigger: 'w-full',
    triggerError: 'w-full border-red-500 focus-visible:ring-red-500',
    content: 'max-h-60',
    item: 'cursor-pointer',
  },
  checkbox: {
    grid: 'grid grid-cols-1 sm:grid-cols-2 gap-3',
  },
}

// ============================================================================
// DASHBOARD COMPONENTS - Estilos para dashboard
// ============================================================================

export const dashboardComponents = {
  container: {
    base: 'min-h-screen bg-slate-50 dark:bg-slate-900',
    content: 'p-6',
  },
  header: {
    base: 'bg-white dark:bg-slate-800 border-b border-slate-200 dark:border-slate-700 px-6 py-4',
    title: 'text-2xl font-bold text-slate-900 dark:text-white',
    subtitle: 'text-sm text-slate-500 dark:text-slate-400',
  },
  card: {
    base: 'bg-white dark:bg-slate-800 rounded-lg border border-slate-200 dark:border-slate-700',
    header: 'px-6 py-4 border-b border-slate-200 dark:border-slate-700',
    content: 'p-6',
    title: 'text-lg font-semibold text-slate-900 dark:text-white',
  },
  stats: {
    container: 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6',
    card: 'bg-white dark:bg-slate-800 rounded-lg border border-slate-200 dark:border-slate-700 p-6',
    icon: 'w-12 h-12 rounded-full flex items-center justify-center',
    value: 'text-2xl font-bold text-slate-900 dark:text-white',
    label: 'text-sm text-slate-500 dark:text-slate-400',
  },
  table: {
    container: 'overflow-x-auto',
    base: 'w-full',
    header: 'bg-slate-50 dark:bg-slate-700/50',
    headerCell: 'px-4 py-3 text-left text-xs font-medium text-slate-500 dark:text-slate-400 uppercase tracking-wider',
    headerCellCenter: 'px-4 py-3 text-center text-xs font-medium text-slate-500 dark:text-slate-400 uppercase tracking-wider',
    headerCellRight: 'px-4 py-3 text-right text-xs font-medium text-slate-500 dark:text-slate-400 uppercase tracking-wider',
    row: 'border-b border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700/30',
    cell: 'px-4 py-3 text-sm text-slate-700 dark:text-slate-300',
    cellCenter: 'px-4 py-3 text-sm text-center text-slate-700 dark:text-slate-300',
    cellRight: 'px-4 py-3 text-sm text-right text-slate-700 dark:text-slate-300',
    text: {
      primary: 'font-medium text-slate-900 dark:text-white',
      secondary: 'text-xs text-slate-500 dark:text-slate-400',
      muted: 'text-xs text-slate-500 dark:text-slate-400',
    },
    statusBadge: {
      active: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-200',
      inactive: 'bg-slate-100 text-slate-800 dark:bg-slate-900/30 dark:text-slate-200',
      pending: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-200',
      default: 'bg-slate-100 text-slate-800 dark:bg-slate-900/30 dark:text-slate-200',
    },
    typeBadge: {
      publica: 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-200',
      eice: 'bg-purple-100 text-purple-800 dark:bg-purple-900/30 dark:text-purple-200',
    },
    actionButton: {
      edit: 'text-slate-600 hover:text-slate-900 dark:text-slate-300 dark:hover:text-white',
      activate: 'text-green-600 hover:text-green-800 dark:text-green-300 dark:hover:text-green-200',
      deactivate: 'text-red-600 hover:text-red-800 dark:text-red-300 dark:hover:text-red-200',
    },
  },
}

// ============================================================================
// TABLE COMPONENTS - Estilos para tablas
// ============================================================================

export const tableComponents = {
  container: 'bg-white dark:bg-slate-800 rounded-lg border border-slate-200 dark:border-slate-700 overflow-hidden',
  wrapper: 'overflow-x-auto',
  table: 'w-full',
  thead: 'bg-slate-50 dark:bg-slate-700/50',
  th: 'px-4 py-3 text-left text-xs font-medium text-slate-500 dark:text-slate-400 uppercase tracking-wider',
  tbody: 'divide-y divide-slate-200 dark:divide-slate-700',
  tr: 'hover:bg-slate-50 dark:hover:bg-slate-700/30 transition-colors',
  td: 'px-4 py-3 text-sm text-slate-700 dark:text-slate-300',
  empty: 'px-4 py-8 text-center text-slate-500 dark:text-slate-400',
  pagination: {
    container: 'flex items-center justify-between px-4 py-3 border-t border-slate-200 dark:border-slate-700',
    info: 'text-sm text-slate-500 dark:text-slate-400',
    buttons: 'flex items-center gap-2',
  },
}
