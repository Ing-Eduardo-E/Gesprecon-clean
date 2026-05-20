import api from '@/services/api'

export interface RubroBPIN {
  id: number
  codigo_completo: string
  nombre_cuenta: string
  codigo_bpin: string | null
  producto_meta: string | null
  unidad_medida: string | null
  meta_fisica: string | null
}

export interface ActualizarBPINPayload {
  codigo_bpin?: string | null
  producto_meta?: string | null
  unidad_medida?: string | null
  meta_fisica?: string | null
}

export const rubrosBpinService = {
  async listarRubrosInversion(): Promise<RubroBPIN[]> {
    const response = await api.get<{ results?: RubroBPIN[] } | RubroBPIN[]>(
      '/presupuestal/rubros/',
      { params: { tipo: 'C', page_size: 200 } }
    )
    const data = response.data
    return Array.isArray(data) ? data : (data as { results: RubroBPIN[] }).results ?? []
  },

  async actualizarBPIN(rubroId: number, payload: ActualizarBPINPayload): Promise<RubroBPIN> {
    const response = await api.patch<RubroBPIN>(
      `/presupuestal/rubros/${rubroId}/bpin/`,
      payload
    )
    return response.data
  },
}
