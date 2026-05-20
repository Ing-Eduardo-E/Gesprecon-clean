/**
 * Centros de Costos Module - Punto de entrada
 * Sistema GESPRECON
 *
 * Re-exporta los tipos y componentes del módulo de centros de costos.
 * La lógica de API vive en modules/configuracion/services/centrosCostosService.ts
 * y los hooks en modules/configuracion/hooks/useCentrosCostos.ts
 */

export { CentrosCostosDashboard } from './components/CentrosCostosDashboard'

// Re-exportar tipos del módulo de configuración para conveniencia
export type {
  CentroCostoCatalogo,
  CentroCostoCatalogoRaw,
  DistribucionItem,
  DistribucionResumen,
  CodigoCentroCosto,
} from '../configuracion/types/centrosCostos.types'

export {
  NOMBRE_CENTRO,
  COLOR_CENTRO,
  BADGE_COLOR_CENTRO,
} from '../configuracion/types/centrosCostos.types'
