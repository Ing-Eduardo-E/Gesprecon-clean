/**
 * Tipos globales del sistema GESPRECON
 * Tipos compartidos entre módulos
 */

// ============================================================================
// RESPUESTAS PAGINADAS
// ============================================================================

export interface PaginatedResponse<T> {
  results: T[]
  count: number
  next: string | null
  previous: string | null
  total_pages?: number
  current_page?: number
}

// ============================================================================
// CENTROS DE COSTOS
// ============================================================================

/** Centros de costos del sistema */
export type CentroCostos = 'ACU' | 'ALC' | 'ASE' | 'ADM' | 'GEN'

export interface CentroCostosInfo {
  codigo: CentroCostos
  nombre: string
  descripcion?: string
}

// ============================================================================
// USUARIO
// ============================================================================

export interface Usuario {
  id: number
  username: string
  email: string
  first_name: string
  last_name: string
  is_active: boolean
  is_staff: boolean
  is_superuser: boolean
  empresa?: number
  empresa_nombre?: string
  rol?: string
}

// ============================================================================
// EMPRESA
// ============================================================================

export interface Empresa {
  id: number
  nombre: string
  nit: string
  tipo_entidad: 'PUBLICA' | 'EICE'
  municipio?: string
  departamento?: string
  logo?: string
}

// ============================================================================
// VIGENCIA FISCAL
// ============================================================================

export interface VigenciaFiscal {
  id: number
  anio: number
  empresa: number
  estado: 'ACTIVA' | 'CERRADA'
  fecha_inicio: string
  fecha_fin: string
}

// ============================================================================
// TIPOS AUXILIARES
// ============================================================================

export interface ApiError {
  detail?: string
  message?: string
  errors?: Record<string, string[]>
}

export interface ApiResponse<T> {
  success: boolean
  data?: T
  message?: string
  errors?: Record<string, string[]>
}