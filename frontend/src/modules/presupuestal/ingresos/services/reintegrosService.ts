/**
 * Servicio para gestión de Reintegros de Ingresos (Documentos REI-YYYY-NNNN)
 * Sincronizado con backend: presupuestal/api/ingresos/reintegros/
 */

import api from '@/services/api'
import type {
  ReintegroIngreso,
  ReintegroIngresoDetalle,
  FiltrosReintegro,
  CrearReintegroData,
  AprobarReintegroData,
  PagarReintegroData,
  RechazarReintegroData,
} from '../types/reintegro.types'

const BASE_URL = '/presupuestal/ingresos/reintegros'

interface PaginatedResponse<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

function extractResults<T>(data: T[] | PaginatedResponse<T>): T[] {
  if (Array.isArray(data)) return data
  if (data && 'results' in data && Array.isArray(data.results)) return data.results
  return []
}

export const getReintegros = async (filtros?: FiltrosReintegro): Promise<ReintegroIngreso[]> => {
  const params = new URLSearchParams()
  if (filtros?.estado) params.append('estado', filtros.estado)
  if (filtros?.motivo) params.append('motivo', filtros.motivo)
  if (filtros?.vigencia_id) params.append('vigencia_id', filtros.vigencia_id.toString())
  if (filtros?.recaudo_id) params.append('recaudo_id', filtros.recaudo_id.toString())
  if (filtros?.beneficiario_id) params.append('beneficiario_id', filtros.beneficiario_id.toString())
  if (filtros?.fecha_desde) params.append('fecha_desde', filtros.fecha_desde)
  if (filtros?.fecha_hasta) params.append('fecha_hasta', filtros.fecha_hasta)

  const url = params.toString() ? `${BASE_URL}/?${params}` : `${BASE_URL}/`
  const response = await api.get<ReintegroIngreso[] | PaginatedResponse<ReintegroIngreso>>(url)
  return extractResults(response.data)
}

export const getReintegroById = async (id: number): Promise<ReintegroIngresoDetalle> => {
  const response = await api.get<ReintegroIngresoDetalle>(`${BASE_URL}/${id}/`)
  return response.data
}

export const crearReintegro = async (data: CrearReintegroData): Promise<ReintegroIngresoDetalle> => {
  const response = await api.post<ReintegroIngresoDetalle>(`${BASE_URL}/`, data)
  return response.data
}

export const aprobarReintegro = async (
  id: number,
  data: AprobarReintegroData
): Promise<ReintegroIngresoDetalle> => {
  const response = await api.post<ReintegroIngresoDetalle>(`${BASE_URL}/${id}/aprobar/`, data)
  return response.data
}

export const pagarReintegro = async (
  id: number,
  data: PagarReintegroData
): Promise<ReintegroIngresoDetalle> => {
  const response = await api.post<ReintegroIngresoDetalle>(`${BASE_URL}/${id}/pagar/`, data)
  return response.data
}

export const rechazarReintegro = async (
  id: number,
  data: RechazarReintegroData
): Promise<ReintegroIngresoDetalle> => {
  const response = await api.post<ReintegroIngresoDetalle>(`${BASE_URL}/${id}/rechazar/`, data)
  return response.data
}

export const anularReintegro = async (
  id: number,
  data: RechazarReintegroData
): Promise<ReintegroIngresoDetalle> => {
  const response = await api.post<ReintegroIngresoDetalle>(`${BASE_URL}/${id}/anular/`, data)
  return response.data
}
