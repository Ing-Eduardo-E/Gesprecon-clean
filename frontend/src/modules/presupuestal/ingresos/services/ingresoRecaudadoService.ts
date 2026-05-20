/**
 * Servicio para gestión de Ingresos Recaudados (Documentos RCA-YYYY-NNNN)
 * Sincronizado con backend: presupuestal/api/ingresos/recaudos/
 */

import api from '@/services/api'
import type {
  IngresoRecaudadoList,
  IngresoRecaudado,
  RegistrarRecaudoDTO,
  AnularRecaudoDTO,
  ConciliarRecaudoDTO,
  FiltrosRecaudo,
} from '../types'

const BASE_URL = '/presupuestal/ingresos/recaudos'

// Tipo para respuesta paginada de DRF
interface PaginatedResponse<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

// Helper para extraer datos de respuesta paginada o array directo
function extractResults<T>(data: T[] | PaginatedResponse<T>): T[] {
  if (Array.isArray(data)) {
    return data
  }
  if (data && 'results' in data && Array.isArray(data.results)) {
    return data.results
  }
  return []
}

/**
 * Obtener lista de recaudos de ingresos
 */
export const getRecaudos = async (
  filtros?: FiltrosRecaudo
): Promise<IngresoRecaudadoList[]> => {
  const params = new URLSearchParams()
  if (filtros?.estado) params.append('estado', filtros.estado)
  if (filtros?.reconocimiento_id)
    params.append('reconocimiento_id', filtros.reconocimiento_id.toString())
  if (filtros?.medio_pago) params.append('medio_pago', filtros.medio_pago)
  if (filtros?.sin_conciliar !== undefined)
    params.append('sin_conciliar', filtros.sin_conciliar.toString())
  if (filtros?.fecha_desde) params.append('fecha_desde', filtros.fecha_desde)
  if (filtros?.fecha_hasta) params.append('fecha_hasta', filtros.fecha_hasta)

  const url = params.toString() ? `${BASE_URL}/?${params}` : `${BASE_URL}/`
  const response = await api.get<IngresoRecaudadoList[] | PaginatedResponse<IngresoRecaudadoList>>(url)
  return extractResults(response.data)
}

/**
 * Obtener detalle de un recaudo específico
 */
export const getRecaudoById = async (id: number): Promise<IngresoRecaudado> => {
  const response = await api.get<IngresoRecaudado>(`${BASE_URL}/${id}/`)
  return response.data
}

/**
 * Registrar nuevo recaudo (crear documento RCA-YYYY-NNNN)
 */
export const registrarRecaudo = async (
  dto: RegistrarRecaudoDTO
): Promise<IngresoRecaudado> => {
  const response = await api.post<IngresoRecaudado>(`${BASE_URL}/`, dto)
  return response.data
}

/**
 * Anular recaudo de ingreso
 */
export const anularRecaudo = async (
  id: number,
  dto: AnularRecaudoDTO
): Promise<IngresoRecaudado> => {
  const response = await api.post<IngresoRecaudado>(
    `${BASE_URL}/${id}/anular/`,
    dto
  )
  return response.data
}

/**
 * Conciliar recaudo con extracto bancario
 */
export const conciliarRecaudo = async (
  id: number,
  dto: ConciliarRecaudoDTO
): Promise<IngresoRecaudado> => {
  const response = await api.post<IngresoRecaudado>(
    `${BASE_URL}/${id}/conciliar/`,
    dto
  )
  return response.data
}

/**
 * Obtener recaudos sin conciliar (pendientes de conciliación bancaria)
 */
export const getRecaudosSinConciliar = async (): Promise<IngresoRecaudadoList[]> => {
  const response = await api.get<IngresoRecaudadoList[] | PaginatedResponse<IngresoRecaudadoList>>(
    `${BASE_URL}/sin-conciliar/`
  )
  return extractResults(response.data)
}
