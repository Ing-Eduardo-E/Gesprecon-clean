/**
 * Servicio API para Reservas Presupuestales y Cuentas por Pagar
 * Consume endpoints REST del backend: presupuestal/reservas/
 */
import api from '@/services/api'
import type {
  ReservaPresupuestal,
  ReservaPresupuestalDetalle,
  ReservasListResponse,
  ResumenReservas,
  FiltrosReservas,
  ConstituirReservasData,
  ConstituirReservasResponse,
  EjecutarReservaData,
  CancelarReservaData,
  FenecerVencidasResponse,
  LimitesReservasResponse,
} from '../types/reserva.types'

const API_BASE = 'presupuestal/reservas'

export const reservasService = {
  async listar(filtros: FiltrosReservas = {}): Promise<ReservasListResponse> {
    const params = new URLSearchParams()

    if (filtros.tipo_reserva) params.append('tipo_reserva', filtros.tipo_reserva)
    if (filtros.estado) params.append('estado', filtros.estado)
    if (filtros.vigencia_origen) params.append('vigencia_origen', filtros.vigencia_origen.toString())
    if (filtros.vigencia_ejecucion) params.append('vigencia_ejecucion', filtros.vigencia_ejecucion.toString())
    if (filtros.tipo_gasto) params.append('tipo_gasto', filtros.tipo_gasto)
    if (filtros.vencidas !== undefined) params.append('vencidas', filtros.vencidas.toString())
    if (filtros.search) params.append('search', filtros.search)
    if (filtros.page) params.append('page', filtros.page.toString())
    if (filtros.page_size) params.append('page_size', filtros.page_size.toString())

    const response = await api.get<ReservasListResponse>(`${API_BASE}/?${params.toString()}`)
    return response.data
  },

  async obtenerPorId(id: number): Promise<ReservaPresupuestalDetalle> {
    const response = await api.get<ReservaPresupuestalDetalle>(`${API_BASE}/${id}/`)
    return response.data
  },

  async constituir(data: ConstituirReservasData): Promise<ConstituirReservasResponse> {
    const response = await api.post<ConstituirReservasResponse>(`${API_BASE}/constituir/`, data)
    return response.data
  },

  async ejecutar(id: number, data: EjecutarReservaData): Promise<ReservaPresupuestalDetalle> {
    const response = await api.post<ReservaPresupuestalDetalle>(`${API_BASE}/${id}/ejecutar/`, data)
    return response.data
  },

  async cancelar(id: number, data: CancelarReservaData): Promise<ReservaPresupuestalDetalle> {
    const response = await api.post<ReservaPresupuestalDetalle>(`${API_BASE}/${id}/cancelar/`, data)
    return response.data
  },

  async fenecer(id: number, justificacion?: string): Promise<ReservaPresupuestalDetalle> {
    const response = await api.post<ReservaPresupuestalDetalle>(`${API_BASE}/${id}/fenecer/`, {
      justificacion: justificacion || '',
    })
    return response.data
  },

  async fenecerVencidas(): Promise<FenecerVencidasResponse> {
    const response = await api.post<FenecerVencidasResponse>(`${API_BASE}/fenecer-vencidas/`)
    return response.data
  },

  async obtenerResumen(vigenciaEjecucion: number): Promise<ResumenReservas> {
    const response = await api.get<ResumenReservas>(
      `${API_BASE}/resumen/?vigencia_ejecucion=${vigenciaEjecucion}`
    )
    return response.data
  },

  async validarLimites(vigenciaOrigen: number): Promise<LimitesReservasResponse> {
    const response = await api.get<LimitesReservasResponse>(
      `${API_BASE}/validar-limites/?vigencia_origen=${vigenciaOrigen}`
    )
    return response.data
  },
}
