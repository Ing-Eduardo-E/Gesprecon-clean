/**
 * Índice principal del módulo RP
 * Exporta todos los tipos, componentes, hooks y servicios
 */

// Tipos
export * from './types/rp.types'

// Schemas
export * from './schemas/rp.schemas'

// Componentes principales
export { RPAcciones, EstadisticasRP } from './components'
export * from './components/forms'

// Hooks
export * from './hooks'

// Utilidades
export { RPUtils } from './utils'

// Servicios
export { default as rpService } from './services/rpService'
export type { CDPDisponible } from './services/rpService'

// Páginas
export { RegistrosPresupuestalesPage } from './pages/RegistrosPresupuestalesPage'
