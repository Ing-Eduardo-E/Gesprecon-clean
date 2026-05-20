/**
 * Servicio para Reporte INPANUT (Indicador de PAC No Utilizado)
 */
import api from '@/services/api'

export type ResultadoINPANUT = {
  inpanut: number
  umbral: number
  alerta: boolean
  mes: number
  nombre_mes: string
  fuente: string
  fuente_display: string
  cupo_aprobado: number
  ejecutado: number
  disponible: number
}

export type ReporteINPANUTResponse = {
  mes: number
  vigencia: number
  total_registros: number
  total_alertas: number
  promedio_inpanut: number
  resultados: ResultadoINPANUT[]
  alertas: ResultadoINPANUT[]
}

export const inpanutService = {
  async obtenerReporte(mes: number, vigencia: number): Promise<ReporteINPANUTResponse> {
    const response = await api.get('presupuestal/reportes/inpanut/', {
      params: { mes, vigencia },
    })
    return response.data
  },
}
