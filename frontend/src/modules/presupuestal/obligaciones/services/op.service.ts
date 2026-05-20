/**
 * Servicio API para Obligaciones Presupuestales (OP)
 * Consume los endpoints REST del backend Django
 */
import api from '@/services/api'
import type {
  ObligacionPresupuestal,
  CrearOPDTO,
  CausarOPDTO,
  AnularOPDTO,
  EditarOPDTO,
  FiltrosOP,
  OPListResponse,
  ResumenOP
} from '../types/op.types'

const API_BASE = '/presupuestal/obligaciones-presupuestales'

export const opService = {
  /**
   * Listar obligaciones presupuestales con filtros y paginación
   */
  async listar(filtros: FiltrosOP = {}): Promise<OPListResponse> {
    const params = new URLSearchParams()

    if (filtros.vigencia) params.append('vigencia', filtros.vigencia.toString())
    if (filtros.estado) params.append('estado', filtros.estado)
    if (filtros.beneficiario) params.append('beneficiario', filtros.beneficiario)
    if (filtros.rp_id) params.append('rp_id', filtros.rp_id.toString())
    if (filtros.fecha_inicio) params.append('fecha_inicio', filtros.fecha_inicio)
    if (filtros.fecha_fin) params.append('fecha_fin', filtros.fecha_fin)
    if (filtros.search) params.append('search', filtros.search)
    if (filtros.ordering) params.append('ordering', filtros.ordering)
    if (filtros.page) params.append('page', filtros.page.toString())
    if (filtros.page_size) params.append('page_size', filtros.page_size.toString())

    const response = await api.get<OPListResponse>(`${API_BASE}/?${params.toString()}`)
    return response.data
  },

  /**
   * Obtener una OP por ID
   */
  async obtenerPorId(id: number): Promise<ObligacionPresupuestal> {
    const response = await api.get<ObligacionPresupuestal>(`${API_BASE}/${id}/`)
    return response.data
  },

  /**
   * Crear nueva obligación presupuestal
   */
  async crear(dto: CrearOPDTO): Promise<ObligacionPresupuestal> {
    const response = await api.post<ObligacionPresupuestal>(API_BASE, dto)
    return response.data
  },

  /**
   * Causar obligación presupuestal (ELABORADA → CAUSADA)
   */
  async causar(dto: CausarOPDTO): Promise<ObligacionPresupuestal> {
    const { op_id, ...data } = dto
    const response = await api.post<ObligacionPresupuestal>(
      `${API_BASE}/${op_id}/causar/`,
      data
    )
    return response.data
  },

  /**
   * Anular obligación presupuestal
   */
  async anular(dto: AnularOPDTO): Promise<ObligacionPresupuestal> {
    const { op_id, ...data } = dto
    const response = await api.post<ObligacionPresupuestal>(
      `${API_BASE}/${op_id}/anular/`,
      data
    )
    return response.data
  },

  /**
   * Editar obligación presupuestal (solo si está ELABORADA)
   */
  async editar(dto: EditarOPDTO): Promise<ObligacionPresupuestal> {
    const { op_id, ...data } = dto
    const response = await api.patch<ObligacionPresupuestal>(
      `${API_BASE}/${op_id}/`,
      data
    )
    return response.data
  },

  /**
   * Eliminar obligación presupuestal (solo si está ELABORADA)
   */
  async eliminar(id: number): Promise<void> {
    await api.delete(`${API_BASE}/${id}/`)
  },

  /**
   * Obtener resumen estadístico de OPs
   */
  async obtenerResumen(vigencia: number): Promise<ResumenOP> {
    const response = await api.get<ResumenOP>(
      `${API_BASE}/resumen/?vigencia=${vigencia}`
    )
    return response.data
  },

  /**
   * Exportar OPs a Excel
   */
  async exportarExcel(filtros: FiltrosOP = {}): Promise<Blob> {
    const params = new URLSearchParams()

    if (filtros.vigencia) params.append('vigencia', filtros.vigencia.toString())
    if (filtros.estado) params.append('estado', filtros.estado)
    if (filtros.fecha_inicio) params.append('fecha_inicio', filtros.fecha_inicio)
    if (filtros.fecha_fin) params.append('fecha_fin', filtros.fecha_fin)

    const response = await api.get(
      `${API_BASE}/exportar-excel/?${params.toString()}`,
      { responseType: 'blob' }
    )
    return response.data
  },

  /**
   * Generar reporte PDF de una OP específica
   */
  async generarReportePDF(id: number): Promise<Blob> {
    const response = await api.get(
      `${API_BASE}/${id}/reporte-pdf/`,
      { responseType: 'blob' }
    )
    return response.data
  },

  /**
   * Listar OPs por RP
   */
  async listarPorRP(rpId: number): Promise<ObligacionPresupuestal[]> {
    const response = await api.get<ObligacionPresupuestal[]>(
      `${API_BASE}/?rp_id=${rpId}`
    )
    return response.data
  },

  /**
   * Validar si se puede crear OP para un RP
   */
  async validarCreacionOP(rpId: number, valorOP: number): Promise<{
    valido: boolean
    mensaje: string
    saldo_disponible?: number
  }> {
    const response = await api.post(
      `${API_BASE}/validar-creacion/`,
      { rp_id: rpId, valor_op: valorOP }
    )
    return response.data
  }
}

export default opService
