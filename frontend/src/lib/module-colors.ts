/**
 * Module Theme Colors
 * Sistema de colores centralizado para dashboards de módulos
 * Soporta temas claro/oscuro/automático
 */

export interface ModuleColorScheme {
  icon: { light: string; dark: string }
  iconBg: { light: string; dark: string }
  text: { light: string; dark: string }
  border: { light: string; dark: string }
  cardBg: { light: string; dark: string }
  badge: { light: string; dark: string }
  gradient: string
}

export const moduleColors = {
  presupuestal: {
    icon: { light: 'text-blue-600', dark: 'text-blue-400' },
    iconBg: { light: 'bg-blue-100', dark: 'bg-blue-900/40' },
    text: { light: 'text-blue-700', dark: 'text-blue-300' },
    border: { light: 'border-blue-200', dark: 'border-blue-700/50' },
    cardBg: { light: 'bg-blue-50', dark: 'bg-blue-900/30' },
    badge: { light: 'bg-blue-50 text-blue-600 border-blue-200', dark: 'bg-blue-900/30 text-blue-400 border-blue-700/50' },
    gradient: 'from-blue-500 to-indigo-600'
  },
  nomina: {
    // Paleta única: Copper/Bronze + Teal (diferencia de otros módulos)
    icon: { light: 'text-[#B87333]', dark: 'text-[#E8C89E]' },      // Copper
    iconBg: { light: 'bg-[#FDF8F5]', dark: 'bg-[#3D3029]' },
    text: { light: 'text-[#3D2B22]', dark: 'text-[#F5EDE7]' },
    border: { light: 'border-[#D4C4B8]', dark: 'border-[#4A3A32]' },
    cardBg: { light: 'bg-[#FAF5F2]', dark: 'bg-[#26201C]' },
    badge: { light: 'bg-[#FDF8F5] text-[#B87333] border-[#D4C4B8]', dark: 'bg-[#3D3029] text-[#E8C89E] border-[#4A3A32]' },
    gradient: 'from-[#B87333] to-[#D97706]'  // Copper to Bronze
  },
  contabilidad: {
    icon: { light: 'text-purple-600', dark: 'text-purple-400' },
    iconBg: { light: 'bg-purple-100', dark: 'bg-purple-900/40' },
    text: { light: 'text-purple-700', dark: 'text-purple-300' },
    border: { light: 'border-purple-200', dark: 'border-purple-700/50' },
    cardBg: { light: 'bg-purple-50', dark: 'bg-purple-900/30' },
    badge: { light: 'bg-purple-50 text-purple-600 border-purple-200', dark: 'bg-purple-900/30 text-purple-400 border-purple-700/50' },
    gradient: 'from-purple-500 to-indigo-600'
  },
  contratacion: {
    icon: { light: 'text-teal-600', dark: 'text-teal-400' },
    iconBg: { light: 'bg-teal-100', dark: 'bg-teal-900/40' },
    text: { light: 'text-teal-700', dark: 'text-teal-300' },
    border: { light: 'border-teal-200', dark: 'border-teal-700/50' },
    cardBg: { light: 'bg-teal-50', dark: 'bg-teal-900/30' },
    badge: { light: 'bg-teal-50 text-teal-600 border-teal-200', dark: 'bg-teal-900/30 text-teal-400 border-teal-700/50' },
    gradient: 'from-teal-500 to-cyan-600'
  },
  comercial: {
    icon: { light: 'text-pink-600', dark: 'text-pink-400' },
    iconBg: { light: 'bg-pink-100', dark: 'bg-pink-900/40' },
    text: { light: 'text-pink-700', dark: 'text-pink-300' },
    border: { light: 'border-pink-200', dark: 'border-pink-700/50' },
    cardBg: { light: 'bg-pink-50', dark: 'bg-pink-900/30' },
    badge: { light: 'bg-pink-50 text-pink-600 border-pink-200', dark: 'bg-pink-900/30 text-pink-400 border-pink-700/50' },
    gradient: 'from-pink-500 to-rose-600'
  },
  reportes: {
    icon: { light: 'text-emerald-600', dark: 'text-emerald-400' },
    iconBg: { light: 'bg-emerald-100', dark: 'bg-emerald-900/40' },
    text: { light: 'text-emerald-700', dark: 'text-emerald-300' },
    border: { light: 'border-emerald-200', dark: 'border-emerald-700/50' },
    cardBg: { light: 'bg-emerald-50', dark: 'bg-emerald-900/30' },
    badge: { light: 'bg-emerald-50 text-emerald-600 border-emerald-200', dark: 'bg-emerald-900/30 text-emerald-400 border-emerald-700/50' },
    gradient: 'from-emerald-500 to-teal-600'
  },
  beneficiarios: {
    icon: { light: 'text-orange-600', dark: 'text-orange-400' },
    iconBg: { light: 'bg-orange-100', dark: 'bg-orange-900/40' },
    text: { light: 'text-orange-700', dark: 'text-orange-300' },
    border: { light: 'border-orange-200', dark: 'border-orange-700/50' },
    cardBg: { light: 'bg-orange-50', dark: 'bg-orange-900/30' },
    badge: { light: 'bg-orange-50 text-orange-600 border-orange-200', dark: 'bg-orange-900/30 text-orange-400 border-orange-700/50' },
    gradient: 'from-orange-500 to-amber-600'
  }
} as const

export const metricColors = {
  success: {
    icon: { light: 'text-green-600', dark: 'text-green-400' },
    iconBg: { light: 'bg-green-100', dark: 'bg-green-900/40' },
    badge: { light: 'bg-green-50 text-green-600 border-green-200', dark: 'bg-green-900/30 text-green-400 border-green-700/50' }
  },
  warning: {
    icon: { light: 'text-amber-600', dark: 'text-amber-400' },
    iconBg: { light: 'bg-amber-100', dark: 'bg-amber-900/40' },
    badge: { light: 'bg-amber-50 text-amber-600 border-amber-200', dark: 'bg-amber-900/30 text-amber-400 border-amber-700/50' }
  },
  danger: {
    icon: { light: 'text-red-600', dark: 'text-red-400' },
    iconBg: { light: 'bg-red-100', dark: 'bg-red-900/40' },
    badge: { light: 'bg-red-50 text-red-600 border-red-200', dark: 'bg-red-900/30 text-red-400 border-red-700/50' }
  },
  info: {
    icon: { light: 'text-blue-600', dark: 'text-blue-400' },
    iconBg: { light: 'bg-blue-100', dark: 'bg-blue-900/40' },
    badge: { light: 'bg-blue-50 text-blue-600 border-blue-200', dark: 'bg-blue-900/30 text-blue-400 border-blue-700/50' }
  }
} as const

export const workflowColors = {
  rubros: {
    icon: { light: 'text-blue-600', dark: 'text-blue-400' },
    iconBg: { light: 'bg-blue-100', dark: 'bg-blue-900/40' },
    text: { light: 'text-blue-700', dark: 'text-blue-300' },
    cardBg: { light: 'bg-blue-50', dark: 'bg-blue-900/30' },
    gradient: 'from-blue-500 to-blue-600'
  },
  aprobar: {
    icon: { light: 'text-emerald-600', dark: 'text-emerald-400' },
    iconBg: { light: 'bg-emerald-100', dark: 'bg-emerald-900/40' },
    text: { light: 'text-emerald-700', dark: 'text-emerald-300' },
    cardBg: { light: 'bg-emerald-50', dark: 'bg-emerald-900/30' },
    gradient: 'from-emerald-500 to-emerald-600'
  },
  cdp: {
    icon: { light: 'text-violet-600', dark: 'text-violet-400' },
    iconBg: { light: 'bg-violet-100', dark: 'bg-violet-900/40' },
    text: { light: 'text-violet-700', dark: 'text-violet-300' },
    cardBg: { light: 'bg-violet-50', dark: 'bg-violet-900/30' },
    gradient: 'from-violet-500 to-violet-600'
  },
  rp: {
    icon: { light: 'text-amber-600', dark: 'text-amber-400' },
    iconBg: { light: 'bg-amber-100', dark: 'bg-amber-900/40' },
    text: { light: 'text-amber-700', dark: 'text-amber-300' },
    cardBg: { light: 'bg-amber-50', dark: 'bg-amber-900/30' },
    gradient: 'from-amber-500 to-amber-600'
  },
  op: {
    icon: { light: 'text-rose-600', dark: 'text-rose-400' },
    iconBg: { light: 'bg-rose-100', dark: 'bg-rose-900/40' },
    text: { light: 'text-rose-700', dark: 'text-rose-300' },
    cardBg: { light: 'bg-rose-50', dark: 'bg-rose-900/30' },
    gradient: 'from-rose-500 to-rose-600'
  },
  pago: {
    icon: { light: 'text-teal-600', dark: 'text-teal-400' },
    iconBg: { light: 'bg-teal-100', dark: 'bg-teal-900/40' },
    text: { light: 'text-teal-700', dark: 'text-teal-300' },
    cardBg: { light: 'bg-teal-50', dark: 'bg-teal-900/30' },
    gradient: 'from-teal-500 to-teal-600'
  },
  reserva: {
    icon: { light: 'text-orange-600', dark: 'text-orange-400' },
    iconBg: { light: 'bg-orange-100', dark: 'bg-orange-900/40' },
    text: { light: 'text-orange-700', dark: 'text-orange-300' },
    cardBg: { light: 'bg-orange-50', dark: 'bg-orange-900/30' },
    gradient: 'from-orange-500 to-orange-600'
  }
} as const

/**
 * Colores por tipo de beneficiario
 * Cada tipo de beneficiario tiene su propia paleta de colores
 * para diferenciación visual en el dashboard
 */
export const beneficiarioTypeColors = {
  empleados: {
    icon: { light: 'text-blue-600', dark: 'text-blue-400' },
    iconBg: { light: 'bg-blue-100', dark: 'bg-blue-900/40' },
    text: { light: 'text-blue-700', dark: 'text-blue-300' },
    border: { light: 'border-blue-200', dark: 'border-blue-700/50' },
    cardBg: { light: 'bg-blue-50', dark: 'bg-blue-900/30' },
    badge: { light: 'bg-blue-50 text-blue-600 border-blue-200', dark: 'bg-blue-900/30 text-blue-400 border-blue-700/50' },
    gradient: 'from-blue-500 to-blue-600'
  },
  contratistas: {
    icon: { light: 'text-amber-600', dark: 'text-amber-400' },
    iconBg: { light: 'bg-amber-100', dark: 'bg-amber-900/40' },
    text: { light: 'text-amber-700', dark: 'text-amber-300' },
    border: { light: 'border-amber-200', dark: 'border-amber-700/50' },
    cardBg: { light: 'bg-amber-50', dark: 'bg-amber-900/30' },
    badge: { light: 'bg-amber-50 text-amber-600 border-amber-200', dark: 'bg-amber-900/30 text-amber-400 border-amber-700/50' },
    gradient: 'from-amber-500 to-amber-600'
  },
  proveedores: {
    icon: { light: 'text-emerald-600', dark: 'text-emerald-400' },
    iconBg: { light: 'bg-emerald-100', dark: 'bg-emerald-900/40' },
    text: { light: 'text-emerald-700', dark: 'text-emerald-300' },
    border: { light: 'border-emerald-200', dark: 'border-emerald-700/50' },
    cardBg: { light: 'bg-emerald-50', dark: 'bg-emerald-900/30' },
    badge: { light: 'bg-emerald-50 text-emerald-600 border-emerald-200', dark: 'bg-emerald-900/30 text-emerald-400 border-emerald-700/50' },
    gradient: 'from-emerald-500 to-emerald-600'
  },
  entidades: {
    icon: { light: 'text-violet-600', dark: 'text-violet-400' },
    iconBg: { light: 'bg-violet-100', dark: 'bg-violet-900/40' },
    text: { light: 'text-violet-700', dark: 'text-violet-300' },
    border: { light: 'border-violet-200', dark: 'border-violet-700/50' },
    cardBg: { light: 'bg-violet-50', dark: 'bg-violet-900/30' },
    badge: { light: 'bg-violet-50 text-violet-600 border-violet-200', dark: 'bg-violet-900/30 text-violet-400 border-violet-700/50' },
    gradient: 'from-violet-500 to-violet-600'
  },
  pensionados: {
    icon: { light: 'text-rose-600', dark: 'text-rose-400' },
    iconBg: { light: 'bg-rose-100', dark: 'bg-rose-900/40' },
    text: { light: 'text-rose-700', dark: 'text-rose-300' },
    border: { light: 'border-rose-200', dark: 'border-rose-700/50' },
    cardBg: { light: 'bg-rose-50', dark: 'bg-rose-900/30' },
    badge: { light: 'bg-rose-50 text-rose-600 border-rose-200', dark: 'bg-rose-900/30 text-rose-400 border-rose-700/50' },
    gradient: 'from-rose-500 to-rose-600'
  },
  otros: {
    icon: { light: 'text-slate-600', dark: 'text-slate-400' },
    iconBg: { light: 'bg-slate-100', dark: 'bg-slate-900/40' },
    text: { light: 'text-slate-700', dark: 'text-slate-300' },
    border: { light: 'border-slate-200', dark: 'border-slate-700/50' },
    cardBg: { light: 'bg-slate-50', dark: 'bg-slate-900/30' },
    badge: { light: 'bg-slate-50 text-slate-600 border-slate-200', dark: 'bg-slate-900/30 text-slate-400 border-slate-700/50' },
    gradient: 'from-slate-500 to-slate-600'
  }
} as const

export type ModuleName = keyof typeof moduleColors
export type MetricType = keyof typeof metricColors
export type WorkflowStep = keyof typeof workflowColors
export type BeneficiarioType = keyof typeof beneficiarioTypeColors

export function getModuleColors(module: ModuleName) {
  const colors = moduleColors[module]
  return {
    icon: `${colors.icon.light} dark:${colors.icon.dark}`,
    iconBg: `${colors.iconBg.light} dark:${colors.iconBg.dark}`,
    text: `${colors.text.light} dark:${colors.text.dark}`,
    border: `${colors.border.light} dark:${colors.border.dark}`,
    cardBg: `${colors.cardBg.light} dark:${colors.cardBg.dark}`,
    badge: `${colors.badge.light} dark:${colors.badge.dark}`,
    gradient: colors.gradient
  }
}

export function getMetricColors(type: MetricType) {
  const colors = metricColors[type]
  return {
    icon: `${colors.icon.light} dark:${colors.icon.dark}`,
    iconBg: `${colors.iconBg.light} dark:${colors.iconBg.dark}`,
    badge: `${colors.badge.light} dark:${colors.badge.dark}`
  }
}

export function getWorkflowColors(step: WorkflowStep) {
  const colors = workflowColors[step]
  return {
    icon: `${colors.icon.light} dark:${colors.icon.dark}`,
    iconBg: `${colors.iconBg.light} dark:${colors.iconBg.dark}`,
    text: `${colors.text.light} dark:${colors.text.dark}`,
    cardBg: `${colors.cardBg.light} dark:${colors.cardBg.dark}`,
    gradient: colors.gradient
  }
}

export function getBeneficiarioTypeColors(type: BeneficiarioType) {
  const colors = beneficiarioTypeColors[type]
  return {
    icon: `${colors.icon.light} dark:${colors.icon.dark}`,
    iconBg: `${colors.iconBg.light} dark:${colors.iconBg.dark}`,
    text: `${colors.text.light} dark:${colors.text.dark}`,
    border: `${colors.border.light} dark:${colors.border.dark}`,
    cardBg: `${colors.cardBg.light} dark:${colors.cardBg.dark}`,
    badge: `${colors.badge.light} dark:${colors.badge.dark}`,
    gradient: colors.gradient
  }
}
