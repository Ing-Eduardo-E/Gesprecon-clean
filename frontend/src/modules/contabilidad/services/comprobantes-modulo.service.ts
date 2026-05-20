import api from '@/services/api'

export type TipoDocumentoGenerar =
  | 'OP'
  | 'PP'
  | 'INGRESO_REC'
  | 'INGRESO_RCA'
  | 'NOMINA_PERIODO'

export interface GenerarComprobanteParams {
  tipo_documento: TipoDocumentoGenerar
  referencia_id: number
}

export interface GenerarComprobanteResult {
  comprobante_id: number
  numero: number
  tipo: string
  concepto: string
}

export const comprobantesModuloService = {
  async generarComprobante(params: GenerarComprobanteParams): Promise<GenerarComprobanteResult> {
    const res = await api.post('/contabilidad/comprobantes/generar/', params)
    return res.data.data
  },
}
