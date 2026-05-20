/**
 * Sistema de colores para el módulo de Configuración
 *
 * Tema: Esmeralda / Teal — sistema, confianza institucional, precisión
 *
 * El módulo PRESUPUESTAL usa:  amber / orange / yellow
 * El módulo NÓMINA usa:        blue / indigo / cyan
 * El módulo CONFIGURACIÓN usa: emerald / teal / green
 */

export const configuracionColors = {
  // Colores primarios del módulo Configuración
  primary: {
    light: 'text-emerald-600',
    dark: 'text-emerald-400',
    bgLight: 'bg-emerald-600',
    bgDark: 'bg-emerald-500',
    gradient: 'bg-gradient-to-br from-emerald-600 to-teal-600',
  },
  secondary: {
    light: 'text-teal-600',
    dark: 'text-teal-400',
    bgLight: 'bg-teal-600',
    bgDark: 'bg-teal-500',
  },
  accent: {
    light: 'text-green-500',
    dark: 'text-green-400',
  },

  // Tarjetas de métricas / secciones
  entidad: {
    bg: 'bg-emerald-50 dark:bg-emerald-950/30',
    border: 'border-emerald-200 dark:border-emerald-800/50',
    text: 'text-emerald-700 dark:text-emerald-300',
    icon: 'text-emerald-600 dark:text-emerald-400',
    bgIcon: 'bg-emerald-100 dark:bg-emerald-900/50',
  },
  responsables: {
    bg: 'bg-teal-50 dark:bg-teal-950/30',
    border: 'border-teal-200 dark:border-teal-800/50',
    text: 'text-teal-700 dark:text-teal-300',
    icon: 'text-teal-600 dark:text-teal-400',
    bgIcon: 'bg-teal-100 dark:bg-teal-900/50',
  },
  centrosCostos: {
    bg: 'bg-green-50 dark:bg-green-950/30',
    border: 'border-green-200 dark:border-green-800/50',
    text: 'text-green-700 dark:text-green-300',
    icon: 'text-green-600 dark:text-green-400',
    bgIcon: 'bg-green-100 dark:bg-green-900/50',
  },
  sistema: {
    bg: 'bg-slate-50 dark:bg-slate-950/30',
    border: 'border-slate-200 dark:border-slate-700',
    text: 'text-slate-700 dark:text-slate-300',
    icon: 'text-slate-600 dark:text-slate-400',
    bgIcon: 'bg-slate-100 dark:bg-slate-800',
  },

  // Cards de acción (con border-left destacado)
  acciones: {
    entidad:     'border-l-emerald-500 hover:bg-emerald-50/50 dark:hover:bg-emerald-950/30',
    responsables:'border-l-teal-500 hover:bg-teal-50/50 dark:hover:bg-teal-950/30',
    centros:     'border-l-green-500 hover:bg-green-50/50 dark:hover:bg-green-950/30',
    sistema:     'border-l-slate-400 hover:bg-slate-50/50 dark:hover:bg-slate-800/30',
  },

  // Sidebar
  sidebar: {
    bg:       'bg-white dark:bg-slate-900',
    border:   'border-slate-200 dark:border-slate-700',
    hover:    'hover:bg-emerald-50 dark:hover:bg-emerald-950/30',
    active:   'bg-emerald-100 dark:bg-emerald-900/40 text-emerald-700 dark:text-emerald-300',
    inactive: 'text-slate-600 dark:text-slate-400',
    activeIcon:'text-emerald-600 dark:text-emerald-400',
  },

  // Header
  header: {
    bg:   'bg-white dark:bg-slate-900',
    border:'border-slate-200 dark:border-slate-700',
  },

  // Gradiente de icono de módulo
  moduleIcon: 'bg-gradient-to-br from-emerald-600 to-teal-600',

  // Estados de configuración
  estados: {
    completo:   'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-400',
    pendiente:  'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400',
    info:       'bg-teal-100 text-teal-700 dark:bg-teal-900/30 dark:text-teal-400',
    activo:     'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400',
  },

  // Backgrounds de sección
  backgrounds: {
    card:    'bg-slate-50 dark:bg-slate-900/50',
    section: 'bg-slate-100 dark:bg-slate-800/30',
  },
} as const;

export type ConfiguracionColorKey = keyof typeof configuracionColors;
