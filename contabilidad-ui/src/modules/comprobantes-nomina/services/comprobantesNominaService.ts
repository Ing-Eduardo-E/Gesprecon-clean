import { api } from '@/shared/api/axios'
import type { PaginatedResponse, ListParams } from '@/types'

export type EstadoComprobanteNomina = 'PENDIENTE' | 'CONTABILIZADO' | 'ANULADO'

export type ComprobanteNomina = {
  id: number
  numero: string
  periodo_nomina_id: number
  periodo_nomina_nombre: string
  fecha: string
  total_debito: string
  total_credito: string
  estado: EstadoComprobanteNomina
  asiento_id: number | null
  asiento_numero: string | null
  elaborado_por_nombre: string
  created_at: string
}

export type ListarComprobantesNominaParams = ListParams & {
  periodo_nomina_id?: number
  estado?: EstadoComprobanteNomina
  fecha_desde?: string
  fecha_hasta?: string
}

export const comprobantesNominaService = {
  async listar(
    params: ListarComprobantesNominaParams = {},
  ): Promise<PaginatedResponse<ComprobanteNomina>> {
    const response = await api.get<PaginatedResponse<ComprobanteNomina>>(
      '/v1/contabilidad/comprobantes-nomina/',
      { params },
    )
    return response.data
  },

  async contabilizar(id: number): Promise<ComprobanteNomina> {
    const response = await api.post<ComprobanteNomina>(
      `/v1/contabilidad/comprobantes-nomina/${id}/contabilizar/`,
    )
    return response.data
  },
}
