/**
 * Servicio para gestión de Ingresos Reconocidos (Documentos REC-YYYY-NNNN)
 * Sincronizado con backend: presupuestal/api/ingresos/reconocidos/
 */

import api from '@/services/api'
import type {
  IngresoReconocidoList,
  IngresoReconocido,
  ReconocerIngresoDTO,
  AnularReconocimientoDTO,
  FiltrosReconocimiento,
  CarteraResponse,
  ConsultarCarteraDTO,
  ModificarReconocimientoDTO,
  ModificarReconocimientoResponse,
  HistorialModificacionesResponse,
} from '../types'

const BASE_URL = '/presupuestal/ingresos/reconocidos'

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
 * Obtener lista de reconocimientos de ingresos
 */
export const getReconocimientos = async (
  filtros?: FiltrosReconocimiento
): Promise<IngresoReconocidoList[]> => {
  const params = new URLSearchParams()
  if (filtros?.vigencia) params.append('vigencia', filtros.vigencia.toString())
  if (filtros?.estado) params.append('estado', filtros.estado)
  if (filtros?.rubro_id) params.append('rubro_id', filtros.rubro_id.toString())
  if (filtros?.tercero_nit) params.append('tercero_nit', filtros.tercero_nit)
  if (filtros?.vencidos !== undefined) params.append('vencidos', filtros.vencidos.toString())
  if (filtros?.fecha_desde) params.append('fecha_desde', filtros.fecha_desde)
  if (filtros?.fecha_hasta) params.append('fecha_hasta', filtros.fecha_hasta)

  const url = params.toString() ? `${BASE_URL}/?${params}` : `${BASE_URL}/`
  const response = await api.get<IngresoReconocidoList[] | PaginatedResponse<IngresoReconocidoList>>(url)
  return extractResults(response.data)
}

/**
 * Obtener detalle de un reconocimiento específico
 */
export const getReconocimientoById = async (id: number): Promise<IngresoReconocido> => {
  const response = await api.get<IngresoReconocido>(`${BASE_URL}/${id}/`)
  return response.data
}

/**
 * Reconocer nuevo ingreso (crear documento REC-YYYY-NNNN)
 */
export const reconocerIngreso = async (
  dto: ReconocerIngresoDTO
): Promise<IngresoReconocido> => {
  const response = await api.post<IngresoReconocido>(`${BASE_URL}/`, dto)
  return response.data
}

/**
 * Anular reconocimiento de ingreso
 */
export const anularReconocimiento = async (
  id: number,
  dto: AnularReconocimientoDTO
): Promise<IngresoReconocido> => {
  const response = await api.post<IngresoReconocido>(`${BASE_URL}/${id}/anular/`, dto)
  return response.data
}

/**
 * Consultar cartera con análisis de antigüedad
 */
export const getCartera = async (
  dto?: ConsultarCarteraDTO
): Promise<CarteraResponse> => {
  const params = new URLSearchParams()
  if (dto?.vigencia) params.append('vigencia', dto.vigencia.toString())
  if (dto?.rubro_id) params.append('rubro_id', dto.rubro_id.toString())
  if (dto?.tercero_nit) params.append('tercero_nit', dto.tercero_nit)
  if (dto?.solo_vencidos !== undefined)
    params.append('solo_vencidos', dto.solo_vencidos.toString())

  const url = params.toString()
    ? `${BASE_URL}/cartera/?${params}`
    : `${BASE_URL}/cartera/`
  const response = await api.get<CarteraResponse>(url)
  return response.data
}

/**
 * Obtener reconocimientos vencidos pendientes de recaudo
 */
export const getReconocimientosVencidos = async (): Promise<IngresoReconocidoList[]> => {
  const response = await api.get<IngresoReconocidoList[] | PaginatedResponse<IngresoReconocidoList>>(`${BASE_URL}/vencidos/`)
  return extractResults(response.data)
}

/**
 * Modificar valor de un reconocimiento (adición o reducción)
 * Mantiene historial completo de modificaciones
 */
export const modificarReconocimiento = async (
  id: number,
  dto: ModificarReconocimientoDTO
): Promise<ModificarReconocimientoResponse> => {
  const response = await api.post<ModificarReconocimientoResponse>(
    `${BASE_URL}/${id}/modificar/`,
    dto
  )
  return response.data
}

/**
 * Obtener historial de modificaciones de un reconocimiento
 */
export const getHistorialModificaciones = async (
  id: number
): Promise<HistorialModificacionesResponse> => {
  const response = await api.get<HistorialModificacionesResponse>(
    `${BASE_URL}/${id}/historial_modificaciones/`
  )
  return response.data
}
