/**
 * Servicio API para Pagos Presupuestales (PP)
 * Consume los endpoints REST del backend Django
 * 
 * FLUJO SIMPLIFICADO: ELABORADO → PAGADO (con confirmar_pago)
 */
import api from '@/services/api'
import { downloadPdfDocument } from '../../shared/utils'
import type {
  PP,
  CrearPPData,
  EditarPPData,
  ConfirmarPagoData,
  AnularPPData,
  FiltrosListarPPs,
  PPListResponse,
  EstadisticasPP,
  EstadoPP
} from '../types/pp.types'

const API_BASE = 'presupuestal/pagos-presupuestales'

export const ppService = {
  /**
   * Listar pagos presupuestales con filtros
   */
  async listar(filtros: FiltrosListarPPs = {}): Promise<PPListResponse> {
    const params = new URLSearchParams()

    if (filtros.vigencia_fiscal) params.append('vigencia_fiscal', filtros.vigencia_fiscal.toString())
    if (filtros.estado) params.append('estado', filtros.estado)
    if (filtros.op_id) params.append('op_id', filtros.op_id.toString())
    if (filtros.beneficiario_documento) params.append('beneficiario_documento', filtros.beneficiario_documento)
    if (filtros.medio_pago) params.append('medio_pago', filtros.medio_pago)
    if (filtros.fecha_desde) params.append('fecha_desde', filtros.fecha_desde)
    if (filtros.fecha_hasta) params.append('fecha_hasta', filtros.fecha_hasta)
    if (filtros.search) params.append('search', filtros.search)
    if (filtros.page) params.append('page', filtros.page.toString())
    if (filtros.page_size) params.append('page_size', filtros.page_size.toString())

    const response = await api.get<PPListResponse>(`${API_BASE}/?${params.toString()}`)
    return response.data
  },

  /**
   * Obtener un PP por ID
   */
  async obtenerPorId(id: number): Promise<PP> {
    const response = await api.get<PP>(`${API_BASE}/${id}/`)
    return response.data
  },

  /**
   * Crear nuevo pago presupuestal
   */
  async crear(dto: CrearPPData): Promise<PP> {
    // Backend espera 'op' en lugar de 'op_id'
    const payload = {
      ...dto,
      op: dto.op_id,
    }
    const response = await api.post<PP>(`${API_BASE}/`, payload)
    return response.data
  },

  /**
   * Editar un pago presupuestal (solo si está en estado ELABORADO)
   */
  async editar(ppId: number, dto: EditarPPData): Promise<PP> {
    const response = await api.patch<PP>(`${API_BASE}/${ppId}/`, dto)
    return response.data
  },

  /**
   * Confirmar pago (ELABORADO → PAGADO)
   * Requiere fecha_expedicion
   */
  async confirmarPago(ppId: number, dto: ConfirmarPagoData): Promise<{ status: string; data: PP }> {
    const response = await api.post<{ status: string; data: PP }>(
      `${API_BASE}/${ppId}/confirmar_pago/`,
      dto
    )
    return response.data
  },

  /**
   * Anular pago presupuestal (ELABORADO → ANULADO)
   */
  async anular(ppId: number, dto: AnularPPData): Promise<{ status: string; data: PP }> {
    const response = await api.post<{ status: string; data: PP }>(
      `${API_BASE}/${ppId}/anular/`,
      dto
    )
    return response.data
  },

  /**
   * Obtener estadísticas de PPs
   */
  async obtenerEstadisticas(vigencia?: number): Promise<EstadisticasPP> {
    const params = vigencia ? `?vigencia=${vigencia}` : ''
    const response = await api.get<EstadisticasPP>(
      `${API_BASE}/estadisticas/${params}`
    )
    return response.data
  },

  /**
   * Listar PPs por estado
   */
  async listarPorEstado(estado: EstadoPP): Promise<PP[]> {
    return this.listar({ estado }).then(res => res.results)
  },

  /**
   * Listar PPs pendientes (en estado ELABORADO)
   */
  async listarPendientes(): Promise<PP[]> {
    return this.listarPorEstado('ELABORADO' as EstadoPP)
  },

  /**
   * Obtener OPs causadas disponibles para crear PP
   * Solo retorna OPs en estado CAUSADA que tienen saldo disponible para pago
   */
  async obtenerOPsCausadasParaPago(search?: string, vigencia_fiscal?: number): Promise<OPParaPago[]> {
    const params = new URLSearchParams()
    if (search) params.append('search', search)
    if (vigencia_fiscal) params.append('vigencia_fiscal', vigencia_fiscal.toString())
    
    const response = await api.get<{ count: number; results: OPParaPago[] }>(
      `/presupuestal/obligaciones-presupuestales/causadas_para_pago/?${params.toString()}`
    )
    return response.data.results
  },

  /**
   * Descargar PDF oficial de un PP
   */
  async descargarPDF(id: number): Promise<void> {
    await downloadPdfDocument(
      `presupuestal/reportes/documentos/pp/${id}/pdf/`,
      `PP_${id}.pdf`,
    )
  }
}

// Tipo para OPs disponibles para pago
export interface OPParaPago {
  id: number
  numero_op: string
  valor_total: number
  valor_pagado: number
  saldo_disponible: number
  objeto_obligacion: string
  beneficiario_nombre: string
  beneficiario_documento: string
  rp_numero: string
  contrato_numero: string
  banco: string
  tipo_cuenta: string
  numero_cuenta: string
  titular_cuenta: string
  fecha_causacion: string | null
}