/**
 * Servicio unificado CDP - Combina todos los módulos de servicio
 */

// Importar todos los servicios modulares
export * from './cdp.types.service'
export * from './cdp.crud.service'
export * from './cdp.utils.service'
export * from './cdp.export.service'

// Importar servicios como objetos
import { cdpCrudService } from './cdp.crud.service'
import { cdpUtilsService } from './cdp.utils.service'
import { cdpExportService } from './cdp.export.service'

/**
 * Servicio CDP unificado - API compatible con versión anterior
 * Mantiene retrocompatibilidad mientras permite uso modular
 */
export const cdpService = {
  // Operaciones CRUD
  ...cdpCrudService,
  
  // Utilidades y acciones especiales
  ...cdpUtilsService,
  
  // Exportación
  ...cdpExportService
}

// Exportación por defecto para compatibilidad
export default cdpService