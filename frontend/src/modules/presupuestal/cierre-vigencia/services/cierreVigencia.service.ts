import api from '@/services/api'

export interface CierreVigenciaPreviewRequest {
  vigencia_cierre_id: number
  vigencia_nueva_id: number
}

export interface CierreVigenciaExecuteRequest extends CierreVigenciaPreviewRequest {
  acto_administrativo_id?: number | null
}

export interface CierreVigenciaResumen {
  cdps_a_liberar: {
    cantidad: number
    valor: number
  }
  cdps_elaborados: {
    cantidad: number
    valor: number
  }
  rps_para_reserva: {
    cantidad: number
    valor: number
    detalle: Array<{
      numero_rp: string
      saldo_disponible: number
    }>
  }
  ops_para_cxp: {
    cantidad: number
    valor: number
    detalle: Array<{
      numero_op: string
      saldo_pendiente: number
    }>
  }
  pps_elaborados: {
    cantidad: number
    valor: number
  }
  reservas_vencidas_a_fenecer: {
    cantidad: number
    valor: number
  }
  limites_art78: {
    cumple_limites: boolean
    funcionamiento?: Record<string, unknown>
    inversion?: Record<string, unknown>
    servicio_deuda?: number
  }
}

export interface CierreVigenciaPreviewResponse {
  vigencia_cierre: {
    id: number
    anio: number
    estado: string
  }
  vigencia_nueva: {
    id: number
    anio: number
    estado: string
  }
  resumen: CierreVigenciaResumen
}

export interface CierreVigenciaExecuteResponse {
  vigencia_cerrada: number
  vigencia_nueva: number
  fecha_ejecucion: string
  pasos: Record<string, unknown>
  exitoso: boolean
}

class CierreVigenciaService {
  private readonly baseUrl = 'presupuestal/cierre-vigencia'

  async preview(params: CierreVigenciaPreviewRequest): Promise<CierreVigenciaPreviewResponse> {
    const response = await api.get<CierreVigenciaPreviewResponse>(`${this.baseUrl}/preview/`, {
      params,
    })
    return response.data
  }

  async ejecutar(payload: CierreVigenciaExecuteRequest): Promise<CierreVigenciaExecuteResponse> {
    const response = await api.post<CierreVigenciaExecuteResponse>(
      `${this.baseUrl}/ejecutar/`,
      payload,
    )
    return response.data
  }
}

export const cierreVigenciaService = new CierreVigenciaService()
export default cierreVigenciaService
