/**
 * Módulo de Catálogos Maestros - SuperAdmin
 * Gestión EXCLUSIVA de catálogos presupuestales y contables del Estado
 * 
 * Exporta todo lo necesario para usar el módulo de catálogos maestros
 */

// Páginas
export * from './pages'

// Componentes
export * from './components'

// Hooks
export * from './hooks/useCatalogosMaestros'

// Types - Exportación directa (los const objects funcionan sin problemas)
export * from './types/catalogos.types'

// Services
export { catalogosMaestrosService } from './services/catalogosMaestrosService'
