/**
 * Tema personalizado para Configuración de Rubros de Nómina
 *
 * Propósito: Mejorar el contraste y accesibilidad del formulario
 * en lugar de depender de colores no existentes en el sistema de temas.
 */

export const configuracionRubrosTheme = {
  // Colores principales con buen contraste
  colors: {
    // Colores de texto con buen contraste
    text: {
      primary: 'text-slate-800 dark:text-slate-100',
      secondary: 'text-slate-600 dark:text-slate-300',
      muted: 'text-slate-500 dark:text-slate-400',
      inverse: 'text-slate-50 dark:text-slate-600',
    },

    // Colores de fondo
    bg: {
      primary: 'bg-slate-100 dark:bg-slate-800',
      secondary: 'bg-slate-50 dark:bg-slate-700',
      muted: 'bg-slate-100/50 dark:bg-slate-800',
      card: 'bg-white dark:bg-slate-900',
      hover: 'bg-slate-50 dark:hover:bg-slate-800',
    },

    // Colores de borde
    border: {
      default: 'border-slate-200 dark:border-slate-700',
      primary: 'border-slate-300 dark:border-slate-600',
      success: 'border-emerald-500 dark:border-emerald-600',
      warning: 'border-amber-500 dark:border-amber-600',
      error: 'border-red-500 dark:border-red-600',
    },

    // Colores de acento (para botones, badges, iconos)
    accent: {
      primary: {
        bg: 'bg-indigo-500 dark:bg-indigo-600',
        text: 'text-indigo-50 dark:text-indigo-200',
        border: 'border-indigo-500 dark:border-indigo-600',
      },
      secondary: {
        bg: 'bg-purple-500 dark:bg-purple-600',
        text: 'text-purple-50 dark:text-purple-200',
        border: 'border-purple-500 dark:border-purple-600',
      },
      success: {
        bg: 'bg-emerald-500 dark:bg-emerald-600',
        text: 'text-emerald-50 dark:text-emerald-200',
        border: 'border-emerald-500 dark:border-emerald-600',
      },
      warning: {
        bg: 'bg-amber-500 dark:bg-amber-600',
        text: 'text-amber-50 dark:text-amber-200',
        border: 'border-amber-500 dark:border-amber-600',
      },
      error: {
        bg: 'bg-red-500 dark:bg-red-600',
        text: 'text-red-50 dark:text-red-200',
        border: 'border-red-500 dark:border-red-600',
      },
    },
  },

  // Clases de utilidad para consistencia
  classes: {
    card: 'bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-xl shadow-sm',
    sectionCard: 'bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl overflow-hidden',

    // Estados de fila (para EICEGrid)
    rowState: {
      default: 'bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700',
      saved: 'bg-emerald-50 dark:bg-emerald-900 border-emerald-200 dark:border-emerald-700',
      changed: 'bg-amber-400 dark:bg-amber-900 border-amber-300 dark:border-amber-700',
      error: 'bg-red-50 dark:bg-red-900 border-red-200 dark:border-red-700',
    },

    // Estados de carga/saving
    loading: {
      bg: 'bg-blue-500 animate-pulse',
      text: 'text-white',
    },

    // Badges de estado
    badge: {
      success: 'bg-emerald-100 dark:bg-emerald-900 border-emerald-200 dark:border-emerald-700 text-emerald-700 dark:text-emerald-300 text-xs',
      warning: 'bg-amber-100 dark:bg-amber-900 border-amber-300 dark:border-amber-700 text-amber-700 dark:text-amber-300 text-xs',
      info: 'bg-blue-100 dark:bg-blue-900 border-blue-200 dark:border-blue-700 text-blue-700 dark:text-blue-300 text-xs',
      error: 'bg-red-100 dark:bg-red-900 border-red-200 dark:border-red-700 text-red-700 dark:text-red-300 text-xs',
      neutral: 'bg-slate-100 dark:bg-slate-800 border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300 text-xs',
    },
  },

  // Espaciado
  spacing: {
    section: 'space-y-6',
    group: 'space-y-4',
    card: 'space-y-3',
    item: 'space-y-2',
    label: 'space-y-1.5',
  },

  // Tamaños
  sizes: {
    xs: 'text-[10px]',
    sm: 'text-[11px]',
    base: 'text-sm',
    lg: 'text-lg',
    xl: 'text-xl',
  },

  // Transiciones
  transitions: {
    default: 'transition-colors duration-200 ease-in-out',
    fast: 'transition-colors duration-150 ease-in-out',
    pulse: 'animate-pulse duration-700',
  },

  // Sombras
  shadows: {
    sm: 'shadow-sm',
    md: 'shadow-md',
    lg: 'shadow-lg',
    xl: 'shadow-xl',
  },
};
