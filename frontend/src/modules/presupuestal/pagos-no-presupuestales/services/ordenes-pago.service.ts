/**
 * Servicio API para Órdenes de Pago No Presupuestal
 * Consume endpoints: presupuestal/pagos-no-presupuestales/ordenes/
 */
import api from '@/services/api'
import type {
  OrdenPagoNoPresupuestal,
  OrdenesListResponse,
  FiltrosOrdenesPago,
  CrearOrdenPagoData,
  PagarOrdenData,
  AnularOrdenData,
} from '../types/pagos-no-presupuestales.types'

const API_BASE = 'presupuestal/pagos-no-presupuestales/ordenes'

export const ordenesPagoNPService = {
  /**
   * Listar órdenes de pago con filtros y paginación
   */
  async listar(filtros: FiltrosOrdenesPago = {}): Promise<OrdenesListResponse> {
    const params = new URLSearchParams()

    if (filtros.vigencia_fiscal) params.append('vigencia_fiscal', filtros.vigencia_fiscal.toString())
    if (filtros.tipo_deduccion) params.append('tipo_deduccion', filtros.tipo_deduccion)
    if (filtros.estado) params.append('estado', filtros.estado)
    if (filtros.beneficiario_id) params.append('beneficiario_id', filtros.beneficiario_id.toString())
    if (filtros.fecha_desde) params.append('fecha_desde', filtros.fecha_desde)
    if (filtros.fecha_hasta) params.append('fecha_hasta', filtros.fecha_hasta)
    if (filtros.search) params.append('search', filtros.search)
    if (filtros.page) params.append('page', filtros.page.toString())
    if (filtros.page_size) params.append('page_size', filtros.page_size.toString())

    const response = await api.get<OrdenesListResponse>(`${API_BASE}/?${params.toString()}`)
    return response.data
  },

  /**
   * Obtener orden de pago por ID
   */
  async obtenerPorId(id: number): Promise<OrdenPagoNoPresupuestal> {
    const response = await api.get<OrdenPagoNoPresupuestal>(`${API_BASE}/${id}/`)
    return response.data
  },

  /**
   * Crear orden de pago a partir de deducciones acumuladas
   */
  async crear(data: CrearOrdenPagoData): Promise<OrdenPagoNoPresupuestal> {
    const response = await api.post<OrdenPagoNoPresupuestal>(`${API_BASE}/`, data)
    return response.data
  },

  /**
   * Pagar orden (registrar comprobante y medio de pago)
   */
  async pagar(id: number, data: PagarOrdenData): Promise<OrdenPagoNoPresupuestal> {
    const response = await api.post<OrdenPagoNoPresupuestal>(`${API_BASE}/${id}/pagar/`, data)
    return response.data
  },

  /**
   * Anular orden de pago
   */
  async anular(id: number, data: AnularOrdenData): Promise<OrdenPagoNoPresupuestal> {
    const response = await api.post<OrdenPagoNoPresupuestal>(`${API_BASE}/${id}/anular/`, data)
    return response.data
  },
}
