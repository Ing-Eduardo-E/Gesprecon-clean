/**
 * Servicio API para Deducciones Presupuestales
 * Consume endpoints: presupuestal/pagos-no-presupuestales/deducciones/
 */
import api from '@/services/api'
import type {
  DeduccionPresupuestal,
  DeduccionesListResponse,
  FiltrosDeducciones,
  AcumularDeduccionesData,
  AcumularDeduccionesResponse,
  ResumenDeducciones,
} from '../types/pagos-no-presupuestales.types'

const API_BASE = 'presupuestal/pagos-no-presupuestales/deducciones'

export const deduccionesService = {
  /**
   * Listar deducciones con filtros y paginación
   */
  async listar(filtros: FiltrosDeducciones = {}): Promise<DeduccionesListResponse> {
    const params = new URLSearchParams()

    if (filtros.vigencia_fiscal) params.append('vigencia_fiscal', filtros.vigencia_fiscal.toString())
    if (filtros.tipo_deduccion) params.append('tipo_deduccion', filtros.tipo_deduccion)
    if (filtros.estado) params.append('estado', filtros.estado)
    if (filtros.beneficiario_destino_id) params.append('beneficiario_destino_id', filtros.beneficiario_destino_id.toString())
    if (filtros.pago_origen_id) params.append('pago_origen_id', filtros.pago_origen_id.toString())
    if (filtros.search) params.append('search', filtros.search)
    if (filtros.page) params.append('page', filtros.page.toString())
    if (filtros.page_size) params.append('page_size', filtros.page_size.toString())

    const response = await api.get<DeduccionesListResponse>(`${API_BASE}/?${params.toString()}`)
    return response.data
  },

  /**
   * Obtener deducción por ID
   */
  async obtenerPorId(id: number): Promise<DeduccionPresupuestal> {
    const response = await api.get<DeduccionPresupuestal>(`${API_BASE}/${id}/`)
    return response.data
  },

  /**
   * Acumular deducciones seleccionadas para pago
   * Agrupa por tipo_deduccion + beneficiario_destino
   */
  async acumular(data: AcumularDeduccionesData): Promise<AcumularDeduccionesResponse> {
    const response = await api.post<AcumularDeduccionesResponse>(`${API_BASE}/acumular/`, data)
    return response.data
  },

  /**
   * Obtener resumen de deducciones (totales por tipo y estado)
   */
  async resumen(vigencia_fiscal?: number): Promise<ResumenDeducciones> {
    const params = vigencia_fiscal ? `?vigencia_fiscal=${vigencia_fiscal}` : ''
    const response = await api.get<ResumenDeducciones>(`${API_BASE}/resumen/${params}`)
    return response.data
  },
}
