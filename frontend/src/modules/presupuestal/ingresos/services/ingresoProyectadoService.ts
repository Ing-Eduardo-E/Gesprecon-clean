/**
 * Servicio para gestión de Ingresos Proyectados
 * Sincronizado con backend: presupuestal/api/ingresos/proyectados/
 */

import api from '@/services/api'
import type {
  IngresoProyectadoList,
  IngresoProyectado,
  AjustarProyeccionDTO,
  TotalesProyeccionResponse,
  FiltrosProyeccion,
} from '../types'

const BASE_URL = '/presupuestal/ingresos/proyectados'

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
 * Obtener lista de proyecciones de ingresos
 */
export const getProyecciones = async (
  filtros?: FiltrosProyeccion
): Promise<IngresoProyectadoList[]> => {
  const params = new URLSearchParams()
  if (filtros?.vigencia_fiscal) params.append('vigencia', filtros.vigencia_fiscal.toString())
  if (filtros?.rubro_id) params.append('rubro_id', filtros.rubro_id.toString())
  if (filtros?.estado) params.append('estado', filtros.estado)

  const url = params.toString() ? `${BASE_URL}/?${params}` : `${BASE_URL}/`
  const response = await api.get<IngresoProyectadoList[] | PaginatedResponse<IngresoProyectadoList>>(url)
  return extractResults(response.data)
}

/**
 * Obtener detalle de una proyección específica
 */
export const getProyeccionById = async (id: number): Promise<IngresoProyectado> => {
  const response = await api.get<IngresoProyectado>(`${BASE_URL}/${id}/`)
  return response.data
}

/**
 * Obtener totales de proyecciones por vigencia
 */
export const getTotalesProyecciones = async (
  vigencia: number
): Promise<TotalesProyeccionResponse> => {
  const response = await api.get<TotalesProyeccionResponse>(
    `${BASE_URL}/totales/?vigencia=${vigencia}`
  )
  return response.data
}

/**
 * Ajustar proyección de ingreso (valor o rubro)
 */
export const ajustarProyeccion = async (
  id: number,
  dto: AjustarProyeccionDTO
): Promise<IngresoProyectado> => {
  const response = await api.post<IngresoProyectado>(`${BASE_URL}/${id}/ajustar/`, dto)
  return response.data
}

/**
 * Sincronizar rubros aprobados con proyecciones
 * Crea proyecciones desde rubros de ingresos tipo C aprobados
 */
export interface SincronizarRubrosResponse {
  success: boolean
  mensaje: string
  proyecciones_creadas: number
  proyecciones_actualizadas: number
  proyecciones_existentes: number
  rubros_procesados: number
  total_proyectado: string
  vigencia: number
  detalles: Array<{
    rubro: string
    nombre: string
    accion: 'CREADO' | 'ACTUALIZADO' | 'YA_EXISTE'
    valor: string
  }>
}

export const sincronizarRubros = async (
  vigencia: number
): Promise<SincronizarRubrosResponse> => {
  const response = await api.post<SincronizarRubrosResponse>(
    `${BASE_URL}/sincronizar-rubros/`,
    { vigencia }
  )
  return response.data
}
