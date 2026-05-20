/**
 * Servicio para gestión de DRXC - Documentos de Recaudo por Clasificar
 * Sincronizado con backend: presupuestal/api/ingresos/drxc/
 */

import api from '@/services/api'
import type {
  DRXCList,
  DRXCDetail,
  CrearDRXCData,
  ClasificarDRXCData,
  AnularDRXCData,
  FiltrosDRXC,
  ResumenDRXC,
} from '../types'

const BASE_URL = '/presupuestal/ingresos/drxc'

interface PaginatedResponse<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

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
 * Listar DRXC con filtros opcionales
 */
export const getDRXCs = async (filtros?: FiltrosDRXC): Promise<DRXCList[]> => {
  const params = new URLSearchParams()
  if (filtros?.estado) params.append('estado', filtros.estado)
  if (filtros?.origen_recaudo) params.append('origen_recaudo', filtros.origen_recaudo)
  if (filtros?.fecha_desde) params.append('fecha_desde', filtros.fecha_desde)
  if (filtros?.fecha_hasta) params.append('fecha_hasta', filtros.fecha_hasta)
  if (filtros?.search) params.append('search', filtros.search)

  const url = params.toString() ? `${BASE_URL}/?${params}` : `${BASE_URL}/`
  const response = await api.get<DRXCList[] | PaginatedResponse<DRXCList>>(url)
  return extractResults(response.data)
}

/**
 * Obtener detalle de un DRXC (incluye clasificaciones)
 */
export const getDRXCById = async (id: number): Promise<DRXCDetail> => {
  const response = await api.get<DRXCDetail>(`${BASE_URL}/${id}/`)
  return response.data
}

/**
 * Crear nuevo DRXC
 */
export const crearDRXC = async (data: CrearDRXCData): Promise<DRXCDetail> => {
  const response = await api.post<DRXCDetail>(`${BASE_URL}/`, data)
  return response.data
}

/**
 * Clasificar un DRXC (vincular a rubro de ingreso)
 */
export const clasificarDRXC = async (
  id: number,
  data: ClasificarDRXCData
): Promise<DRXCDetail> => {
  const response = await api.post<DRXCDetail>(`${BASE_URL}/${id}/clasificar/`, data)
  return response.data
}

/**
 * Anular un DRXC
 */
export const anularDRXC = async (
  id: number,
  data: AnularDRXCData
): Promise<DRXCDetail> => {
  const response = await api.post<DRXCDetail>(`${BASE_URL}/${id}/anular/`, data)
  return response.data
}

/**
 * Obtener resumen estadístico de DRXC
 */
export const getResumenDRXC = async (): Promise<ResumenDRXC> => {
  const response = await api.get<ResumenDRXC>(`${BASE_URL}/resumen/`)
  return response.data
}
