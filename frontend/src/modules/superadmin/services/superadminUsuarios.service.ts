/**
 * Servicio de API para SuperAdmin - Gestión de Administradores de Empresas
 * Sistema GESPRECON - Clean Architecture
 *
 * Principios aplicados:
 * - Single Responsibility: Solo maneja comunicación con API de administradores
 * - Error Handling: Manejo robusto de errores
 * - Dependency Inversion: Implementa abstracciones
 */

import type {
  UsuarioAdmin,
  UsuariosAdminFiltros,
  ToggleEstadoAdminDTO,
  CambiarEmailAdminDTO,
  EstadisticasAdmins,
  ListarAdministradoresResponse,
  ToggleEstadoAdminResponse,
  CambiarEmailAdminResponse,
  EstadisticasAdminsResponse
} from '../types/superadmin.types'

// ============================================================================
// CONFIGURACIÓN
// ============================================================================

const API_CONFIG = {
  baseURL: '',  // Proxy de Vite maneja el ruteo
  endpoints: {
    administradores: '/api/superadmin/administradores/',
    porEmpresa: (empresaId: string) => `/api/superadmin/administradores/por_empresa/${empresaId}/`,
    estadisticas: '/api/superadmin/administradores/estadisticas/',
    toggleEstado: (usuarioId: string) => `/api/superadmin/administradores/${usuarioId}/toggle_estado/`,
    cambiarEmail: (usuarioId: string) => `/api/superadmin/administradores/${usuarioId}/cambiar_email/`
  }
} as const

// ============================================================================
// ERRORES PERSONALIZADOS
// ============================================================================

export class SuperAdminUsuariosApiError extends Error {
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
    this.name = 'SuperAdminUsuariosApiError'
    this.statusCode = statusCode
    this.errorCode = errorCode
    this.errors = errors
  }
}

export class SuperAdminUsuariosAuthError extends SuperAdminUsuariosApiError {
  constructor() {
    super('No tiene permisos de SuperAdmin', 403, 'SIN_PERMISOS_SUPERADMIN')
    this.name = 'SuperAdminUsuariosAuthError'
  }
}

// ============================================================================
// UTILIDADES
// ============================================================================

/**
 * Obtener token de autenticación
 */
function getAuthToken(): string | null {
  const token = localStorage.getItem('accessToken') || sessionStorage.getItem('accessToken')
  return token
}

/**
 * Construir headers con autenticación
 */
function buildHeaders(): HeadersInit {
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
 * Construir URL con query params
 */
function buildUrlWithParams(
  baseUrl: string,
  filtros?: UsuariosAdminFiltros
): string {
  const params = new URLSearchParams()

  if (filtros) {
    if (filtros.empresa_id) params.append('empresa_id', filtros.empresa_id)
    if (filtros.empresa_nombre) params.append('empresa_nombre', filtros.empresa_nombre)
    if (filtros.activo !== undefined) params.append('activo', String(filtros.activo))
    if (filtros.search) params.append('search', filtros.search)
    if (filtros.departamento) params.append('departamento', filtros.departamento)
    if (filtros.tipo_empresa) params.append('tipo_empresa', filtros.tipo_empresa)
    if (filtros.ordering) params.append('ordering', filtros.ordering)
  }

  const queryString = params.toString()
  return queryString ? `${baseUrl}?${queryString}` : baseUrl
}

/**
 * Tipo para ErrorDetail de Django REST Framework
 */
interface DRFErrorDetail {
  string?: string
  message?: string
}

/**
 * Tipo para errores de DRF (puede ser string, array de strings, o array de ErrorDetail)
 */
type DRFErrorValue = string | string[] | DRFErrorDetail[]

/**
 * Extraer mensaje de error de Django REST Framework
 * Maneja formatos como: {'campo': [ErrorDetail(...)]} o {'campo': ['mensaje']}
 */
function extractDRFErrorMessage(errors: Record<string, DRFErrorValue>): string | null {
  if (!errors || typeof errors !== 'object') return null

  // Iterar sobre los campos de error
  for (const [, messages] of Object.entries(errors)) {
    if (Array.isArray(messages) && messages.length > 0) {
      const firstMessage = messages[0]

      // Puede ser un string directo o un objeto ErrorDetail
      if (typeof firstMessage === 'string') {
        return firstMessage
      } else if (firstMessage && typeof firstMessage === 'object') {
        // ErrorDetail tiene una propiedad 'string' con el mensaje
        if ('string' in firstMessage) {
          return firstMessage.string as string
        }
        // O puede tener el mensaje directo
        if ('message' in firstMessage) {
          return firstMessage.message as string
        }
      }
    } else if (typeof messages === 'string') {
      return messages
    }
  }

  return null
}

/**
 * Tipo para datos de error de la API
 */
interface ApiErrorData {
  message?: string
  errors?: Record<string, DRFErrorValue>
  error_code?: string
  success?: boolean
  data?: unknown
  timestamp?: string
  [key: string]: unknown  // Para capturar campos de error de DRF
}

/**
 * Manejar errores de la API
 */
async function handleApiError(response: Response): Promise<never> {
  let errorData: ApiErrorData = {}

  try {
    errorData = await response.json()
  } catch {
    // Si no se puede parsear JSON, usar mensaje genérico
  }

  // Intentar extraer mensaje de diferentes fuentes
  let message = errorData.message

  // Si no hay message, intentar extraer de errores DRF
  if (!message && errorData.errors) {
    message = extractDRFErrorMessage(errorData.errors) ?? undefined
  }

  // Si aún no hay message, buscar en campos directos (formato DRF sin 'errors' wrapper)
  if (!message) {
    // Excluir campos conocidos que no son errores
    const knownFields = ['message', 'errors', 'error_code', 'success', 'data', 'timestamp']
    const possibleErrorFields = Object.keys(errorData).filter(k => !knownFields.includes(k))

    if (possibleErrorFields.length > 0) {
      const possibleErrors: Record<string, DRFErrorValue> = {}
      for (const field of possibleErrorFields) {
        const value = errorData[field]
        if (typeof value === 'string' || Array.isArray(value)) {
          possibleErrors[field] = value as DRFErrorValue
        }
      }
      message = extractDRFErrorMessage(possibleErrors) ?? undefined
    }
  }

  // Último recurso: mensaje genérico
  if (!message) {
    message = `Error ${response.status}: ${response.statusText}`
  }

  if (response.status === 401) {
    throw new SuperAdminUsuariosApiError(
      'Su sesión ha expirado. Por favor, inicie sesión nuevamente.',
      401,
      'AUTHENTICATION_REQUIRED'
    )
  }

  if (response.status === 403) {
    throw new SuperAdminUsuariosAuthError()
  }

  throw new SuperAdminUsuariosApiError(
    message,
    response.status,
    errorData.error_code,
    errorData.errors as Record<string, string[]> | undefined
  )
}

// ============================================================================
// SERVICIO
// ============================================================================

export const superAdminUsuariosService = {
  /**
   * Listar todos los administradores del sistema con filtros
   */
  async getAllAdministradores(
    filtros?: UsuariosAdminFiltros
  ): Promise<{ usuarios: UsuarioAdmin[]; total: number; filtros_aplicados: UsuariosAdminFiltros }> {
    const url = buildUrlWithParams(API_CONFIG.endpoints.administradores, filtros)

    const response = await fetch(url, {
      method: 'GET',
      headers: buildHeaders()
    })

    if (!response.ok) {
      await handleApiError(response)
    }

    const data: ListarAdministradoresResponse = await response.json()
    return data.data
  },

  /**
   * Obtener administradores de una empresa específica
   */
  async getAdministradoresPorEmpresa(
    empresaId: string,
    includeInactive: boolean = true
  ): Promise<UsuarioAdmin[]> {
    const url = `${API_CONFIG.endpoints.porEmpresa(empresaId)}?include_inactive=${includeInactive}`

    const response = await fetch(url, {
      method: 'GET',
      headers: buildHeaders()
    })

    if (!response.ok) {
      await handleApiError(response)
    }

    const data = await response.json()
    return data.data
  },

  /**
   * Obtener estadísticas globales de administradores
   */
  async getEstadisticasAdministradores(): Promise<EstadisticasAdmins> {
    const response = await fetch(API_CONFIG.endpoints.estadisticas, {
      method: 'GET',
      headers: buildHeaders()
    })

    if (!response.ok) {
      await handleApiError(response)
    }

    const data: EstadisticasAdminsResponse = await response.json()
    return data.data
  },

  /**
   * Activar o desactivar administrador
   */
  async toggleEstadoAdministrador(
    usuarioId: string,
    dto: ToggleEstadoAdminDTO
  ): Promise<ToggleEstadoAdminResponse['data']> {
    const response = await fetch(API_CONFIG.endpoints.toggleEstado(usuarioId), {
      method: 'PATCH',
      headers: buildHeaders(),
      body: JSON.stringify(dto)
    })

    if (!response.ok) {
      await handleApiError(response)
    }

    const data: ToggleEstadoAdminResponse = await response.json()
    return data.data
  },

  /**
   * Cambiar email de administrador
   */
  async cambiarEmailAdministrador(
    usuarioId: string,
    dto: CambiarEmailAdminDTO
  ): Promise<CambiarEmailAdminResponse['data']> {
    const response = await fetch(API_CONFIG.endpoints.cambiarEmail(usuarioId), {
      method: 'PATCH',
      headers: buildHeaders(),
      body: JSON.stringify(dto)
    })

    if (!response.ok) {
      await handleApiError(response)
    }

    const data: CambiarEmailAdminResponse = await response.json()
    return data.data
  }
}

// Type export para testing/mocking
export type SuperAdminUsuariosService = typeof superAdminUsuariosService
