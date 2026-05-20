/**
 * Sistema de colores para el módulo de Centros de Costos
 * Tema: Esmeralda/Teal (coherente con el módulo Configuración)
 *
 * ADM  → slate  (administrativo)
 * ACU  → blue   (acueducto)
 * ALC  → emerald (alcantarillado)
 * ASE  → orange  (aseo)
 */

export const centrosCostosColors = {
  // Identidad del módulo
  primary: {
    gradient: 'bg-gradient-to-br from-emerald-500 to-teal-600',
    gradientHover: 'hover:from-emerald-600 hover:to-teal-700',
    text: 'text-emerald-600 dark:text-emerald-400',
    bg: 'bg-emerald-600',
    bgLight: 'bg-emerald-50 dark:bg-emerald-950/40',
    border: 'border-emerald-200 dark:border-emerald-800',
  },

  // Layout
  layout: {
    page: 'bg-background text-foreground',
    header: 'bg-background/95 backdrop-blur-sm border-b border-border',
    main: 'bg-background',
    card: 'bg-card border border-border shadow-sm',
    cardHover: 'hover:bg-accent/40 dark:hover:bg-slate-800/50',
    section: 'bg-muted/40 dark:bg-slate-800/30',
    divider: 'divide-border',
  },

  // KPI cards
  kpi: {
    activos: {
      bg: 'bg-emerald-50 dark:bg-emerald-950/30',
      border: 'border-emerald-200 dark:border-emerald-800/50',
      icon: 'text-emerald-600 dark:text-emerald-400',
      iconBg: 'bg-emerald-100 dark:bg-emerald-900/50',
    },
    porcentaje: {
      bg: 'bg-teal-50 dark:bg-teal-950/30',
      border: 'border-teal-200 dark:border-teal-800/50',
      icon: 'text-teal-600 dark:text-teal-400',
      iconBg: 'bg-teal-100 dark:bg-teal-900/50',
    },
    vigencia: {
      bg: 'bg-slate-50 dark:bg-slate-800/40',
      border: 'border-slate-200 dark:border-slate-700/50',
      icon: 'text-slate-500 dark:text-slate-400',
      iconBg: 'bg-slate-100 dark:bg-slate-800',
    },
  },

  // Centros individuales
  centro: {
    ADM: {
      iconBg: 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300',
      bar: 'bg-slate-500',
      badge: 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300',
      cardBorder: 'border-slate-200 dark:border-slate-700',
      accentBg: 'bg-slate-50 dark:bg-slate-800/60',
    },
    ACU: {
      iconBg: 'bg-blue-50 dark:bg-blue-950/50 text-blue-600 dark:text-blue-400',
      bar: 'bg-blue-500',
      badge: 'bg-blue-50 dark:bg-blue-950/50 text-blue-600 dark:text-blue-400',
      cardBorder: 'border-blue-200 dark:border-blue-800/60',
      accentBg: 'bg-blue-50/60 dark:bg-blue-950/30',
    },
    ALC: {
      iconBg: 'bg-emerald-50 dark:bg-emerald-950/50 text-emerald-600 dark:text-emerald-400',
      bar: 'bg-emerald-500',
      badge: 'bg-emerald-50 dark:bg-emerald-950/50 text-emerald-600 dark:text-emerald-400',
      cardBorder: 'border-emerald-200 dark:border-emerald-800/60',
      accentBg: 'bg-emerald-50/60 dark:bg-emerald-950/30',
    },
    ASE: {
      iconBg: 'bg-orange-50 dark:bg-orange-950/50 text-orange-600 dark:text-orange-400',
      bar: 'bg-orange-500',
      badge: 'bg-orange-50 dark:bg-orange-950/50 text-orange-600 dark:text-orange-400',
      cardBorder: 'border-orange-200 dark:border-orange-800/60',
      accentBg: 'bg-orange-50/60 dark:bg-orange-950/30',
    },
  },

  // Estados de distribución
  estado: {
    valido: {
      text: 'text-emerald-700 dark:text-emerald-400',
      bg: 'bg-emerald-50 dark:bg-emerald-950/40',
      border: 'border-emerald-200 dark:border-emerald-800',
      footerBg: 'bg-emerald-50 dark:bg-emerald-950/30',
      footerBorder: 'border-emerald-100 dark:border-emerald-900/40',
    },
    invalido: {
      text: 'text-amber-700 dark:text-amber-400',
      bg: 'bg-amber-50 dark:bg-amber-950/40',
      border: 'border-amber-200 dark:border-amber-800',
      footerBg: 'bg-amber-50 dark:bg-amber-950/30',
      footerBorder: 'border-amber-100 dark:border-amber-900/40',
    },
  },
} as const

export default centrosCostosColors
