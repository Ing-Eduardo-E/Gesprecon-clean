/**
 * Módulo de Beneficiarios - Exportaciones Centralizadas
 *
 * Este módulo es INDEPENDIENTE y puede ser consumido por:
 * - Presupuestal (responsables de CDPs, RPs, etc.)
 * - Contable (terceros en movimientos contables)
 * - Contratación (proveedores, contratistas)
 *
 * Uso desde otros módulos:
 * ```typescript
 * import {
 *   Beneficiario,
 *   beneficiariosService,
 *   useListarBeneficiarios,
 *   SelectorBeneficiario
 * } from '@/modules/beneficiarios'
 * ```
 */

// ============================================================================
// TYPES - Interfaces, Enums, Types
// ============================================================================

export type {
  Beneficiario,
  BeneficiarioCreate,
  BeneficiarioUpdate,
  FiltrosBeneficiarios
} from './types/beneficiarios.types'

export {
  TipoBeneficiario,
  TipoPersona,
  TipoIdentificacion,
  EstadoBeneficiario,
  TipoBeneficiarioLabels,
  TipoPersonaLabels,
  TipoIdentificacionLabels,
  EstadoBeneficiarioLabels,
  // Grupos por módulo — usar en SelectorBeneficiario para filtrar por contexto
  TIPOS_CONTRATISTA,
  TIPOS_SUPERVISOR,
  TIPOS_NOMINA,
} from './types/beneficiarios.types'

// ============================================================================
// SERVICES - API Calls
// ============================================================================

export { beneficiariosService } from './services/beneficiariosService'

export type {
  ListarBeneficiariosResponse,
  BeneficiarioResponse,
  MessageResponse,
  ImportacionResult
} from './services/beneficiariosService'

// ============================================================================
// HOOKS - React Query
// ============================================================================

export {
  beneficiariosQueryKeys,
  useListarBeneficiarios,
  useListarBeneficiariosActivos,
  useListarResponsables,
  useObtenerBeneficiario,
  useCrearBeneficiario,
  useActualizarBeneficiario,
  useActualizarParcialBeneficiario,
  useEliminarBeneficiario,
  useActivarBeneficiario,
  useInactivarBeneficiario
} from './hooks/useBeneficiarios'

// Dashboard Hooks - exportar tipos con alias para evitar conflictos
export { useBeneficiariosDashboard } from './hooks/useBeneficiariosDashboard'
export type {
  DashboardData,
  DashboardKPIs,
  StatsPorTipo,
  Actividad,
  FiltrosDashboard
} from './hooks/useBeneficiariosDashboard'

export { useBeneficiariosKPIs } from './hooks/useBeneficiariosKPIs'
export type { BeneficiarioKPIs, KPIPorTipo } from './hooks/useBeneficiariosKPIs'

export { useBeneficiariosCharts } from './hooks/useBeneficiariosCharts'
export type {
  DatosTendencia,
  DatosDistribucion,
  DatosCharts,
  DatosActividadMes
} from './hooks/useBeneficiariosCharts'

// ============================================================================
// COMPONENTS - React Components
// ============================================================================

export { SelectorBeneficiario } from './components/SelectorBeneficiario'
export type { SelectorBeneficiarioProps } from './components/SelectorBeneficiario'

export { TarjetaBeneficiario } from './components/TarjetaBeneficiario'
export type { TarjetaBeneficiarioProps } from './components/TarjetaBeneficiario'

export { FormularioBeneficiario } from './components/FormularioBeneficiario'
export { ListaBeneficiarios } from './components/ListaBeneficiarios'
export { ModalImportarExcel } from './components/ModalImportarExcel'

// Dashboard Components
export {
  BeneficiariosMetricCard,
  BeneficiariosStatsCard,
  BeneficiariosPipeline,
  BeneficiariosAlertsPanel,
  BeneficiariosTrendChart,
  BeneficiariosTypeDistribution,
  BeneficiariosActivityTimeline,
  SkeletonMetricCard,
  SkeletonStatsCard,
  SkeletonPipeline,
  SkeletonAlertsPanel,
  SkeletonTrendChart,
  SkeletonTypeDistribution,
  SkeletonBeneficiariosList
} from './components/dashboard'

export type {
  MetricCardProps,
  StatsCardProps,
  PipelineStep,
  BeneficiariosPipelineProps,
  TipoAlerta,
  Alerta,
  BeneficiariosAlertsPanelProps,
  TipoDistribucion,
  BeneficiariosTypeDistributionProps,
  BeneficiariosActivityTimelineProps
} from './components/dashboard'

// ============================================================================
// PAGES - Páginas completas
// ============================================================================

export { GestionBeneficiariosPage } from './pages/GestionBeneficiariosPage'
export { BeneficiariosDashboardPage } from './pages/BeneficiariosDashboardPage'

// ============================================================================
// STYLES - Sistema de temas y colores
// ============================================================================

export {
  beneficiariosColors,
  getBeneficiariosChartColor,
  getBeneficiarioMetricCardClasses,
  getBeneficiarioEstadoClasses,
  withBeneficiariosTheme,
  getTipoBeneficiarioColors
} from './styles/beneficiarios-classes'
