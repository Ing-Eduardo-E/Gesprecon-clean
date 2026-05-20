/**
 * ─────────────────────────────────────────────────────────────────────────────
 * SISTEMA DE DISEÑO — MÓDULO VIÁTICOS
 * ─────────────────────────────────────────────────────────────────────────────
 * Paleta: Emerald / Teal / Sky
 * Usa las variables CSS viat-* (definidas en index.css) para fondos y bordes,
 * y clases Tailwind concretas para acentos (emerald-600, teal-600, sky-*).
 *
 * Uso rápido:
 *   import { v } from '@/modules/viaticos/styles/viaticos-classes'
 *
 *   <div className={v.page}>               // fondo de página
 *   <Card className={v.card}>              // card estándar
 *   <h2 className={v.sectionTitle}>        // título de sección
 *   <Label className={v.label}>            // label de campo
 *   <Input className={v.input} />          // input estándar
 *
 * ─────────────────────────────────────────────────────────────────────────────
 */

export const v = {
  // Página / contenedores raíz
  page:         'space-y-6 pb-16 bg-viat-bg min-h-screen p-6 transition-colors',
  pageNoPad:    'bg-viat-bg min-h-screen transition-colors',

  // Cards
  card:         'bg-viat-bg-card border border-viat-border shadow-sm dark:shadow-none transition-colors rounded-xl',
  cardInset:    'bg-viat-bg-inset border border-viat-border rounded-lg transition-colors',
  cardAccent:   'border border-emerald-200 dark:border-emerald-800/40 bg-emerald-50/40 dark:bg-emerald-950/20 rounded-lg transition-colors',

  // Contenido interno de tarjetas
  cardSection:  'rounded-lg border border-viat-border bg-viat-bg-inset p-4 transition-colors',

  // Header de formulario con gradiente Viáticos (emerald → teal)
  formHeaderCard: 'border-0 shadow-md dark:shadow-black/40 rounded-xl overflow-hidden',
  formHeader:   'bg-gradient-to-r from-emerald-600 to-teal-600 dark:from-emerald-700 dark:to-teal-700',

  // Títulos y subtítulos
  pageTitle:    'text-2xl font-bold text-viat-text flex items-center gap-2 tracking-tight',
  pageSubtitle: 'text-sm text-viat-text-secondary mt-1',
  sectionTitle: 'text-sm font-semibold text-emerald-700 dark:text-emerald-400 uppercase tracking-wide',
  sectionTitleLg: 'text-base font-semibold text-viat-text flex items-center gap-2',
  cardTitle:    'text-sm font-semibold text-viat-text flex items-center gap-2',

  // Labels de campos
  label:        'text-xs font-semibold uppercase tracking-wide text-emerald-700 dark:text-emerald-400 transition-colors',
  labelMd:      'text-sm font-medium text-viat-text-secondary',
  labelSm:      'text-xs text-viat-text-muted',

  // Inputs
  input:        [
    'border border-viat-border bg-viat-bg-card text-viat-text',
    'placeholder:text-viat-text-muted',
    'focus:ring-2 focus:ring-emerald-500/40 focus:border-emerald-500 dark:focus:border-emerald-400',
    'dark:bg-viat-bg-card dark:border-viat-border dark:text-viat-text dark:placeholder:text-viat-text-muted',
    'transition-colors rounded-md',
  ].join(' '),

  inputError:   [
    'border border-red-400 dark:border-red-500 bg-viat-bg-card text-viat-text',
    'placeholder:text-viat-text-muted',
    'focus:ring-2 focus:ring-red-400/40 focus:border-red-400',
    'dark:bg-viat-bg-card dark:text-viat-text dark:placeholder:text-viat-text-muted',
    'transition-colors rounded-md',
  ].join(' '),

  // Select trigger
  select:       [
    'border border-viat-border bg-viat-bg-card text-viat-text',
    'dark:bg-viat-bg-card dark:border-viat-border dark:text-viat-text',
    'focus:ring-2 focus:ring-emerald-500/40',
    'transition-colors',
  ].join(' '),

  // Mensajes de validación y ayuda
  fieldError:   'text-xs text-red-600 dark:text-red-400 mt-1 flex items-center gap-1',
  hint:         'text-xs text-viat-text-muted leading-snug transition-colors',

  // Botones
  btnPrimary:   'bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-700 hover:to-teal-700 text-white shadow-sm transition-all',
  btnOutline:   [
    'border border-viat-border text-viat-text-secondary',
    'hover:bg-viat-bg-inset hover:text-viat-text',
    'dark:hover:bg-viat-bg-inset/80',
    'transition-colors',
  ].join(' '),
  btnGhost:     'text-viat-text-muted hover:text-viat-text hover:bg-viat-bg-inset transition-colors',
  btnDanger:    'border border-red-300 dark:border-red-700 text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/30 transition-colors',

  // Alerts informativos
  alertInfo:    'bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800/40 text-emerald-800 dark:text-emerald-200 rounded-lg',
  alertInfoIcon:'text-emerald-600 dark:text-emerald-400',
  alertWarn:    'bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/40 text-amber-800 dark:text-amber-200 rounded-lg',
  alertSuccess: 'bg-green-50 dark:bg-green-950/30 border border-green-200 dark:border-green-800/40 text-green-800 dark:text-green-200 rounded-lg',

  // Badges de estado
  badgeBorrador:    'text-xs font-medium bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border border-slate-300 dark:border-slate-700 px-2 py-0.5 rounded-full',
  badgeSolicitado:  'text-xs font-medium bg-sky-100 dark:bg-sky-900/40 text-sky-800 dark:text-sky-300 border border-sky-300 dark:border-sky-700/50 px-2 py-0.5 rounded-full',
  badgeAprobado:    'text-xs font-medium bg-emerald-100 dark:bg-emerald-900/40 text-emerald-800 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-700/50 px-2 py-0.5 rounded-full',
  badgeEnComision:  'text-xs font-medium bg-amber-100 dark:bg-amber-900/40 text-amber-800 dark:text-amber-300 border border-amber-300 dark:border-amber-700/50 px-2 py-0.5 rounded-full',
  badgePendiente:   'text-xs font-medium bg-orange-100 dark:bg-orange-900/40 text-orange-800 dark:text-orange-300 border border-orange-300 dark:border-orange-700/50 px-2 py-0.5 rounded-full',
  badgeLegalizado:  'text-xs font-medium bg-green-100 dark:bg-green-900/40 text-green-800 dark:text-green-300 border border-green-300 dark:border-green-700/50 px-2 py-0.5 rounded-full',
  badgeAnulado:     'text-xs font-medium bg-red-100 dark:bg-red-900/40 text-red-800 dark:text-red-300 border border-red-300 dark:border-red-700/50 px-2 py-0.5 rounded-full',

  // Separadores de sección
  divider:      'border-t border-viat-border my-4 transition-colors',

  // Footer/actions bar
  actionsBar:   'flex justify-end gap-3 pt-6 border-t border-viat-border transition-colors',

  // Spinner
  spinner:      'animate-spin text-emerald-600 dark:text-emerald-400',

  // Tabla
  tableHeader:  'bg-viat-bg-inset border-b border-viat-border',
  tableHead:    'text-xs font-semibold uppercase text-emerald-700 dark:text-emerald-400',
  tableRow:     'border-b border-viat-border hover:bg-viat-bg-inset/60',
  tableCell:    'text-sm text-viat-text',
} as const

/** Colores para métricas del dashboard de viáticos */
export const viaticosColors = {
  comisiones: {
    bg: 'bg-emerald-50 dark:bg-emerald-950/30',
    border: 'border-emerald-200 dark:border-emerald-800/50',
    icon: 'text-emerald-600 dark:text-emerald-400',
    bgIcon: 'bg-emerald-100 dark:bg-emerald-900/50',
  },
  pendientes: {
    bg: 'bg-amber-50 dark:bg-amber-950/30',
    border: 'border-amber-200 dark:border-amber-800/50',
    icon: 'text-amber-600 dark:text-amber-400',
    bgIcon: 'bg-amber-100 dark:bg-amber-900/50',
  },
  legalizaciones: {
    bg: 'bg-sky-50 dark:bg-sky-950/30',
    border: 'border-sky-200 dark:border-sky-800/50',
    icon: 'text-sky-600 dark:text-sky-400',
    bgIcon: 'bg-sky-100 dark:bg-sky-900/50',
  },
  presupuesto: {
    bg: 'bg-teal-50 dark:bg-teal-950/30',
    border: 'border-teal-200 dark:border-teal-800/50',
    icon: 'text-teal-600 dark:text-teal-400',
    bgIcon: 'bg-teal-100 dark:bg-teal-900/50',
  },
  vencidas: {
    bg: 'bg-red-50 dark:bg-red-950/30',
    border: 'border-red-200 dark:border-red-800/50',
    icon: 'text-red-600 dark:text-red-400',
    bgIcon: 'bg-red-100 dark:bg-red-900/50',
  },
  charts: {
    aprobadas: '#059669',
    pendientes: '#D97706',
    legalizadas: '#0EA5E9',
    anuladas: '#E11D48',
  },
} as const
