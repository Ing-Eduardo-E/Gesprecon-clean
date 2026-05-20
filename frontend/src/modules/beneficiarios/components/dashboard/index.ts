/**
 * Componentes del Dashboard - Beneficiarios
 */

// Cards y KPIs
export { BeneficiariosMetricCard } from './BeneficiariosMetricCard'
export type { MetricCardProps } from './BeneficiariosMetricCard'

export { BeneficiariosStatsCard } from './BeneficiariosStatsCard'
export type { StatsCardProps } from './BeneficiariosStatsCard'

// Pipeline y Visualización
export { BeneficiariosPipeline } from './BeneficiariosPipeline'
export type { PipelineStep, BeneficiariosPipelineProps } from './BeneficiariosPipeline'

// Alertas y Notificaciones
export { BeneficiariosAlertsPanel } from './BeneficiariosAlertsPanel'
export type { TipoAlerta, Alerta, BeneficiariosAlertsPanelProps } from './BeneficiariosAlertsPanel'

// Gráficos y Visualización de Datos
export { BeneficiariosTrendChart } from './BeneficiariosTrendChart'
export { BeneficiariosTypeDistribution } from './BeneficiariosTypeDistribution'
export { BeneficiariosActivityTimeline } from './BeneficiariosActivityTimeline'

// Tipos de componentes de gráficos (los tipos de datos vienen del hook useBeneficiariosCharts)
export type { BeneficiariosActivityTimelineProps } from './BeneficiariosActivityTimeline'
export type {
  TipoDistribucion,
  BeneficiariosTypeDistributionProps,
} from './BeneficiariosTypeDistribution'

// Loading States
export {
  SkeletonMetricCard,
  SkeletonStatsCard,
  SkeletonPipeline,
  SkeletonAlertsPanel,
  SkeletonTrendChart,
  SkeletonTypeDistribution,
  SkeletonBeneficiariosList,
} from './SkeletonBeneficiarios'
