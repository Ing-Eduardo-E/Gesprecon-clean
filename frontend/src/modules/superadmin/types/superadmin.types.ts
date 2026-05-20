/**
 * Tipos para el módulo SuperAdmin
 * Sistema GESPRECON - Clean Architecture
 *
 * Principios aplicados:
 * - Interface Segregation: Interfaces específicas por caso de uso
 * - Single Responsibility: Cada tipo tiene una única razón de cambio
 * - Reutilización: Extiende tipos de gestion-empresas donde es posible
 */

import type {
  Empresa,
  TipoEmpresa,
  DepartamentoColombia,
  ServicioPublico,
  CreateEmpresaDTO,
  UpdateEmpresaDTO,
  ApiSuccessResponse,
  ApiErrorResponse
} from '@/modules/gestion-empresas/types/empresa.types'

// Re-export para conveniencia
export type { TipoEmpresa, DepartamentoColombia, ServicioPublico }

// ============================================================================
// EMPRESA CON ESTADÍSTICAS (para listado SuperAdmin)
// ============================================================================

/**
 * Empresa con estadísticas adicionales para SuperAdmin
 * Extiende la entidad base con métricas del sistema
 */
export interface EmpresaConEstadisticas extends Empresa {
  readonly total_usuarios: number
  readonly usuarios_activos: number
  readonly vigencias_count: number
  readonly ultimo_acceso: string | null
  readonly licencia: {
    fecha_activacion: string | null
    fecha_vencimiento: string | null
    dias_licencia: number
    licencia_vigente: boolean
    dias_restantes: number
    estado: 'VIGENTE' | 'POR_VENCER' | 'CRITICA' | 'VENCIDA'
  }
}

// ============================================================================
// ESTADÍSTICAS GLOBALES DEL SISTEMA
// ============================================================================

/**
 * Estadísticas globales del sistema para dashboard SuperAdmin
 */
export interface EstadisticasGlobales {
  total_empresas: number
  empresas_activas: number
  empresas_inactivas: number
  total_usuarios: number
  usuarios_activos: number
  vigencias_activas: number
  nuevas_empresas_mes: number
}

// ============================================================================
// FILTROS Y BÚSQUEDA
// ============================================================================

/**
 * Filtros para listado de empresas
 */
export interface EmpresasFiltros {
  tipo?: TipoEmpresa
  departamento?: DepartamentoColombia
  activa?: boolean
  search?: string
}

/**
 * Ordenamiento de empresas
 */
export type EmpresasOrdenamiento = 'nombre' | 'created_at' | 'nit' | '-nombre' | '-created_at' | '-nit'

/**
 * Parámetros de paginación
 */
export interface PaginacionParams {
  page?: number
  page_size?: number
  ordering?: EmpresasOrdenamiento
}

/**
 * Respuesta paginada
 */
export interface PaginatedResponse<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

// ============================================================================
// DTOs ESPECÍFICOS DE SUPERADMIN
// ============================================================================

/**
 * DTO para crear empresa desde SuperAdmin
 * Incluye creación de admin y vigencia inicial
 */
export interface CrearEmpresaSuperAdminDTO extends CreateEmpresaDTO {
  // Datos del usuario admin
  admin_email: string
  admin_first_name: string
  admin_last_name: string

  // Configuración inicial
  crear_vigencia_inicial?: boolean
  anio_vigencia_inicial?: number

  // Imagen corporativa
  logotipo?: File | null
}

/**
 * DTO para editar empresa desde SuperAdmin
 * Permite cambiar estado y configuraciones adicionales
 */
export interface EditarEmpresaSuperAdminDTO extends UpdateEmpresaDTO {
  activa?: boolean
  logotipo?: File | null
}

/**
 * DTO para toggle de estado de empresa
 */
export interface ToggleEstadoEmpresaDTO {
  empresa_id: string
  razon?: string
}

/**
 * DTO para gestionar licencia de empresa
 */
export interface GestionarLicenciaDTO {
  dias_licencia: number
  fecha_inicio?: string
  motivo?: string
}

// ============================================================================
// RESPONSE TYPES ESPECÍFICOS
// ============================================================================

/**
 * Respuesta al listar todas las empresas
 */
export type ListarEmpresasResponse = ApiSuccessResponse<EmpresaConEstadisticas[]>

/**
 * Respuesta al crear empresa
 */
export type CrearEmpresaResponse = ApiSuccessResponse<{
  empresa: Empresa
  admin: {
    id: string
    email: string
    nombre_completo: string
  }
  vigencia?: {
    id: string
    anio: number
  }
}>

/**
 * Respuesta al editar empresa (devuelve solo Empresa básica, no con estadísticas)
 */
export type EditarEmpresaResponse = ApiSuccessResponse<EmpresaConEstadisticas>

/**
 * Respuesta de estadísticas globales
 */
export type EstadisticasGlobalesResponse = ApiSuccessResponse<EstadisticasGlobales>

/**
 * Respuesta de toggle estado
 */
export type ToggleEstadoResponse = ApiSuccessResponse<{
  empresa_id: string
  activa: boolean
  mensaje: string
}>

/**
 * Respuesta de gestión de licencia
 */
export type GestionarLicenciaResponse = ApiSuccessResponse<{
  empresa_id: string
  nombre: string
  dias_licencia: number
  fecha_activacion_licencia: string
  fecha_vencimiento_licencia: string
  licencia_vigente: boolean
  dias_restantes: number
  estado_licencia: 'VIGENTE' | 'POR_VENCER' | 'CRITICA' | 'VENCIDA'
  motivo: string | null
  gestionado_por: string
  fecha_gestion: string
}>

// ============================================================================
// TIPOS DE ERROR
// ============================================================================

/**
 * Errores específicos de SuperAdmin
 */
export type SuperAdminErrorCode =
  | 'EMPRESA_NO_ENCONTRADA'
  | 'EMPRESA_YA_EXISTE'
  | 'ADMIN_YA_EXISTE'
  | 'SIN_PERMISOS_SUPERADMIN'
  | 'ERROR_CREAR_VIGENCIA'
  | 'ERROR_CREAR_ADMIN'

/**
 * Error de SuperAdmin con código específico
 */
export interface SuperAdminError extends ApiErrorResponse {
  error_code: SuperAdminErrorCode
}

// ============================================================================
// TYPE GUARDS
// ============================================================================

/**
 * Verifica si es una respuesta exitosa
 */
export function isSuccessResponse<T>(
  response: ApiSuccessResponse<T> | ApiErrorResponse
): response is ApiSuccessResponse<T> {
  return response.success === true
}

/**
 * Verifica si es una respuesta de error
 */
export function isErrorResponse(
  response: ApiSuccessResponse<unknown> | ApiErrorResponse
): response is ApiErrorResponse {
  return response.success === false
}

/**
 * Verifica si una empresa tiene estadísticas
 */
export function esEmpresaConEstadisticas(
  empresa: Empresa | EmpresaConEstadisticas
): empresa is EmpresaConEstadisticas {
  return 'total_usuarios' in empresa && 'usuarios_activos' in empresa
}

// ============================================================================
// GESTIÓN DE ADMINISTRADORES DE EMPRESAS
// ============================================================================

/**
 * Información básica de un rol
 */
export interface RolInfo {
  id: string
  codigo: string
  nombre: string
}

/**
 * Información básica de una empresa para administradores
 */
export interface EmpresaInfoAdmin {
  id: string
  nombre: string
  nit: string
  tipo: TipoEmpresa
  departamento: DepartamentoColombia
  activa: boolean
}

/**
 * Usuario administrador de empresa con información completa
 */
export interface UsuarioAdmin {
  id: string
  email: string
  first_name: string
  last_name: string
  nombre_completo: string
  telefono?: string
  is_active: boolean
  is_first_login: boolean
  date_joined: string
  last_login: string | null
  created_at: string
  updated_at: string
  estado_activacion: 'activo' | 'pendiente' | 'expirado'
  empresa_info: EmpresaInfoAdmin | null
  rol_info: RolInfo | null
  creado_por_info: {
    id: string
    email: string
    nombre: string
  } | null
}

/**
 * Filtros para listado de administradores
 */
export interface UsuariosAdminFiltros {
  empresa_id?: string
  empresa_nombre?: string
  activo?: boolean
  search?: string
  departamento?: DepartamentoColombia
  tipo_empresa?: TipoEmpresa
  ordering?: string
}

/**
 * DTO para toggle estado de administrador
 */
export interface ToggleEstadoAdminDTO {
  motivo: string
}

/**
 * DTO para cambiar email de administrador
 */
export interface CambiarEmailAdminDTO {
  nuevo_email: string
  motivo: string
}

/**
 * Estadísticas de administradores del sistema
 */
export interface EstadisticasAdmins {
  total_admins: number
  admins_activos: number
  admins_inactivos: number
  admins_sin_login: number
  porcentaje_activos: number
  admins_por_empresa: Array<{
    empresa__nombre: string
    empresa__id: string
    total: number
    activos: number
  }>
  ultimo_admin_creado: {
    email: string
    fecha: string
    empresa: string | null
  } | null
}

// ============================================================================
// RESPONSE TYPES PARA ADMINISTRADORES
// ============================================================================

/**
 * Respuesta al listar administradores
 */
export type ListarAdministradoresResponse = ApiSuccessResponse<{
  usuarios: UsuarioAdmin[]
  total: number
  filtros_aplicados: UsuariosAdminFiltros
}>

/**
 * Respuesta al obtener administradores de una empresa
 */
export type AdministradoresPorEmpresaResponse = ApiSuccessResponse<UsuarioAdmin[]>

/**
 * Respuesta al toggle de estado de administrador
 */
export type ToggleEstadoAdminResponse = ApiSuccessResponse<{
  usuario_id: string
  email: string
  nombre_completo: string
  is_active: boolean
  empresa: {
    id: string
    nombre: string
  } | null
  mensaje: string
  motivo: string
  modificado_por: string
  fecha_modificacion: string
}>

/**
 * Respuesta al cambiar email de administrador
 */
export type CambiarEmailAdminResponse = ApiSuccessResponse<{
  usuario_id: string
  email_anterior: string
  email_nuevo: string
  nombre_completo: string
  empresa: {
    id: string
    nombre: string
  } | null
  mensaje: string
  motivo: string
  modificado_por: string
  fecha_modificacion: string
  notificacion_enviada: boolean
  notificacion_mensaje: string
}>

/**
 * Respuesta de estadísticas de administradores
 */
export type EstadisticasAdminsResponse = ApiSuccessResponse<EstadisticasAdmins>
