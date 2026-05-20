import { api } from '@/shared/api/axios'

export type SimuladorParams = {
  salario_basico: string
  tipo_contrato: string
  incluye_auxilio_transporte: boolean
  horas_extras_diurnas?: number
  horas_extras_nocturnas?: number
  horas_recargo_nocturno?: number
  dias_incapacidad?: number
  otras_deducciones?: string
}

export type SimuladorResultado = {
  salario_basico: string
  auxilio_transporte: string
  horas_extras: string
  total_devengado: string
  salud_empleado: string
  pension_empleado: string
  retencion_fuente: string
  otras_deducciones: string
  total_deducciones: string
  total_neto: string
  salud_empresa: string
  pension_empresa: string
  arl: string
  caja: string
  sena: string
  icbf: string
  total_costo_empresa: string
}

export const simuladorService = {
  async calcular(data: SimuladorParams): Promise<SimuladorResultado> {
    const res = await api.post<SimuladorResultado>('/v1/nomina/simulador/calcular/', data)
    return res.data
  },
}
