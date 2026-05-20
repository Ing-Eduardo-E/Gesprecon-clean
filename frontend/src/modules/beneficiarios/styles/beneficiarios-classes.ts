/**
 * Sistema de colores para el módulo de Beneficiarios
 * Tema: Naranja/Dorado (diferente al módulo presupuestal que usa amarillo/naranja)
 *
 * El módulo PRESUPUESTAL usa: amber/orange/yellow
 * El módulo NÓMINA usa: blue/indigo/cyan/violet
 * El módulo BENEFICIARIOS usa: orange/amber con variantes por tipo
 */

import type { ClassValue } from 'clsx'
import { cn } from '@/lib/utils'

export const beneficiariosColors = {
  // ── Colores primarios del módulo Beneficiarios
  primary: {
    light: 'text-orange-600',
    dark: 'text-orange-400',
    bgLight: 'bg-orange-600',
    bgDark: 'bg-orange-400',
  },

  secondary: {
    light: 'text-amber-600',
    dark: 'text-amber-400',
    bgLight: 'bg-amber-600',
    bgDark: 'bg-amber-400',
  },

  accent: {
    light: 'text-rose-500',
    dark: 'text-rose-400',
  },

  // ── Tarjetas de métricas por tipo de beneficiario
  empleados: {
    bg: 'bg-blue-50 dark:bg-blue-950/30',
    border: 'border-blue-200 dark:border-blue-800/50',
    text: 'text-blue-600 dark:text-blue-400',
    icon: 'text-blue-500 dark:text-blue-400',
    bgIcon: 'bg-blue-100 dark:bg-blue-900/50',
    hover: 'hover:bg-blue-100/50 dark:hover:bg-blue-950/40',
  },
  contratistas: {
    bg: 'bg-amber-50 dark:bg-amber-950/30',
    border: 'border-amber-200 dark:border-amber-800/50',
    text: 'text-amber-600 dark:text-amber-400',
    icon: 'text-amber-500 dark:text-amber-400',
    bgIcon: 'bg-amber-100 dark:bg-amber-900/50',
    hover: 'hover:bg-amber-100/50 dark:hover:bg-amber-950/40',
  },
  proveedores: {
    bg: 'bg-emerald-50 dark:bg-emerald-950/30',
    border: 'border-emerald-200 dark:border-emerald-800/50',
    text: 'text-emerald-600 dark:text-emerald-400',
    icon: 'text-emerald-500 dark:text-emerald-400',
    bgIcon: 'bg-emerald-100 dark:bg-emerald-900/50',
    hover: 'hover:bg-emerald-100/50 dark:hover:bg-emerald-950/40',
  },
  entidades: {
    bg: 'bg-violet-50 dark:bg-violet-950/30',
    border: 'border-violet-200 dark:border-violet-800/50',
    text: 'text-violet-600 dark:text-violet-400',
    icon: 'text-violet-500 dark:text-violet-400',
    bgIcon: 'bg-violet-100 dark:bg-violet-900/50',
    hover: 'hover:bg-violet-100/50 dark:hover:bg-violet-950/40',
  },
  pensionados: {
    bg: 'bg-rose-50 dark:bg-rose-950/30',
    border: 'border-rose-200 dark:border-rose-800/50',
    text: 'text-rose-600 dark:text-rose-400',
    icon: 'text-rose-500 dark:text-rose-400',
    bgIcon: 'bg-rose-100 dark:bg-rose-900/50',
    hover: 'hover:bg-rose-100/50 dark:hover:bg-rose-950/40',
  },
  otros: {
    bg: 'bg-slate-50 dark:bg-slate-950/30',
    border: 'border-slate-200 dark:border-slate-800/50',
    text: 'text-slate-600 dark:text-slate-400',
    icon: 'text-slate-500 dark:text-slate-400',
    bgIcon: 'bg-slate-100 dark:bg-slate-900/50',
    hover: 'hover:bg-slate-100/50 dark:hover:bg-slate-950/40',
  },

  // ── Acciones rápidas (cards con border-left)
  acciones: {
    crear: 'border-l-orange-500 hover:bg-orange-50/50 dark:hover:bg-orange-950/30',
    importar: 'border-l-amber-500 hover:bg-amber-50/50 dark:hover:bg-amber-950/30',
    exportar: 'border-l-emerald-500 hover:bg-emerald-50/50 dark:hover:bg-emerald-950/30',
    buscar: 'border-l-blue-500 hover:bg-blue-50/50 dark:hover:bg-blue-950/30',
  },

  // ── Estados de beneficiario
  estados: {
    activo: 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400',
    inactivo: 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300',
    bloqueado: 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400',
    pendiente: 'bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-400',
  },

  // ── Colores para gráficos (Recharts/Chart.js)
  charts: {
    empleados: '#2563EB',     // blue-600
    contratistas: '#F59E0B',  // amber-500
    proveedores: '#10B981',   // emerald-500
    entidades: '#8B5CF6',    // violet-500
    pensionados: '#F43F5E',   // rose-500
    otros: '#64748B',         // slate-500
    crecimiento: '#EA580C',   // orange-600
  },

  // ── Colores dark mode para gráficos
  chartsDark: {
    empleados: '#60A5FA',     // blue-400
    contratistas: '#FBBF24',  // amber-400
    proveedores: '#34D399',   // emerald-400
    entidades: '#A78BFA',     // violet-400
    pensionados: '#FB7185',   // rose-400
    otros: '#94A3B8',         // slate-400
    crecimiento: '#FB923C',   // orange-400
  },

  // ── Backgrounds específicos módulo
  backgrounds: {
    card: 'bg-slate-50 dark:bg-slate-900/50',
    section: 'bg-slate-100 dark:bg-slate-800/30',
    hero: 'bg-gradient-to-br from-orange-50 to-amber-50 dark:from-slate-900 dark:to-slate-800',
  },

  // ── Sidebar
  sidebar: {
    bg: 'bg-white dark:bg-slate-900',
    border: 'border-slate-200 dark:border-slate-700',
    hover: 'hover:bg-orange-50 dark:hover:bg-orange-950/30',
    active: 'bg-orange-100 dark:bg-orange-900/50 text-orange-600 dark:text-orange-400',
    inactive: 'text-slate-600 dark:text-slate-400',
  },

  // ── Header del módulo
  header: {
    bg: 'bg-gradient-to-r from-orange-600 to-amber-600 dark:from-orange-700 dark:to-amber-700',
    text: 'text-white',
  },
} as const

/**
 * Función para obtener el color de gráfico según el tema
 */
export function getBeneficiariosChartColor(
  key: keyof typeof beneficiariosColors.charts,
  isDark: boolean = false
): string {
  if (isDark) {
    return beneficiariosColors.chartsDark[key] || beneficiariosColors.charts[key]
  }
  return beneficiariosColors.charts[key]
}

/**
 * Función para obtener clases de tarjeta de métrica por tipo de beneficiario
 */
export function getBeneficiarioMetricCardClasses(
  tipo: 'empleados' | 'contratistas' | 'proveedores' | 'entidades' | 'pensionados' | 'otros'
) {
  const metric = beneficiariosColors[tipo] || beneficiariosColors.empleados
  return {
    card: `${metric.bg} ${metric.border} border`,
    icon: metric.icon,
    bgIcon: metric.bgIcon,
    text: metric.text,
    hover: metric.hover,
  }
}

/**
 * Función para obtener clases de estado de beneficiario
 */
export function getBeneficiarioEstadoClasses(estado: string): string {
  const estadoLower = estado.toLowerCase()
  const estados = beneficiariosColors.estados

  switch (estadoLower) {
    case 'activo':
      return estados.activo
    case 'inactivo':
      return estados.inactivo
    case 'bloqueado':
      return estados.bloqueado
    case 'pendiente':
      return estados.pendiente
    default:
      return estados.inactivo
  }
}

/**
 * Función utilitaria para combinar clases con tema de beneficiarios
 */
export function withBeneficiariosTheme(...classes: ClassValue[]): string {
  return cn(...classes)
}

/**
 * Función para obtener colores por tipo de beneficiario (empleados, contratistas, etc.)
 */
export function getTipoBeneficiarioColors(tipo: string) {
  const tipoLower = tipo.toLowerCase()

  const tiposMap: Record<string, keyof typeof beneficiariosColors.charts> = {
    'empleado': 'empleados',
    'empleados': 'empleados',
    'aprendiz': 'empleados',           // Aprendiz → misma familia laboral
    'contratista': 'contratistas',
    'contratistas': 'contratistas',
    'consorcio_union_temporal': 'contratistas',  // Consorcio → familia contratistas
    'esal': 'contratistas',            // ESAL → familia contratistas
    'interventor': 'contratistas',     // Interventor → familia contratistas
    'proveedor': 'proveedores',
    'proveedores': 'proveedores',
    'persona_natural_independiente': 'proveedores',
    'entidad': 'entidades',
    'entidades': 'entidades',
    'entidad publica': 'entidades',
    'entidad_publica': 'entidades',
    'entidad_seguridad_social': 'entidades',
    'entidad_financiera': 'otros',
    'pensionado': 'pensionados',
    'pensionados': 'pensionados',
    'tercero': 'otros',
    'beneficiario_transferencia': 'otros',
  }

  const chartKey = (tiposMap[tipoLower] || 'otros') as
    'empleados' | 'contratistas' | 'proveedores' | 'entidades' | 'pensionados' | 'otros'
  return {
    light: beneficiariosColors.charts[chartKey],
    dark: beneficiariosColors.chartsDark[chartKey],
    classes: getBeneficiarioMetricCardClasses(chartKey),
  }
}

export default beneficiariosColors
