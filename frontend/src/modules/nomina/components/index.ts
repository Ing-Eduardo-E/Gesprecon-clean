/**
 * Componentes reutilizables del módulo de nómina
 */

// ============================================================================
// Componentes existentes
// ============================================================================
export { EmpleadoSelector } from './EmpleadoSelector';
export { PeriodoSelector } from './PeriodoSelector';
export { ResumenNomina } from './ResumenNomina';
export { EmpleadoForm } from './forms/EmpleadoForm';

// ============================================================================
// Nuevos componentes del Dashboard
// ============================================================================

// Layout
export { NominaLayout } from './layout/NominaLayout';

// Gráficos
export { default as CostoNominaChart } from './charts/CostoNominaChart';
export type { CostoNominaData } from './charts/CostoNominaChart';

export { default as ContratacionesChart } from './charts/ContratacionesChart';
export type { EmpleadoData } from './charts/ContratacionesChart';

// Componentes de UI
export { default as TablaPorcentajesAportes } from './TablaPorcentajesAportes';
export { default as OnboardingAssistant } from './OnboardingAssistant';

// ============================================================================
// Componentes de Nómina Electrónica DIAN
// ============================================================================
export {
  EstadisticasNEWidget,
  DocumentosNETable,
  ConfiguracionNEForm,
} from './NominaElectronica';
