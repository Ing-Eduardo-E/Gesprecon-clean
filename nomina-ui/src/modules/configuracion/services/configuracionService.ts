import { api } from '@/shared/api/axios'

export type ConfiguracionNomina = {
  id: number
  salario_minimo: string
  auxilio_transporte: string
  uvt: string
  porcentaje_salud_empleado: string
  porcentaje_salud_empresa: string
  porcentaje_pension_empleado: string
  porcentaje_pension_empresa: string
  porcentaje_fsp_solidaridad: string | null
  porcentaje_arl: string
  porcentaje_caja: string
  porcentaje_sena: string
  porcentaje_icbf: string
  vigencia_fiscal: number
  empresa: number
  updated_at: string
}

export const configuracionService = {
  async obtener(): Promise<ConfiguracionNomina> {
    const res = await api.get<ConfiguracionNomina>('/v1/nomina/configuracion/')
    return res.data
  },

  async actualizar(data: Partial<ConfiguracionNomina>): Promise<ConfiguracionNomina> {
    const res = await api.patch<ConfiguracionNomina>('/v1/nomina/configuracion/', data)
    return res.data
  },
}
