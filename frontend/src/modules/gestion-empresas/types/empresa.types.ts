/**
 * Tipos y contratos del módulo de Gestión de Empresas
 * Sistema GESPRECON - Clean Architecture
 *
 * Principios aplicados:
 * - Interface Segregation (I): Interfaces específicas por caso de uso
 * - Single Responsibility (S): Cada tipo tiene una única razón de cambio
 * - Dependency Inversion (D): Abstracciones para servicios
 */

// ============================================================================
// ENUMS Y CONSTANTES
// ============================================================================

/**
 * Tipos de empresa según normativa colombiana
 * PUBLICA: Empresas Públicas Descentralizadas (Decreto 111/1996)
 * EICE: Empresas Industriales y Comerciales del Estado
 */
export const TipoEmpresa = {
  PUBLICA: 'PUBLICA',
  EICE: 'EICE'
} as const

export type TipoEmpresa = typeof TipoEmpresa[keyof typeof TipoEmpresa]

/**
 * Sectores económicos según clasificación colombiana
 */
export const SectorEmpresa = {
  EDUCACION: 'EDUCACION',
  SALUD: 'SALUD',
  TRANSPORTE: 'TRANSPORTE',
  SERVICIOS_PUBLICOS: 'SERVICIOS_PUBLICOS',
  GOBIERNO: 'GOBIERNO',
  OTRO: 'OTRO'
} as const

export type SectorEmpresa = typeof SectorEmpresa[keyof typeof SectorEmpresa]

/**
 * Departamentos de Colombia
 */
export const DepartamentoColombia = {
  NARINO: 'NARINO',
  CUNDINAMARCA: 'CUNDINAMARCA',
  ANTIOQUIA: 'ANTIOQUIA',
  VALLE_DEL_CAUCA: 'VALLE_DEL_CAUCA',
  ATLANTICO: 'ATLANTICO',
  BOLIVAR: 'BOLIVAR',
  SANTANDER: 'SANTANDER',
  BOYACA: 'BOYACA',
  TOLIMA: 'TOLIMA',
  HUILA: 'HUILA'
} as const

export type DepartamentoColombia = typeof DepartamentoColombia[keyof typeof DepartamentoColombia]

/**
 * Servicios públicos que puede prestar una EICE
 */
export const ServicioPublico = {
  ACUEDUCTO: 'ACUEDUCTO',
  ALCANTARILLADO: 'ALCANTARILLADO',
  ASEO: 'ASEO',
  GAS: 'GAS',
  ENERGIA: 'ENERGIA',
  TELECOMUNICACIONES: 'TELECOMUNICACIONES'
} as const

export type ServicioPublico = typeof ServicioPublico[keyof typeof ServicioPublico]

/**
 * Labels para departamentos
 */
export const DEPARTAMENTO_LABELS: Record<DepartamentoColombia, string> = {
  [DepartamentoColombia.NARINO]: 'Nariño',
  [DepartamentoColombia.CUNDINAMARCA]: 'Cundinamarca',
  [DepartamentoColombia.ANTIOQUIA]: 'Antioquia',
  [DepartamentoColombia.VALLE_DEL_CAUCA]: 'Valle del Cauca',
  [DepartamentoColombia.ATLANTICO]: 'Atlántico',
  [DepartamentoColombia.BOLIVAR]: 'Bolívar',
  [DepartamentoColombia.SANTANDER]: 'Santander',
  [DepartamentoColombia.BOYACA]: 'Boyacá',
  [DepartamentoColombia.TOLIMA]: 'Tolima',
  [DepartamentoColombia.HUILA]: 'Huila'
}

/**
 * Labels para sectores
 */
export const SECTOR_LABELS: Record<SectorEmpresa, string> = {
  [SectorEmpresa.EDUCACION]: 'Educación',
  [SectorEmpresa.SALUD]: 'Salud',
  [SectorEmpresa.TRANSPORTE]: 'Transporte',
  [SectorEmpresa.SERVICIOS_PUBLICOS]: 'Servicios Públicos',
  [SectorEmpresa.GOBIERNO]: 'Gobierno',
  [SectorEmpresa.OTRO]: 'Otro'
}

// ============================================================================
// ENTIDAD DE DOMINIO - Read Model
// ============================================================================

/**
 * Entidad Empresa - Modelo de lectura (Query)
 * Representa la estructura completa de una empresa en el sistema
 */
export interface Empresa {
  readonly id: string
  readonly nit: string
  readonly nombre: string
  readonly razon_social: string
  readonly tipo: TipoEmpresa
  readonly sector: SectorEmpresa
  readonly activa: boolean

  // Ubicación
  readonly departamento: DepartamentoColombia
  readonly ciudad: string
  readonly direccion: string
  readonly codigo_dane_municipio?: string

  // Información de contacto
  readonly telefono: string
  readonly email: string

  // Representación legal
  readonly representante_legal?: string
  readonly cargo_representante?: string

  // Específico para EICE
  readonly servicios?: ServicioPublico[]
  readonly nuid?: string
  readonly nups?: string

  // Media
  readonly logotipo?: string | null  // Solo para escritura (deprecated, usar logotipo_url)
  readonly logotipo_url?: string | null  // URL del logotipo (lectura)

  // Licencias (solo lectura para Admin General, SuperAdmin puede modificar)
  readonly fecha_activacion_licencia?: string | null
  readonly fecha_vencimiento_licencia?: string | null
  readonly dias_licencia?: number
  readonly licencia_vigente?: boolean
  readonly dias_restantes_licencia?: number
  readonly estado_licencia?: 'VIGENTE' | 'POR_VENCER' | 'VENCIDA'

  // Configuración de días laborales
  readonly tipo_horario?: string
  readonly dias_laborales?: Record<string, boolean>
  readonly dias_laborales_config?: Record<string, boolean>
  readonly ajustar_pagos_primeros_dias?: boolean
  readonly dia_limite_pago_mes?: number
  
  // Configuración de rango de días de pago (25-30 del mes)
  readonly dia_inicio_rango_pago?: number
  readonly dia_fin_rango_pago?: number

  // Metadatos
  readonly created_at: string
  readonly updated_at: string
}

// ============================================================================
// DTOs - Data Transfer Objects
// ============================================================================

/**
 * DTO para crear una nueva empresa
 * Principio: Solo campos necesarios para creación
 */
export interface CreateEmpresaDTO {
  nit: string
  nombre: string
  razon_social: string
  tipo: TipoEmpresa
  sector: SectorEmpresa
  departamento: DepartamentoColombia
  ciudad: string
  direccion: string
  codigo_dane_municipio?: string
  telefono: string
  email: string
  representante_legal?: string
  cargo_representante?: string
  // Campos específicos EICE (condicionales)
  servicios?: ServicioPublico[]
  nuid?: string
  nups?: string
}

/**
 * DTO para actualizar empresa existente
 * Principio: Todos los campos son opcionales (actualización parcial)
 * Nota: nit, tipo, nuid, nups son readonly en backend
 */
export interface UpdateEmpresaDTO {
  nombre?: string
  razon_social?: string
  tipo?: TipoEmpresa
  sector?: SectorEmpresa
  departamento?: DepartamentoColombia
  ciudad?: string
  direccion?: string
  codigo_dane_municipio?: string
  telefono?: string
  email?: string
  sitio_web?: string
  representante_legal?: string
  cargo_representante?: string
  servicios?: ServicioPublico[]
  // Configuración de días laborales
  tipo_horario?: string
  dias_laborales?: Record<string, boolean>
  ajustar_pagos_primeros_dias?: boolean
  dia_limite_pago_mes?: number
  // Configuración de rango de días de pago (25-30 del mes)
  dia_inicio_rango_pago?: number
  dia_fin_rango_pago?: number
}

/**
 * DTO para respuesta de estadísticas
 */
export interface EmpresaEstadisticas {
  total_usuarios: number
  usuarios_activos: number
  usuarios_inactivos: number
  usuarios_pendientes: number
  ultimo_acceso: string | null
  fecha_registro: string
}

// ============================================================================
// RESPONSE WRAPPERS - Estructura de respuestas API
// ============================================================================

/**
 * Wrapper genérico para respuestas exitosas de la API
 */
export interface ApiSuccessResponse<T> {
  success: true
  message: string
  data: T
  estadisticas?: EmpresaEstadisticas
}

/**
 * Wrapper para respuestas de error de la API
 */
export interface ApiErrorResponse {
  success: false
  message: string
  errors?: Record<string, string[]>
  error_code?: string
  support_email?: string
}

/**
 * Union type para cualquier respuesta de la API
 */
export type ApiResponse<T> = ApiSuccessResponse<T> | ApiErrorResponse

// ============================================================================
// ABSTRACCIONES DE SERVICIOS - Dependency Inversion
// ============================================================================

/**
 * Contrato para servicio de lectura de empresas (Query)
 * Principio: Interface Segregation - Solo operaciones de lectura
 */
export interface IEmpresaReader {
  /**
   * Obtener información de la empresa del usuario autenticado
   */
  getEmpresa(): Promise<Empresa>

  /**
   * Obtener estadísticas de la empresa
   */
  getEstadisticas(): Promise<EmpresaEstadisticas>
}

/**
 * Contrato para servicio de escritura de empresas (Command)
 * Principio: Interface Segregation - Solo operaciones de escritura
 */
export interface IEmpresaWriter {
  /**
   * Actualizar información de la empresa
   */
  updateEmpresa(data: UpdateEmpresaDTO): Promise<Empresa>

  /**
   * Subir logotipo de la empresa
   */
  uploadLogo(file: File): Promise<string>
}

/**
 * Servicio completo combinando lectura y escritura
 * Para casos donde se necesita ambas capacidades
 */
export interface IEmpresaService extends IEmpresaReader, IEmpresaWriter {}

// ============================================================================
// ESTADOS DE UI
// ============================================================================

/**
 * Estados posibles de operaciones asíncronas
 */
export type LoadingState = 'idle' | 'loading' | 'success' | 'error'

/**
 * Estado de carga con datos
 */
export interface DataState<T> {
  data: T | null
  loading: boolean
  error: string | null
}

/**
 * Estado completo del módulo de empresas
 */
export interface EmpresaState {
  empresa: DataState<Empresa>
  estadisticas: DataState<EmpresaEstadisticas>
  uploadState: LoadingState
  updateState: LoadingState
}

// ============================================================================
// VALIDACIONES
// ============================================================================

/**
 * Resultado de validación
 */
export interface ValidationResult {
  isValid: boolean
  errors: Record<string, string>
}

/**
 * Estrategia de validación (Strategy Pattern)
 */
export interface IValidationStrategy {
  validate(data: CreateEmpresaDTO | UpdateEmpresaDTO): ValidationResult
}

// ============================================================================
// TYPE GUARDS
// ============================================================================

/**
 * Type guard para verificar si una respuesta es exitosa
 */
export function isSuccessResponse<T>(
  response: ApiResponse<T>
): response is ApiSuccessResponse<T> {
  return response.success === true
}

/**
 * Type guard para verificar si una respuesta es error
 */
export function isErrorResponse<T>(
  response: ApiResponse<T>
): response is ApiErrorResponse {
  return response.success === false
}

/**
 * Type guard para verificar tipo de empresa
 */
export function isEmpresaPublica(empresa: Empresa): boolean {
  return empresa.tipo === TipoEmpresa.PUBLICA
}

export function isEmpresaEICE(empresa: Empresa): boolean {
  return empresa.tipo === TipoEmpresa.EICE
}

/**
 * Alias para isEmpresaEICE (empresas privadas son EICE)
 */
export function isEmpresaPrivada(empresa: Empresa): boolean {
  return isEmpresaEICE(empresa)
}
