/**
 * Types - Vigencias Fiscales
 * Sistema GESPRECON - Frontend
 *
 * Tipos TypeScript para el módulo de vigencias fiscales
 */

/**
 * Estados de una vigencia fiscal
 */
export type EstadoVigencia = 'ABIERTA' | 'CERRADA' | 'FUTURA'

/**
 * Tipos de período presupuestal
 */
export type TipoPeriodo = 'TRIMESTRAL' | 'SEMESTRAL'

/**
 * Vigencia Fiscal
 *
 * Representa un año fiscal de una empresa según Decreto 111/1996
 */
export interface Vigencia {
  id: number
  anio: number
  estado: EstadoVigencia
  empresa_id: number
  empresa_nombre?: string
  tipo_periodo: TipoPeriodo
  fecha_apertura: string | null
  fecha_cierre: string | null
  tiene_reservas: boolean
  tiene_cuentas_pagar: boolean
  tiene_rezago: boolean
  notas_cierre: string | null
  es_actual: boolean
  created_at: string
  updated_at: string
}

/**
 * DTO para crear vigencia futura
 */
export interface CrearVigenciaFuturaDTO {
  empresa_id?: number
  anio: number
  tipo_periodo: TipoPeriodo
}

/**
 * DTO para crear vigencia histórica
 */
export interface CrearVigenciaHistoricaDTO {
  empresa_id?: number
  anio: number
  tipo_periodo: TipoPeriodo
  tiene_reservas: boolean
  tiene_cuentas_pagar: boolean
  notas_cierre: string
}

/**
 * DTO para cerrar vigencia (con constitución automática)
 */
export interface CerrarVigenciaDTO {
  vigencia_nueva_id?: number | null
  notas_cierre: string
}

/**
 * Detalle de un RP pendiente en el preview de cierre
 */
export interface PreviewReservaItem {
  rp_numero: string
  rp_id: number
  beneficiario: string
  objeto: string
  valor: string
}

/**
 * Detalle de una OP pendiente en el preview de cierre
 */
export interface PreviewCxPItem {
  op_numero: string
  op_id: number
  rp_numero: string
  concepto: string
  valor: string
}

/**
 * Vigencia disponible como destino
 */
export interface VigenciaDestinoOption {
  id: number
  anio: number
  estado: string
}

/**
 * Response del endpoint preview-cierre
 */
export interface PreviewCierreData {
  vigencia_cierre: {
    id: number
    anio: number
  }
  reservas: {
    cantidad: number
    valor_total: string
    detalle: PreviewReservaItem[]
  }
  cuentas_por_pagar: {
    cantidad: number
    valor_total: string
    detalle: PreviewCxPItem[]
  }
  tiene_rezago: boolean
  vigencias_destino: VigenciaDestinoOption[]
}

export interface PreviewCierreResponse {
  success: boolean
  message: string
  data: PreviewCierreData
  timestamp: string
}

/**
 * Response extendida del cierre con constitución
 */
export interface CerrarVigenciaResponseData extends Vigencia {
  constitucion?: {
    reservas_creadas: number
    cuentas_pagar_creadas: number
    valor_reservas: string
    valor_cuentas_pagar: string
    errores: string[]
  }
}

/**
 * Response de la API para listar vigencias
 */
export interface ListarVigenciasResponse {
  success: boolean
  message: string
  data: Vigencia[]
  timestamp: string
}

/**
 * Response de la API para crear/actualizar vigencia
 */
export interface VigenciaResponse {
  success: boolean
  message: string
  data: Vigencia
  timestamp: string
}

/**
 * Filtros para listar vigencias
 */
export interface VigenciasFiltros {
  incluir_cerradas?: boolean
  incluir_futuras?: boolean
}

/**
 * Estado del contexto de vigencias
 */
export interface VigenciaContextState {
  vigenciaActual: Vigencia | null
  vigencias: Vigencia[]
  modoConsulta: boolean
  loading: boolean
  error: Error | null
}

/**
 * Props del Provider de vigencias
 */
export interface VigenciaProviderProps {
  children: React.ReactNode
}

/**
 * Tipo del contexto de vigencias
 */
export interface VigenciaContextType extends VigenciaContextState {
  cambiarVigencia: (vigenciaId: number) => void
  volverVigenciaActual: () => void
  recargarVigencias: () => Promise<void>
  crearVigenciaFutura: (dto: CrearVigenciaFuturaDTO) => Promise<Vigencia>
  crearVigenciaHistorica: (dto: CrearVigenciaHistoricaDTO) => Promise<Vigencia>
  cerrarVigencia: (vigenciaId: number, dto: CerrarVigenciaDTO) => Promise<Vigencia>
  activarVigencia: (vigenciaId: number) => Promise<Vigencia>
}

/**
 * Estado del wizard de cierre de vigencia
 */
export interface CerrarVigenciaWizardState {
  paso: number
  vigencia_nueva_id: number | null
  notas_cierre: string
}
