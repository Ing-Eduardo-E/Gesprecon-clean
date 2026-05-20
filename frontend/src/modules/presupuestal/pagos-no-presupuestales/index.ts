/**
 * Índice principal del módulo Pagos No Presupuestales
 * Exporta tipos, servicios, hooks, componentes y páginas
 */

// Tipos
export * from './types/pagos-no-presupuestales.types'

// Servicios
export { deduccionesService } from './services/deducciones.service'
export { ordenesPagoNPService } from './services/ordenes-pago.service'

// Hooks
export * from './hooks/useDeducciones'
export * from './hooks/useOrdenesPago'

// Componentes
export * from './components'

// Páginas
export { DeduccionesPage } from './pages/DeduccionesPage'
export { OrdenesPagoPage } from './pages/OrdenesPagoPage'
