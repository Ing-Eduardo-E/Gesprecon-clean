/**
 * Barrel exports para componentes del módulo de Obligaciones Presupuestales
 * Facilita las importaciones siguiendo el patrón GESPRECON
 */

// ==================== COMPONENTES PRINCIPALES ====================
export { default as ObligacionesModule } from './ObligacionesModule'
export { default as ListaObligaciones } from './ListaObligaciones'
export { default as DashboardPagos } from './DashboardPagos'
export { default as DetalleOP } from './DetalleOP'

// ==================== FORMULARIOS ====================
export { default as FormularioCrearDesdeCronograma } from './FormularioCrearDesdeCronograma'
export { default as FormularioCrearDesdeRP } from './FormularioCrearDesdeRP'

// ==================== FORMULARIOS NUEVOS (Embebidos en Dashboard) ====================
export { CrearOPForm, EditarOPForm, CausarOPForm, AnularOPForm } from './forms'

// ==================== COMPONENTE DE SELECCIÓN DE CUOTA ====================
export { SelectorCuotaCronograma } from './SelectorCuotaCronograma'

// ==================== COMPONENTES DE CRONOGRAMA OP ====================
export { TablaCronogramaOP } from './TablaCronogramaOP'
export { ResumenCronogramaOP } from './ResumenCronogramaOP'

// ==================== COMPONENTES UI (SUBDIRECTORIO) ====================
export { default as MetricasDashboard } from './ui/MetricasDashboard'
export { ProgressBar } from './ui/ProgressBar'

// ==================== CONSTANTES PARA COMPONENTES ====================
export const OBLIGACIONES_COMPONENT_CONFIG = {
  COLORES: {
    ELABORADA: '#6B7280',    // Gris
    CONSTITUIDA: '#C5504B',  // Rojo - Color identificativo OP
    PAGADA: '#10B981',       // Verde
    ANULADA: '#EF4444'       // Rojo oscuro
  },
  ICONOS: {
    OBLIGACION: '📋',
    CONSTITUIDA: '✅',
    PAGADA: '💰',
    ANULADA: '❌'
  },
  SIZES: {
    TABLE_HEIGHT: '600px',
    FORM_MAX_WIDTH: '800px',
    CARD_MIN_HEIGHT: '200px'
  },
  LIMITS: {
    MAX_DOCUMENTOS_SOPORTE: 20,
    MAX_OBSERVACIONES: 1000,
    MAX_CONCEPTO: 500
  }
} as const