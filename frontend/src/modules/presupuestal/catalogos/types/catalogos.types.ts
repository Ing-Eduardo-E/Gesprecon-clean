/**
 * Tipos TypeScript para Sistema de Homologación Presupuestal-Contable
 * Coinciden exactamente con los serializers DRF del backend
 */

// ==================== CONST OBJECTS (reemplazan enums para compatibilidad) ====================

export const TipoCatalogo = {
  CCPET_INGRESOS: 'CCPET_INGRESOS',
  CCPET_GASTOS: 'CCPET_GASTOS',
  EICE_INGRESOS: 'EICE_INGRESOS',
  EICE_GASTOS: 'EICE_GASTOS'
} as const

export type TipoCatalogo = typeof TipoCatalogo[keyof typeof TipoCatalogo]

export const TipoEntidad = {
  PUBLICA: 'PUBLICA',
  EICE: 'EICE'
} as const

export type TipoEntidad = typeof TipoEntidad[keyof typeof TipoEntidad]

export const NivelConfianza = {
  ALTA: 'ALTA',
  MEDIA: 'MEDIA',
  BAJA: 'BAJA',
  MUY_BAJA: 'MUY_BAJA'
} as const

export type NivelConfianza = typeof NivelConfianza[keyof typeof NivelConfianza]

export const MetodoHomologacion = {
  SIMILITUD_SEMANTICA: 'SIMILITUD_SEMANTICA',
  CORRECCION_MANUAL: 'CORRECCION_MANUAL',
  AUTOMATICO_KEYWORDS: 'AUTOMATICO_KEYWORDS',
  IMPORTACION_MASIVA: 'IMPORTACION_MASIVA'
} as const

export type MetodoHomologacion = typeof MetodoHomologacion[keyof typeof MetodoHomologacion]

export const TipoCuenta = {
  AUXILIAR: 'A',
  CUENTA_FINAL: 'C'
} as const

export type TipoCuenta = typeof TipoCuenta[keyof typeof TipoCuenta]

// ==================== INTERFACES PRINCIPALES ====================

export interface CatalogoPresupuestal {
  id: number
  codigo_completo: string
  nombre_cuenta: string
  nivel: number
  tipo: TipoCuenta
  
  // Homologación contable
  homologacion_cuenta_contable?: string
  homologacion_nombre_contable?: string
  homologacion_cuenta_por_pagar?: string
  homologacion_nombre_cxp?: string
  homologacion_cuenta_por_cobrar?: string
  homologacion_nombre_cxc?: string
  
  // Metadatos de homologación
  homologacion_metodo?: MetodoHomologacion
  homologacion_nivel_confianza?: NivelConfianza
  homologacion_aplicada: boolean
  homologacion_fecha?: string
  homologacion_usuario?: string
  
  // Timestamps
  created_at: string
  updated_at: string
}

export interface CatalogoContable {
  id: number
  tipo_entidad: TipoEntidad
  codigo: string
  nombre: string
  nivel: number
  clase: number
  naturaleza: 'DEBITO' | 'CREDITO'
  descripcion?: string
  activa: boolean
  
  // Campos calculados
  es_cuenta_movimiento?: boolean
  puede_usarse_en_ingresos?: boolean
  puede_usarse_en_gastos?: boolean
  
  created_at: string
  updated_at: string
}

export interface OpcionHomologacion {
  codigo_contable: string
  nombre_cuenta: string
  similitud: number
  nivel_confianza: NivelConfianza
  clase_contable: number
  requiere_tercero: boolean
  requiere_centro_costos: boolean
}

export interface ResultadoHomologacion {
  valido: boolean
  codigo_presupuestal: string
  tipo_catalogo: TipoCatalogo
  
  // Metadatos
  similitud: number
  nivel_confianza: NivelConfianza
  requiere_revision_manual: boolean
  
  // Opciones alternativas (top 5)
  opciones: OpcionHomologacion[]
  
  // Información adicional
  naturaleza: string
  metodo_utilizado: string
  observaciones?: string
}

export interface EstadisticasHomologacion {
  tipo_catalogo: TipoCatalogo
  total_rubros: number
  homologados: number
  pendientes: number
  porcentaje_completado: number
  
  // Por nivel de confianza
  alta_confianza: number
  media_confianza: number
  baja_confianza: number
  muy_baja_confianza: number
  
  // Códigos generados
  con_codigo_contraloria: number
  con_homologacion_gastos: number
  con_homologacion_cxp: number
}

// ==================== REQUEST/RESPONSE TYPES ====================

export interface HomologarRubroRequest {
  codigo_presupuestal: string
  tipo_catalogo: TipoCatalogo
  generar_codigo_contraloria?: boolean
  forzar?: boolean
}

export interface HomologarCatalogoCompletoRequest {
  tipo_catalogo: TipoCatalogo
  solo_pendientes?: boolean
  generar_codigos_contraloria?: boolean
  limite?: number
}

export interface HomologarCatalogoCompletoResponse {
  tipo_catalogo: TipoCatalogo
  total_procesados: number
  exitosos: number
  fallidos: number
  omitidos: number
  tiempo_segundos: number
  velocidad_por_segundo: number
}

export interface CorregirHomologacionRequest {
  codigo_presupuestal: string
  tipo_catalogo: TipoCatalogo
  
  // Nuevos campos para soporte dual
  codigo_contable_momento1?: string  // CxC (Clase 13) o CxP (Clase 24)
  codigo_contable_momento2?: string  // Ingresos (Clase 4) o Gastos (Clase 5/6)
  
  // Campo legacy - mantenido para retrocompatibilidad
  codigo_contable?: string
  
  observaciones?: string
}

export interface BuscarCuentaContableRequest {
  descripcion: string
  tipo_entidad: TipoEntidad
  naturaleza?: string
  limite?: number
}

// ==================== API RESPONSE TYPES ====================

export interface PaginatedResponse<T> {
  results: T[]
  count: number
  next?: string
  previous?: string
}

export interface ApiResponse<T> {
  success: boolean
  data: T
  message?: string
  errors?: Record<string, string[]>
}

// ==================== COMPONENT PROPS ====================

export interface CatalogoTableProps {
  onHomologar?: (catalogo: CatalogoPresupuestal) => void
  onCorregir?: (catalogo: CatalogoPresupuestal) => void
  onVerDetalle?: (catalogo: CatalogoPresupuestal) => void
}

export interface HomologacionModalProps {
  isOpen: boolean
  onClose: () => void
  catalogo: CatalogoPresupuestal
  onSuccess?: (resultado: ResultadoHomologacion) => void
}

export interface CorreccionModalProps {
  isOpen: boolean
  onClose: () => void
  catalogo: CatalogoPresupuestal
  onSuccess?: () => void
}

export interface EstadisticasCardProps {
  tipoCatalogo: TipoCatalogo
}

// ==================== UTILIDADES ====================

export const TIPO_CATALOGO_LABELS: Record<TipoCatalogo, string> = {
  [TipoCatalogo.CCPET_INGRESOS]: 'CCPET Ingresos',
  [TipoCatalogo.CCPET_GASTOS]: 'CCPET Gastos',
  [TipoCatalogo.EICE_INGRESOS]: 'EICE Ingresos',
  [TipoCatalogo.EICE_GASTOS]: 'EICE Gastos'
}

export const NIVEL_CONFIANZA_LABELS: Record<NivelConfianza, string> = {
  [NivelConfianza.ALTA]: 'Alta',
  [NivelConfianza.MEDIA]: 'Media',
  [NivelConfianza.BAJA]: 'Baja',
  [NivelConfianza.MUY_BAJA]: 'Muy Baja'
}

export const NIVEL_CONFIANZA_COLORS: Record<NivelConfianza, string> = {
  [NivelConfianza.ALTA]: 'bg-green-500/20 text-green-400',
  [NivelConfianza.MEDIA]: 'bg-blue-500/20 text-blue-400',
  [NivelConfianza.BAJA]: 'bg-orange-500/20 text-orange-400',
  [NivelConfianza.MUY_BAJA]: 'bg-red-500/20 text-red-400'
}

export const TIPO_CUENTA_LABELS: Record<TipoCuenta, string> = {
  [TipoCuenta.AUXILIAR]: 'Auxiliar',
  [TipoCuenta.CUENTA_FINAL]: 'Cuenta Final'
}

// ==================== HOMOLOGACIONES POR EMPRESA ====================

export const EstadoHomologacion = {
  PENDIENTE: 'PENDIENTE',
  EXITOSO: 'EXITOSO',
  ERROR: 'ERROR',
  REVISION: 'REVISION',
  MANUAL: 'MANUAL'
} as const

export type EstadoHomologacion = typeof EstadoHomologacion[keyof typeof EstadoHomologacion]

export interface HomologacionPresupuestal {
  id: number
  empresa_id: number
  empresa_nombre?: string
  tipo_catalogo: TipoCatalogo
  codigo_presupuestal: string
  descripcion_presupuestal: string
  naturaleza: string

  // Códigos de homologación
  codigo_contable_1: string | null
  codigo_contable_2: string | null
  codigo_contraloria: string | null
  codigo_cuipo: string | null

  // Estado y metadata
  estado: EstadoHomologacion
  metodo: MetodoHomologacion | null
  nivel_confianza: NivelConfianza | null

  // Auditoría
  usuario_creacion: string
  fecha_creacion: string
  usuario_modificacion: string | null
  fecha_modificacion: string | null
}

export interface CrearHomologacionRequest {
  empresa_id: number
  tipo_catalogo: TipoCatalogo
  codigo_presupuestal: string
  codigo_contable_1: string
  codigo_contable_2?: string
  codigo_contraloria: string
  observaciones?: string
}

export interface ActualizarHomologacionRequest {
  codigo_contable_1?: string
  codigo_contable_2?: string
  codigo_contraloria?: string
  observaciones?: string
}

export interface EstadisticasHomologacionEmpresa {
  total: number
  pendientes: number
  completadas: number
  requieren_revision: number
  con_error: number
  porcentaje_completado: number
}
