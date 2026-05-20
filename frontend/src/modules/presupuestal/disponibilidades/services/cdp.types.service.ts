/**
 * Tipos e interfaces comunes para servicios CDP
 */

import { logger } from '@/utils/logger'

// Tipo para respuestas paginadas de la API
export interface PaginatedResponse<T> {
  count: number
  next?: string
  previous?: string
  results: T[]
}

// Tipo para estadísticas de CDPs
export interface EstadisticasCDPResponse {
  total_cdps: number
  total_valor: number
  por_estado: Record<string, { cantidad: number; valor: number }>
  por_tipo_operacion: Record<string, { cantidad: number; valor: number }>
}

// Tipo para verificación de disponibilidad
export interface VerificarDisponibilidadResponse {
  disponible: boolean
  valor_requerido: number
  valor_disponible: number
  mensaje: string
  disponibilidad: {
    rubro_codigo: string
    rubro_nombre: string
    valor_inicial: number
    valor_adicionado: number
    valor_reducido: number
    valor_actual: number
    valor_comprometido: number
    valor_obligado: number
    valor_disponible: number
  }
}

// Parámetros para listar CDPs
export interface ListarCDPsParams {
  page?: number
  page_size?: number
  search?: string
  estado?: string
  rubro_presupuestal_id?: number
  fecha_inicio?: string
  fecha_fin?: string
  tipo_operacion?: string
  vigencia?: number
  beneficiario?: string
  aprobado_por?: number
}

// Parámetros para estadísticas
export interface EstadisticasParams {
  fecha_inicio?: string
  fecha_fin?: string
  vigencia?: number
}

// URL base para la API
export const API_BASE_URL = 'presupuestal/disponibilidades'

/**
 * Función auxiliar para hacer peticiones HTTP con manejo de errores
 */
export async function apiRequest<T>(url: string, options: RequestInit = {}): Promise<T> {
  const defaultHeaders: Record<string, string> = {
    'Content-Type': 'application/json',
    'Accept': 'application/json'
  }
  
  // Agregar token de autenticación si existe - patrón multi-ubicación GESPRECON
  const token = localStorage.getItem('accessToken') || 
                localStorage.getItem('access_token') || 
                localStorage.getItem('token') ||
                sessionStorage.getItem('accessToken') ||
                sessionStorage.getItem('access_token') ||
                sessionStorage.getItem('token')
  if (token) {
    defaultHeaders['Authorization'] = `Bearer ${token}`
  }
  
  const config: RequestInit = {
    ...options,
    headers: {
      ...defaultHeaders,
      ...options.headers,
    },
  }
  
  try {
    logger.debug(`🔄 API Request: ${config.method || 'GET'} ${url}`)
    const response = await fetch(url, config)
    
    if (!response.ok) {
      const errorText = await response.text()
      let errorData
      try {
        errorData = JSON.parse(errorText)
      } catch {
        errorData = { detail: errorText || response.statusText }
      }
      
      logger.error(`❌ API Error ${response.status}:`, errorData)
      
      const error = new Error(errorData.detail || `Error ${response.status}: ${response.statusText}`) as Error & { 
        status?: number
        data?: unknown 
      }
      error.status = response.status
      error.data = errorData
      
      throw error
    }
    
    // Manejar respuesta vacía
    const contentType = response.headers.get('content-type')
    if (!contentType || !contentType.includes('application/json')) {
      return {} as T
    }
    
    const data = await response.json()
    logger.debug(`✅ API Response:`, data)
    return data
    
  } catch (error) {
    if (error instanceof TypeError && error.message.includes('fetch')) {
      throw new Error('Error de conexión. Verifique su conexión a internet.')
    }
    throw error
  }
}