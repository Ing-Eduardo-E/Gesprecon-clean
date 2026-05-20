/**
 * Servicio de API para SuperAdmin - Gestión de Empresas
 * Sistema GESPRECON - Clean Architecture
 *
 * Principios aplicados:
 * - Single Responsibility: Solo maneja comunicación con API SuperAdmin
 * - Error Handling: Manejo robusto de errores
 * - Dependency Inversion: Implementa abstracciones
 */

import type {
  EmpresaConEstadisticas,
  EstadisticasGlobales,
  CrearEmpresaSuperAdminDTO,
  EditarEmpresaSuperAdminDTO,
  EmpresasFiltros,
  PaginacionParams,
  ListarEmpresasResponse,
  CrearEmpresaResponse,
  EditarEmpresaResponse,
  EstadisticasGlobalesResponse,
  ToggleEstadoResponse,
  GestionarLicenciaDTO,
  GestionarLicenciaResponse
} from '../types/superadmin.types'
import { logger } from '@/utils/logger'

// ============================================================================
// CONFIGURACIÓN
// ============================================================================

const API_CONFIG = {
  baseURL: '',  // Proxy de Vite maneja el ruteo
  endpoints: {
    empresas: '/api/superadmin/empresas/',
    crear: '/api/superadmin/empresas/',
    editar: (id: string) => `/api/superadmin/empresas/${id}/`,
    toggleEstado: (id: string) => `/api/superadmin/empresas/${id}/toggle-estado/`,
    estadisticasGlobales: '/api/superadmin/empresas/estadisticas/',
    gestionarLicencia: (id: string) => `/api/superadmin/empresas/${id}/gestionar-licencia/`
  }
} as const

// ============================================================================
// ERRORES PERSONALIZADOS
// ============================================================================

export class SuperAdminApiError extends Error {
  constructor(
    message: string,
    public statusCode?: number,
    public errorCode?: string,
    public errors?: Record<string, string[]>
  ) {
    super(message)
    this.name = 'SuperAdminApiError'
  }
}

export class SuperAdminAuthError extends SuperAdminApiError {
  constructor() {
    super('No tiene permisos de SuperAdmin', 403, 'SIN_PERMISOS_SUPERADMIN')
    this.name = 'SuperAdminAuthError'
  }
}

// ============================================================================
// UTILIDADES
// ============================================================================

/**
 * Obtener token de autenticación
 * Busca en localStorage y sessionStorage (igual que authService)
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
  filtros?: EmpresasFiltros,
  paginacion?: PaginacionParams
): string {
  const params = new URLSearchParams()

  // Filtros
  if (filtros) {
    if (filtros.tipo) params.append('tipo', filtros.tipo)
    if (filtros.departamento) params.append('departamento', filtros.departamento)
    if (filtros.activa !== undefined) params.append('activa', String(filtros.activa))
    if (filtros.search) params.append('search', filtros.search)
  }

  // Paginación
  if (paginacion) {
    if (paginacion.page) params.append('page', String(paginacion.page))
    if (paginacion.page_size) params.append('page_size', String(paginacion.page_size))
    if (paginacion.ordering) params.append('ordering', paginacion.ordering)
  }

  const queryString = params.toString()
  return queryString ? `${baseUrl}?${queryString}` : baseUrl
}

/**
 * Manejar errores de la API
 */
async function handleApiError(response: Response): Promise<never> {
  let errorData: { message?: string; errors?: Record<string, string[]>; error_code?: string } = {}

  try {
    errorData = await response.json()
  } catch {
    // Si no se puede parsear JSON, usar mensaje genérico
  }

  const message = errorData.message || `Error ${response.status}: ${response.statusText}`

  if (response.status === 401) {
    throw new SuperAdminApiError(
      'Su sesión ha expirado. Por favor, inicie sesión nuevamente.',
      401,
      'AUTHENTICATION_REQUIRED'
    )
  }

  if (response.status === 403) {
    throw new SuperAdminAuthError()
  }

  throw new SuperAdminApiError(
    message,
    response.status,
    errorData.error_code,
    errorData.errors
  )
}

// ============================================================================
// SERVICIO
// ============================================================================

export const superAdminEmpresaService = {
  /**
   * Listar todas las empresas del sistema con estadísticas
   */
  async getAllEmpresas(
    filtros?: EmpresasFiltros,
    paginacion?: PaginacionParams
  ): Promise<EmpresaConEstadisticas[]> {
    const url = buildUrlWithParams(API_CONFIG.endpoints.empresas, filtros, paginacion)

    const response = await fetch(url, {
      method: 'GET',
      headers: buildHeaders()
    })

    if (!response.ok) {
      await handleApiError(response)
    }

    const data: ListarEmpresasResponse = await response.json()
    return data.data
  },

  /**
   * Crear nueva empresa (con admin y vigencia inicial)
   */
  async crearEmpresa(dto: CrearEmpresaSuperAdminDTO): Promise<CrearEmpresaResponse['data']> {
    const token = getAuthToken()
    let body: FormData | string
    let headers: HeadersInit

    // Si hay logotipo, usar FormData (multipart/form-data)
    if (dto.logotipo instanceof File) {
      const formData = new FormData()
      
      // Agregar archivo
      formData.append('logotipo', dto.logotipo)
      
      // Agregar resto de campos como JSON o individuales
      Object.entries(dto).forEach(([key, value]) => {
        if (key !== 'logotipo' && value !== undefined && value !== null) {
          if (Array.isArray(value)) {
            formData.append(key, JSON.stringify(value))
          } else if (typeof value === 'boolean') {
            formData.append(key, value.toString())
          } else {
            formData.append(key, String(value))
          }
        }
      })
      
      // DEBUG: Ver qué se está enviando (solo en desarrollo)
      if (import.meta.env.DEV) {
        const fdDebug: Record<string, FormDataEntryValue> = {}
        for (const [key, value] of formData.entries()) {
          fdDebug[key] = value
        }
        logger.debug('📤 Enviando FormData con logotipo:', fdDebug)
      }
      
      body = formData
      headers = {
        'Authorization': token ? `Bearer ${token}` : ''
      }
      // NO incluir Content-Type, fetch lo establece automáticamente con boundary
    } else {
      // Sin archivo, usar JSON normal
      const { logotipo: _logotipo, ...dtoWithoutFile } = dto
      if (import.meta.env.DEV) {
        logger.debug('📤 Enviando JSON sin logotipo:', dtoWithoutFile)
      }
      body = JSON.stringify(dtoWithoutFile)
      headers = buildHeaders()
    }

    const response = await fetch(API_CONFIG.endpoints.crear, {
      method: 'POST',
      headers,
      body
    })

    if (!response.ok) {
      await handleApiError(response)
    }

    const data: CrearEmpresaResponse = await response.json()
    return data.data
  },

  /**
   * Editar empresa existente
   */
  async editarEmpresa(
    empresaId: string,
    dto: EditarEmpresaSuperAdminDTO
  ): Promise<EmpresaConEstadisticas> {
    const token = getAuthToken()
    let body: FormData | string
    let headers: HeadersInit

    // Si hay logotipo, usar FormData (multipart/form-data)
    if (dto.logotipo instanceof File) {
      const formData = new FormData()
      
      // Agregar archivo
      formData.append('logotipo', dto.logotipo)
      
      // Agregar resto de campos
      Object.entries(dto).forEach(([key, value]) => {
        if (key !== 'logotipo' && value !== undefined && value !== null) {
          if (Array.isArray(value)) {
            formData.append(key, JSON.stringify(value))
          } else if (typeof value === 'boolean') {
            formData.append(key, value.toString())
          } else {
            formData.append(key, String(value))
          }
        }
      })
      
      body = formData
      headers = {
        'Authorization': token ? `Bearer ${token}` : ''
      }
    } else {
      // Sin archivo, usar JSON normal
      // eslint-disable-next-line @typescript-eslint/no-unused-vars
      const { logotipo: _logotipo, ...dtoWithoutFile } = dto
      body = JSON.stringify(dtoWithoutFile)
      headers = buildHeaders()
    }

    const response = await fetch(API_CONFIG.endpoints.editar(empresaId), {
      method: 'PATCH',  // Usar PATCH para actualización parcial
      headers,
      body
    })

    if (!response.ok) {
      await handleApiError(response)
    }

    const data: EditarEmpresaResponse = await response.json()
    return data.data
  },

  /**
   * Activar o desactivar empresa
   */
  async toggleEstado(
    empresaId: string,
    razon?: string
  ): Promise<{ empresa_id: string; activa: boolean; mensaje: string }> {
    const response = await fetch(API_CONFIG.endpoints.toggleEstado(empresaId), {
      method: 'PATCH',
      headers: buildHeaders(),
      body: JSON.stringify({ razon })
    })

    if (!response.ok) {
      await handleApiError(response)
    }

    const data: ToggleEstadoResponse = await response.json()
    return data.data
  },

  /**
   * Obtener estadísticas globales del sistema
   */
  async getEstadisticasGlobales(): Promise<EstadisticasGlobales> {
    const response = await fetch(API_CONFIG.endpoints.estadisticasGlobales, {
      method: 'GET',
      headers: buildHeaders()
    })

    if (!response.ok) {
      await handleApiError(response)
    }

    const data: EstadisticasGlobalesResponse = await response.json()
    return data.data
  },

  /**
   * Gestionar licencia de empresa (modificar período de licencia)
   */
  async gestionarLicencia(
    empresaId: string,
    dto: GestionarLicenciaDTO
  ): Promise<GestionarLicenciaResponse['data']> {
    const response = await fetch(API_CONFIG.endpoints.gestionarLicencia(empresaId), {
      method: 'PATCH',
      headers: buildHeaders(),
      body: JSON.stringify(dto)
    })

    if (!response.ok) {
      await handleApiError(response)
    }

    const data: GestionarLicenciaResponse = await response.json()
    return data.data
  }
}

// Type export para testing/mocking
export type SuperAdminEmpresaService = typeof superAdminEmpresaService
