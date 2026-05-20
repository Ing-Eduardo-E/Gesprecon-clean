/**
 * Servicio de API para Gestión de Empresas
 * Sistema GESPRECON - Clean Architecture
 *
 * Principios aplicados:
 * - Dependency Inversion: Implementa interfaces abstractas
 * - Single Responsibility: Solo maneja comunicación con API
 * - Error Handling: Manejo robusto de errores de red y API
 *
 * Capa de Infraestructura:
 * - Implementa IEmpresaService
 * - Maneja autenticación con JWT
 * - Transforma datos usando mappers
 */

import type {
  Empresa,
  UpdateEmpresaDTO,
  EmpresaEstadisticas,
  ApiResponse,
  IEmpresaService,
  ApiSuccessResponse,
  ApiErrorResponse
} from '../types/empresa.types'
import { mapApiDataToEntity } from '../domain/mappers/empresa.mapper'
import { EmpresaEntity } from '../domain/entities/Empresa.entity'
import api from '../../../services/api'
import axios from 'axios'

// ============================================================================
// CONFIGURACIÓN
// ============================================================================

/**
 * Configuración base para el servicio
 * baseURL vacío porque usamos proxy de Vite
 */
const API_CONFIG = {
  baseURL: '', // Proxy maneja el ruteo a localhost:8000
  endpoints: {
    empresa: '/api/empresa/',
    actualizar: '/api/empresa/actualizar/',
    subirLogo: '/api/empresa/subir_logo/',
    estadisticas: '/api/empresa/estadisticas/'
  }
} as const

// ============================================================================
// ERRORES PERSONALIZADOS
// ============================================================================

/**
 * Error base para errores de API
 */
export class ApiError extends Error {
  statusCode?: number
  errorCode?: string
  errors?: Record<string, string[]>

  constructor(
    message: string,
    statusCode?: number,
    errorCode?: string,
    errors?: Record<string, string[]>
  ) {
    super(message)
    this.name = 'ApiError'
    this.statusCode = statusCode
    this.errorCode = errorCode
    this.errors = errors
  }
}

/**
 * Error de autenticación (401)
 */
export class AuthenticationError extends ApiError {
  constructor(message: string = 'Su sesión ha expirado. Por favor, inicie sesión nuevamente.') {
    super(message, 401, 'AUTHENTICATION_REQUIRED')
    this.name = 'AuthenticationError'
  }
}

/**
 * Error de permisos (403)
 */
export class PermissionError extends ApiError {
  constructor(message: string = 'No tiene permisos para realizar esta acción') {
    super(message, 403, 'PERMISSION_DENIED')
    this.name = 'PermissionError'
  }
}

/**
 * Error de empresa inactiva
 */
export class InactiveEmpresaError extends ApiError {
  supportEmail?: string

  constructor(message: string, supportEmail?: string) {
    super(message, 403, 'EMPRESA_INACTIVA')
    this.name = 'InactiveEmpresaError'
    this.supportEmail = supportEmail
  }
}

// ============================================================================
// UTILIDADES
// ============================================================================

/**
 * Obtener token de autenticación
 */
function getAuthToken(): string | null {
  return localStorage.getItem('accessToken') || sessionStorage.getItem('accessToken')
}

/**
 * Crear headers para peticiones autenticadas
 */
function createAuthHeaders(): HeadersInit {
  const token = getAuthToken()
  const headers: HeadersInit = {
    'Content-Type': 'application/json'
  }

  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  return headers
}

/**
 * Crear headers para peticiones multipart (upload de archivos)
 */
function createMultipartHeaders(): HeadersInit {
  const token = getAuthToken()
  const headers: HeadersInit = {}

  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  // No establecer Content-Type para que el browser lo haga automáticamente
  // con el boundary correcto para multipart/form-data

  return headers
}

/**
 * Verificar si la respuesta es exitosa
 */
function isSuccessResponse<T>(
  response: ApiResponse<T>
): response is ApiSuccessResponse<T> {
  return response.success === true
}

/**
 * Manejar errores de respuesta de API
 */
function handleApiError(errorResponse: ApiErrorResponse): never {
  const { message, error_code, errors, support_email } = errorResponse

  // Error de empresa inactiva
  if (error_code === 'EMPRESA_INACTIVA') {
    throw new InactiveEmpresaError(message, support_email)
  }

  // Error con código específico
  if (error_code) {
    throw new ApiError(message, undefined, error_code, errors)
  }

  // Error genérico
  throw new ApiError(message, undefined, undefined, errors)
}

/**
 * Procesar respuesta de fetch
 */
async function processResponse<T>(response: Response): Promise<T> {
  // Verificar si la respuesta es HTML (error de proxy)
  const contentType = response.headers.get('content-type')
  if (contentType && contentType.includes('text/html')) {
    throw new ApiError(
      'Error de comunicación con el servidor. Verifique que el backend esté en ejecución.',
      response.status
    )
  }

  // Intentar parsear JSON
  let data: ApiResponse<T>
  try {
    data = await response.json()
  } catch {
    throw new ApiError(
      'Error al procesar respuesta del servidor',
      response.status
    )
  }

  // Manejar errores HTTP
  if (!response.ok) {
    if (response.status === 401) {
      throw new AuthenticationError()
    }
    if (response.status === 403) {
      throw new PermissionError(
        isSuccessResponse(data) ? 'Acceso denegado' : data.message
      )
    }
    if (!isSuccessResponse(data)) {
      handleApiError(data)
    }
    throw new ApiError('Error en la petición', response.status)
  }

  // Respuesta exitosa
  if (isSuccessResponse(data)) {
    return data.data
  }

  // Respuesta con success: false pero status 200 (edge case)
  handleApiError(data as ApiErrorResponse)
}

// ============================================================================
// IMPLEMENTACIÓN DEL SERVICIO
// ============================================================================

/**
 * Servicio de API para Empresas
 * Implementa IEmpresaService
 */
class EmpresaApiService implements IEmpresaService {
  // --------------------------------------------------------------------------
  // LECTURA (Query)
  // --------------------------------------------------------------------------

  /**
   * Obtener información de la empresa del usuario autenticado
   */
  async getEmpresa(): Promise<Empresa> {
    try {
      const response = await fetch(API_CONFIG.endpoints.empresa, {
        method: 'GET',
        headers: createAuthHeaders()
      })

      const data = await processResponse<Empresa>(response)
      return data
    } catch (error) {
      if (error instanceof ApiError) {
        throw error
      }
      throw new ApiError(
        'Error de red al obtener información de empresa. Verifique su conexión.'
      )
    }
  }

  /**
   * Obtener estadísticas de la empresa
   */
  async getEstadisticas(): Promise<EmpresaEstadisticas> {
    try {
      const response = await fetch(API_CONFIG.endpoints.estadisticas, {
        method: 'GET',
        headers: createAuthHeaders()
      })

      const data = await processResponse<EmpresaEstadisticas>(response)
      return data
    } catch (error) {
      if (error instanceof ApiError) {
        throw error
      }
      throw new ApiError(
        'Error de red al obtener estadísticas. Verifique su conexión.'
      )
    }
  }

  // --------------------------------------------------------------------------
  // ESCRITURA (Command)
  // --------------------------------------------------------------------------

  /**
   * Actualizar información de la empresa
   */
  async updateEmpresa(data: UpdateEmpresaDTO): Promise<Empresa> {
    try {
      const response = await api.put<{ success: boolean; data: Empresa }>(
        'empresa/actualizar/',
        data
      )
      return response.data.data
    } catch (error: unknown) {
      if (axios.isAxiosError(error)) {
        if (error.response?.status === 401) throw new AuthenticationError()
        if (error.response?.status === 403) throw new PermissionError()
        const data = error.response?.data as Record<string, string> | undefined
        const msg =
          data?.message ||
          data?.detail ||
          'Error al actualizar empresa. Verifique su conexión.'
        throw new ApiError(msg, error.response?.status)
      }
      throw new ApiError('Error al actualizar empresa. Verifique su conexión.')
    }
  }

  /**
   * Subir logotipo de la empresa
   */
  async uploadLogo(file: File): Promise<string> {
    try {
      const formData = new FormData()
      formData.append('logo', file)

      const response = await api.post<{ success: boolean; data: Empresa }>(
        'empresa/subir_logo/',
        formData
      )
      return response.data.data?.logotipo_url || ''
    } catch (error: unknown) {
      if (axios.isAxiosError(error)) {
        if (error.response?.status === 401) throw new AuthenticationError()
        if (error.response?.status === 403) throw new PermissionError()
        const data = error.response?.data as Record<string, string> | undefined
        const msg =
          data?.message ||
          data?.detail ||
          'Error de red al subir logotipo. Verifique su conexión.'
        throw new ApiError(msg, error.response?.status)
      }
      throw new ApiError('Error de red al subir logotipo. Verifique su conexión.')
    }
  }

  // --------------------------------------------------------------------------
  // UTILIDADES
  // --------------------------------------------------------------------------

  /**
   * Obtener empresa como entidad de dominio
   * Conveniencia para usar directamente la entidad
   */
  async getEmpresaEntity(): Promise<EmpresaEntity> {
    const data = await this.getEmpresa()
    return mapApiDataToEntity(data)
  }
}

// ============================================================================
// EXPORTACIONES
// ============================================================================

/**
 * Instancia singleton del servicio
 * Dependency Injection: Se puede reemplazar con mock para testing
 */
export const empresaService: IEmpresaService = new EmpresaApiService()

/**
 * Exportar clase para testing o instanciación personalizada
 */
export { EmpresaApiService }
