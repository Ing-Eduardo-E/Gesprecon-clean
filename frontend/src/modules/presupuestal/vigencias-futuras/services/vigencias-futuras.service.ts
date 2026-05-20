/**
 * Servicio API para Vigencias Futuras Presupuestales
 * Consume endpoints REST del backend: presupuestal/vigencias-futuras/
 */
import api from '@/services/api'
import type {
  AutorizacionVigenciaFuturaDetalle,
  VigenciasFuturasListResponse,
  ResumenVigenciasFuturas,
  FiltrosVigenciasFuturas,
  CrearVigenciaFuturaData,
  AprobarVigenciaFuturaData,
  AnularVigenciaFuturaData,
} from '../types/vigencia-futura.types'

const API_BASE = 'presupuestal/vigencias-futuras'

export const vigenciasFuturasService = {
  async listar(filtros: FiltrosVigenciasFuturas = {}): Promise<VigenciasFuturasListResponse> {
    const params = new URLSearchParams()

    if (filtros.tipo) params.append('tipo', filtros.tipo)
    if (filtros.estado) params.append('estado', filtros.estado)
    if (filtros.vigencia_solicitud) params.append('vigencia_solicitud', filtros.vigencia_solicitud.toString())
    if (filtros.search) params.append('search', filtros.search)
    if (filtros.page) params.append('page', filtros.page.toString())
    if (filtros.page_size) params.append('page_size', filtros.page_size.toString())

    const response = await api.get<VigenciasFuturasListResponse>(`${API_BASE}/?${params.toString()}`)
    return response.data
  },

  async obtenerPorId(id: number): Promise<AutorizacionVigenciaFuturaDetalle> {
    const response = await api.get<AutorizacionVigenciaFuturaDetalle>(`${API_BASE}/${id}/`)
    return response.data
  },

  async crear(data: CrearVigenciaFuturaData): Promise<AutorizacionVigenciaFuturaDetalle> {
    const response = await api.post<AutorizacionVigenciaFuturaDetalle>(`${API_BASE}/`, data)
    return response.data
  },

  async aprobar(id: number, data: AprobarVigenciaFuturaData): Promise<AutorizacionVigenciaFuturaDetalle> {
    const response = await api.post<AutorizacionVigenciaFuturaDetalle>(`${API_BASE}/${id}/aprobar/`, data)
    return response.data
  },

  async anular(id: number, data: AnularVigenciaFuturaData): Promise<AutorizacionVigenciaFuturaDetalle> {
    const response = await api.post<AutorizacionVigenciaFuturaDetalle>(`${API_BASE}/${id}/anular/`, data)
    return response.data
  },

  async obtenerResumen(vigencia?: number): Promise<ResumenVigenciasFuturas> {
    const params = vigencia ? `?vigencia=${vigencia}` : ''
    const response = await api.get<ResumenVigenciasFuturas>(`${API_BASE}/resumen/${params}`)
    return response.data
  },
}
