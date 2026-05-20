/**
 * ─────────────────────────────────────────────────────────────────────────────
 * SISTEMA DE DISEÑO — MÓDULO NÓMINA
 * ─────────────────────────────────────────────────────────────────────────────
 * Paleta: Cyan / Azul / Índigo
 * Usa las variables CSS pres-* (definidas en index.css) para fondos y bordes,
 * y clases Tailwind concretas para acentos (cyan-600, blue-700, slate-*).
 *
 * Uso rápido:
 *   import { n } from '@/modules/nomina/styles/nomina-classes'
 *
 *   <div className={n.page}>               // fondo de página
 *   <Card className={n.card}>              // card estándar
 *   <h2 className={n.sectionTitle}>        // título de sección
 *   <Label className={n.label}>            // label de campo
 *   <Input className={n.input} />          // input estándar
 *   <SelectTrigger className={n.select} /> // select trigger
 *   <p className={n.fieldError}>           // mensaje de error
 *   <p className={n.hint}>                 // texto de ayuda
 *
 * ─────────────────────────────────────────────────────────────────────────────
 */

// ---------------------------------------------------------------------------
// n — objeto de clases atómicas para formularios y páginas
// ---------------------------------------------------------------------------
export const n = {
  // Página / contenedores raíz
  page:         'space-y-6 pb-16 bg-nomina-bg min-h-screen p-6 transition-colors',
  pageNoPad:    'bg-nomina-bg min-h-screen transition-colors',

  // Cards
  card:         'bg-nomina-bg-card border border-nomina-border shadow-sm dark:shadow-none transition-colors rounded-xl',
  cardInset:    'bg-nomina-bg-inset border border-nomina-border rounded-lg transition-colors',
  cardAccent:   'border border-cyan-200 dark:border-cyan-800/40 bg-cyan-50/40 dark:bg-cyan-950/20 rounded-lg transition-colors',

  // Contenido interno de tarjetas
  cardSection:  'rounded-lg border border-nomina-border bg-nomina-bg-inset p-4 transition-colors',

  // Header de formulario con gradiente Nómina (teal → cyan)
  formHeaderCard: 'border-0 shadow-md dark:shadow-black/40 rounded-xl overflow-hidden',
  formHeader:   'bg-gradient-to-r from-teal-600 to-cyan-600 dark:from-teal-700 dark:to-cyan-700',

  // Títulos y subtítulos
  pageTitle:    'text-2xl font-bold text-nomina-text flex items-center gap-2 tracking-tight',
  pageSubtitle: 'text-sm text-nomina-text-secondary mt-1',
  sectionTitle: 'text-sm font-semibold text-teal-700 dark:text-teal-400 uppercase tracking-wide',
  sectionTitleLg: 'text-base font-semibold text-nomina-text flex items-center gap-2',
  cardTitle:    'text-sm font-semibold text-nomina-text flex items-center gap-2',

  // Labels de campos
  // text-teal-700 (#0F766E) → contraste 5.2:1 sobre blanco ✅ WCAG AA
  // text-teal-400 (#2DD4BF) → contraste 6.0:1 sobre fondo oscuro nomina ✅ WCAG AA
  label:        'text-xs font-semibold uppercase tracking-wide text-teal-700 dark:text-teal-400 transition-colors',
  labelMd:      'text-sm font-medium text-nomina-text-secondary',
  labelSm:      'text-xs text-nomina-text-muted',

  // Inputs — base + estado de error
  input:        [
    'border border-nomina-border bg-nomina-bg-card text-nomina-text',
    'placeholder:text-nomina-text-muted',
    'focus:ring-2 focus:ring-teal-500/40 focus:border-teal-500 dark:focus:border-teal-400',
    'dark:bg-nomina-bg-card dark:border-nomina-border dark:text-nomina-text dark:placeholder:text-nomina-text-muted',
    'transition-colors rounded-md',
  ].join(' '),

  inputError:   [
    'border border-red-400 dark:border-red-500 bg-nomina-bg-card text-nomina-text',
    'placeholder:text-nomina-text-muted',
    'focus:ring-2 focus:ring-red-400/40 focus:border-red-400',
    'dark:bg-nomina-bg-card dark:text-nomina-text dark:placeholder:text-nomina-text-muted',
    'transition-colors rounded-md',
  ].join(' '),

  // Date input (necesita color-scheme para el picker nativo)
  inputDate:    [
    'border border-nomina-border bg-nomina-bg-card text-nomina-text',
    'dark:bg-nomina-bg-card dark:border-nomina-border dark:text-nomina-text',
    'dark:[color-scheme:dark]',
    'focus:ring-2 focus:ring-teal-500/40 focus:border-teal-500 dark:focus:border-teal-400',
    'transition-colors rounded-md',
  ].join(' '),

  // Select trigger (mismas reglas que input)
  select:       [
    'border border-nomina-border bg-nomina-bg-card text-nomina-text',
    'dark:bg-nomina-bg-card dark:border-nomina-border dark:text-nomina-text',
    'focus:ring-2 focus:ring-teal-500/40',
    'transition-colors',
  ].join(' '),

  // Mensajes de validación y ayuda
  fieldError:   'text-xs text-red-600 dark:text-red-400 mt-1 flex items-center gap-1',
  hint:         'text-xs text-nomina-text-muted leading-snug transition-colors',
  hintWarning:  'text-xs text-amber-700 dark:text-amber-400 font-medium',

  // Tabs
  tabsList:     'grid w-full bg-nomina-bg-inset border border-nomina-border rounded-lg p-1 transition-colors',
  tabsTrigger:  [
    'flex items-center gap-2 text-nomina-text-secondary hover:text-nomina-text',
    'data-[state=active]:bg-gradient-to-r data-[state=active]:from-teal-600 data-[state=active]:to-cyan-600',
    'data-[state=active]:text-white data-[state=active]:shadow-sm',
    'transition-all rounded-md',
  ].join(' '),

  // Botones
  btnPrimary:   'bg-gradient-to-r from-teal-600 to-cyan-600 hover:from-teal-700 hover:to-cyan-700 text-white shadow-sm transition-all',
  btnOutline:   [
    'border border-nomina-border text-nomina-text-secondary',
    'hover:bg-nomina-bg-inset hover:text-nomina-text',
    'dark:hover:bg-nomina-bg-inset/80',
    'transition-colors',
  ].join(' '),
  btnGhost:     'text-nomina-text-muted hover:text-nomina-text hover:bg-nomina-bg-inset transition-colors',
  btnDanger:    'border border-red-300 dark:border-red-700 text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/30 transition-colors',

  // Alerts informativos
  alertInfo:    'bg-cyan-50 dark:bg-cyan-950/30 border border-cyan-200 dark:border-cyan-800/40 text-cyan-800 dark:text-cyan-200 rounded-lg',
  alertInfoIcon:'text-cyan-600 dark:text-cyan-400',
  alertWarn:    'bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/40 text-amber-800 dark:text-amber-200 rounded-lg',
  alertWarnIcon:'text-amber-600 dark:text-amber-400',
  alertSuccess: 'bg-green-50 dark:bg-green-950/30 border border-green-200 dark:border-green-800/40 text-green-800 dark:text-green-200 rounded-lg',

  // Badges de estado
  badgeInfo:    'text-xs font-medium bg-cyan-100 dark:bg-cyan-900/40 text-cyan-800 dark:text-cyan-300 border border-cyan-300 dark:border-cyan-700/50 px-1.5 py-0.5 rounded-full',
  badgeSuccess: 'text-xs font-medium bg-green-100 dark:bg-green-900/40 text-green-800 dark:text-green-300 border border-green-300 dark:border-green-700/50 px-1.5 py-0.5 rounded-full',
  badgeWarn:    'text-xs font-medium bg-amber-100 dark:bg-amber-900/40 text-amber-800 dark:text-amber-300 border border-amber-300 dark:border-amber-700/50 px-1.5 py-0.5 rounded-full',
  badgeNeutral: 'text-xs font-medium bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-400 border border-slate-300 dark:border-slate-700 px-1.5 py-0.5 rounded-full',

  // Separadores de sección dentro de forms
  divider:      'border-t border-nomina-border my-4 transition-colors',

  // Footer/actions bar
  actionsBar:   'flex justify-end gap-3 pt-6 border-t border-nomina-border transition-colors',

  // Spinner
  spinner:      'animate-spin text-cyan-600 dark:text-cyan-400',

  // CC selector buttons (Centro de Costos EICE)
  ccBtnBase:    'p-3 border-2 rounded-lg text-left transition-all',
  ccBtnActive:  'border-teal-500 dark:border-teal-500 bg-teal-50 dark:bg-teal-950/30',
  ccBtnInactive:'border-nomina-border bg-nomina-bg-card hover:border-teal-300 dark:hover:border-teal-700',
  ccBtnText:    'text-xs font-semibold text-nomina-text',
  ccBtnHint:    'text-xs text-nomina-text-muted mt-0.5',

  // Checkbox + label combo
  checkLabel:   'text-sm font-medium text-nomina-text cursor-pointer leading-tight',
  checkHint:    'text-xs text-nomina-text-muted leading-snug',

  // Header icon avatar
  avatarIcon:   'w-12 h-12 rounded-full flex items-center justify-center bg-white/20 text-white',
  headerTitle:  'text-2xl font-bold text-white tracking-tight',
  headerSub:    'text-sm text-white/80 mt-0.5',

  // Close / back button in header
  headerClose:  'text-white/70 hover:text-white hover:bg-white/10 transition-colors rounded-lg',

  // Tabla
  tableHeader:  'bg-nomina-bg-inset border-b border-nomina-border',
  tableHead:    'text-xs font-semibold uppercase tracking-wide text-teal-700 dark:text-teal-400 py-3',
  tableRow:     'border-b border-nomina-border hover:bg-nomina-bg-inset/60 transition-colors',
  tableCell:    'text-sm text-nomina-text py-3',
  tableCellMuted: 'text-sm text-nomina-text-secondary py-3',
} as const

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

/** Devuelve las clases del input según si hay error de validación */
export function inputCls(hasError?: boolean): string {
  return hasError ? n.inputError : n.input
}

/** Campo de fecha siempre usa `n.inputDate` */
export function dateCls(): string {
  return n.inputDate
}

/** Clases de botones CC selector */
export function ccBtnCls(active: boolean): string {
  return `${n.ccBtnBase} ${active ? n.ccBtnActive : n.ccBtnInactive}`
}

// ---------------------------------------------------------------------------
// Colores legacy — se mantienen para compatibilidad con otros componentes
// NOTA: Usa clases Tailwind concretas (no CSS variables nomina-* inexistentes)
// ---------------------------------------------------------------------------
export const nominaColors = {
  primary: {
    light: 'text-cyan-700',
    dark: 'text-cyan-400',
    bgLight: 'bg-cyan-600',
    bgDark: 'bg-cyan-500',
  },
  secondary: {
    light: 'text-blue-700',
    dark: 'text-blue-400',
    bgLight: 'bg-blue-700',
    bgDark: 'bg-blue-500',
  },
  accent: {
    light: 'text-indigo-600',
    dark: 'text-indigo-400',
  },

  // Tarjetas de métricas
  empleados: {
    bg: 'bg-pres-bg-card border border-pres-border',
    border: 'border-pres-border',
    text: 'text-pres-text',
    icon: 'text-cyan-600',
    bgIcon: 'bg-cyan-50 dark:bg-cyan-950/30',
  },
  periodos: {
    bg: 'bg-pres-bg-card border border-pres-border',
    border: 'border-pres-border',
    text: 'text-pres-text',
    icon: 'text-blue-600',
    bgIcon: 'bg-blue-50 dark:bg-blue-950/30',
  },
  sistema: {
    bg: 'bg-pres-bg-card border border-pres-border',
    border: 'border-pres-border',
    text: 'text-pres-text',
    icon: 'text-green-700',
    bgIcon: 'bg-green-50 dark:bg-green-950/30',
  },
  smlmv: {
    bg: 'bg-pres-bg-card border border-pres-border',
    border: 'border-pres-border',
    text: 'text-pres-text',
    icon: 'text-teal-700',
    bgIcon: 'bg-teal-50 dark:bg-teal-950/30',
  },

  // Acciones rápidas
  acciones: {
    empleados:   'border-l-cyan-500 hover:bg-cyan-50 dark:hover:bg-cyan-950/20',
    nomina:      'border-l-blue-500 hover:bg-blue-50 dark:hover:bg-blue-950/20',
    novedades:   'border-l-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/20',
    retroactivos:'border-l-teal-500 hover:bg-teal-50 dark:hover:bg-teal-950/20',
  },

  // Estados de nómina
  estados: {
    borrador:   'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 border border-slate-300 dark:border-slate-700',
    calculado:  'bg-sky-100 dark:bg-sky-900/30 text-sky-700 dark:text-sky-400 border border-sky-300 dark:border-sky-700/50',
    aprobado:   'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400 border border-green-300 dark:border-green-700/50',
    cerrado:    'bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400 border border-slate-200 dark:border-slate-700',
    anulado:    'bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-400 border border-red-300 dark:border-red-700/50',
  },

  // Colores para gráficos (Recharts)
  charts: {
    costoNomina:     '#0891B2',  /* cyan-600   */
    contrataciones:  '#1D4ED8',  /* blue-700   */
    auxiliar1:       '#0D9488',  /* teal-600   */
    auxiliar2:       '#16A34A',  /* green-600  */
    auxiliar3:       '#7C3AED',  /* violet-600 */
    auxiliar4:       '#DB2777',  /* pink-600   */
  },

  chartsDark: {
    costoNomina:     '#22D3EE',  /* cyan-400   */
    contrataciones:  '#60A5FA',  /* blue-400   */
    auxiliar1:       '#2DD4BF',  /* teal-400   */
    auxiliar2:       '#4ADE80',  /* green-400  */
    auxiliar3:       '#A78BFA',  /* violet-400 */
    auxiliar4:       '#F472B6',  /* pink-400   */
  },

  backgrounds: {
    card:    'bg-pres-bg-card',
    section: 'bg-pres-bg-inset',
  },

  sidebar: {
    bg:       'bg-pres-bg-card',
    border:   'border-pres-border',
    hover:    'hover:bg-pres-bg-inset',
    active:   'bg-cyan-50 dark:bg-cyan-950/30 text-cyan-700 dark:text-cyan-400',
    inactive: 'text-pres-text-secondary',
  },

  header: {
    bg:   'bg-gradient-to-r from-cyan-600 to-blue-700',
    text: 'text-white',
  },
} as const;

/**
 * Función para obtener el color de gráfico según el tema
 */
export function getChartColor(chartKey: keyof typeof nominaColors.charts, isDark: boolean = false): string {
  if (isDark) {
    return nominaColors.chartsDark[chartKey] || nominaColors.charts[chartKey];
  }
  return nominaColors.charts[chartKey];
}

/**
 * Función para obtener clases de tarjeta de métrica
 */
export function getMetricCardClasses(metricKey: keyof typeof nominaColors.empleados | keyof typeof nominaColors.periodos) {
  const metric = nominaColors[metricKey] || nominaColors.empleados;
  return {
    card: `${metric.bg} ${metric.border} border`,
    icon: metric.icon,
    bgIcon: metric.bgIcon,
    text: metric.text,
  };
}

/**
 * Función para obtener clases de estado de nómina
 */
export function getEstadoNominasClasses(estado: string): string {
  const estadoLower = estado.toLowerCase();
  const estados = nominaColors.estados;

  switch (estadoLower) {
    case 'borrador':
      return estados.borrador;
    case 'calculado':
      return estados.calculado;
    case 'aprobado':
      return estados.aprobado;
    case 'cerrado':
      return estados.cerrado;
    case 'anulado':
      return estados.anulado;
    default:
      return estados.borrador;
  }
}

/**
 * Parámetros legales Colombia 2025
 */
export const PARAMETROS_LEGALES_2025 = {
  smlmv: 1423500,
  auxilioTransporte: 200000,
  uvt: 49799,
  topeIBC: 36082500, // 25 SMLMV
  // Tasas de aportes 2025 (sector público)
  aportes: {
    salud: { empleado: 0.04, empleador: 0.085, total: 0.125 },
    pension: { empleado: 0.04, empleador: 0.12, total: 0.16 },
    arl: { empleado: 0, empleador: 0.00522, total: 0.00522 }, // Clase I
    ccf: { empleado: 0, empleador: 0.04, total: 0.04 },
    fsp: { empleado: 0.01, empleador: 0, total: 0.01 }, // > 4 SMLMV
    icbf: { empleado: 0, empleador: 0.03, total: 0.03 },
    sena: { empleado: 0, empleador: 0.005, total: 0.005 },
    esap: { empleado: 0, empleador: 0.005, total: 0.005 },
    minEducacion: { empleado: 0, empleador: 0.01, total: 0.01 },
  },
};

/**
 * Función para formatear moneda colombiana
 */
export function formatCurrency(value: number): string {
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value);
}

/**
 * Función para formatear porcentaje
 */
export function formatPercent(value: number): string {
  return `${(value * 100).toFixed(1)}%`;
}

export default nominaColors;
