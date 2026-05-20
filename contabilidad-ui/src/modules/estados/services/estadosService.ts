import { api } from '@/shared/api/axios'
import type { ListParams } from '@/types'

export type TipoEstadoFinanciero = 'SITUACION_FINANCIERA' | 'RESULTADOS' | 'FLUJO_EFECTIVO'

export type LineaEstado = {
  id: number
  codigo: string
  descripcion: string
  valor: string
  nivel: number
  es_subtotal: boolean
}

export type EstadoFinanciero = {
  tipo: TipoEstadoFinanciero
  titulo: string
  periodo_nombre: string
  fecha_corte: string
  lineas: LineaEstado[]
}

export type ObtenerEstadoParams = ListParams & {
  tipo: TipoEstadoFinanciero
  periodo_id?: number
}

export const estadosService = {
  async obtenerEstado(params: ObtenerEstadoParams): Promise<EstadoFinanciero> {
    const response = await api.get<EstadoFinanciero>(
      '/v1/contabilidad/estados-financieros/',
      { params },
    )
    return response.data
  },
}
