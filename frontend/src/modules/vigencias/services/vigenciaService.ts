/**
 * Service - Vigencias Fiscales
 * Sistema GESPRECON - Frontend
 *
 * Servicio para comunicación con la API de vigencias
 */

import type {
  Vigencia,
  CrearVigenciaFuturaDTO,
  CrearVigenciaHistoricaDTO,
  CerrarVigenciaDTO,
  PreviewCierreResponse,
} from '../types/vigencia.types'
import api from '@/services/api'

// ============================================================================
// ERRORES PERSONALIZADOS
// ============================================================================

export class VigenciaServiceError extends Error {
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
    this.name = 'VigenciaServiceError'
    this.statusCode = statusCode
    this.errorCode = errorCode
    this.errors = errors
  }
}

export class VigenciaAuthError extends VigenciaServiceError {
  constructor() {
    super('Su sesión ha expirado. Por favor, inicie sesión nuevamente.', 401, 'AUTH_REQUIRED')
    this.name = 'VigenciaAuthError'
  }
}

// ============================================================================
// SERVICIO
// ============================================================================

export const vigenciaService = {
  /**
   * Listar vigencias de una empresa
   */
  async listarPorEmpresa(
    empresaId: number,
    filtros?: { incluir_cerradas?: boolean; incluir_futuras?: boolean }
  ): Promise<Vigencia[]> {
    const response = await api.get<{ data: Vigencia[] }>(
      `/vigencias/empresa/${empresaId}/`,
      filtros ? { params: filtros } : undefined
    )
    return response.data.data
  },

  /**
   * Crear vigencia futura
   */
  async crearVigenciaFutura(dto: CrearVigenciaFuturaDTO): Promise<Vigencia> {
    const response = await api.post<{ data: Vigencia }>('/vigencias/futura/', dto)
    return response.data.data
  },

  /**
   * Crear vigencia histórica
   */
  async crearVigenciaHistorica(dto: CrearVigenciaHistoricaDTO): Promise<Vigencia> {
    const response = await api.post<{ data: Vigencia }>('/vigencias/historica/', dto)
    return response.data.data
  },

  /**
   * Cerrar vigencia
   */
  async cerrarVigencia(vigenciaId: number, dto: CerrarVigenciaDTO): Promise<Vigencia> {
    const response = await api.post<{ data: Vigencia }>(`/vigencias/${vigenciaId}/cerrar/`, dto)
    return response.data.data
  },

  /**
   * Activar vigencia futura
   */
  async activarVigencia(vigenciaId: number): Promise<Vigencia> {
    const response = await api.post<{ data: Vigencia }>(`/vigencias/${vigenciaId}/activar/`, {})
    return response.data.data
  },

  /**
   * Preview de cierre: RPs con saldo → Reservas, OPs causadas → CxP
   */
  async previewCierre(vigenciaId: number): Promise<PreviewCierreResponse> {
    const response = await api.get<PreviewCierreResponse>(`/vigencias/${vigenciaId}/preview-cierre/`)
    return response.data
  }
}

// Type export para testing/mocking
export type VigenciaService = typeof vigenciaService
