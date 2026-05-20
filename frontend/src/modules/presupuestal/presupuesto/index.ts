/**
 * Índice principal del submódulo Presupuestos
 * Contiene todos los componentes relacionados con la creación y gestión de presupuestos
 */

// Componentes de gestión de presupuestos
export * from './components'

// Páginas del submódulo
export * from './pages'

// Hooks del submódulo
export * from './hooks'

// Tipos específicos del submódulo
// modificaciones.types movido a ../modificaciones/types/
export * from './types/reportes.types'

// Exportaciones explícitas de aprobaciones (evita conflictos de re-export)
export {
  // Tipos
  type EstadoAprobacion,
  type TipoPresupuesto,
  type AprobacionPresupuestal,
  type FormularioAprobacion,
  type EstadoAprobacionResponse,
  type ValidacionOperacion,
  type EstadisticasAprobacion,
  // Constantes
  ESTADOS_APROBACION,
  TIPOS_PRESUPUESTO
} from '../shared/types/aprobaciones.types'

// Servicios específicos del submódulo
export { default as ModificacionesPresupuestalesService } from './services/modificacionesService'
export { default as AprobacionesPresupuestalesService } from './services/aprobacionesService'
export { default as ReportesContraloriaService } from './services/reportesService'

// Utilidades del submódulo
export * from './utils/aprobacionesHelpers'
