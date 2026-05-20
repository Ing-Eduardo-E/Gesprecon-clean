/**
 * Índice principal del módulo OP (Obligación Presupuestal)
 * Archivo principal de navegación y exportación de componentes
 * Siguiendo el patrón arquitectónico GESPRECON
 */

// ==================== PÁGINAS PRINCIPALES ====================
export { ObligacionesPresupuestalesPage } from './pages/ObligacionesPresupuestalesPage'

// ==================== COMPONENTES ====================
export { default as ObligacionesModule } from './components/ObligacionesModule'
export { default as ListaObligaciones } from './components/ListaObligaciones'
export { default as FormularioCrearDesdeCronograma } from './components/FormularioCrearDesdeCronograma'
export { default as FormularioCrearDesdeRP } from './components/FormularioCrearDesdeRP'

// Componentes UI especializados
export { ProgressBar } from './components/ui/ProgressBar'

// ==================== HOOKS ESPECIALIZADOS ====================
// Los hooks están en el directorio presupuestal/hooks para reutilización
// Se acceden vía: import { useObligaciones } from '../../hooks/useObligaciones'

// ==================== TIPOS TYPESCRIPT ====================
export type {
  OP,
  CrearOPData,
  EstadoOP,
  TipoObligacion,
  DocumentoSoporte,
  CalculoRetenciones,
  COLORES_ESTADO_OP
} from './types/op.types'

// ==================== ESQUEMAS DE VALIDACIÓN ====================
export {
  FormularioOPSchema,
  FormularioOPConValidacionesSchema,
  BusquedaOPSchema
} from './schemas/op.schemas'

export type {
  FormularioOPType,
  BusquedaOPType
} from './schemas/op.schemas'

// ==================== SERVICIOS Y UTILIDADES ====================
// Los servicios están en el directorio presupuestal/services para reutilización
// Se acceden vía: import obligacionesService from '../../services/obligacionesService'

// ==================== CONSTANTES Y CONFIGURACIÓN ====================
export const OBLIGACIONES_CONFIG = {
  COLOR_IDENTIFICATIVO: '#C5504B', // Rojo para OPs
  MAX_DOCUMENTOS_SOPORTE: 20,
  MAX_RETENCIONES: 10,
  TOLERANCIA_VALORES: 0.01, // Centavos
  LONGITUD_NUMERO_OP: 10
} as const
