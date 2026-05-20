import { api } from '@/shared/api/axios'

export type DashboardKpis = {
  empleados_activos: number
  periodos_en_proceso: number
  total_devengado_mes: string
  total_deducciones_mes: string
  total_neto_mes: string
  novedades_pendientes: number
}

export const dashboardService = {
  async getKpis(): Promise<DashboardKpis> {
    const res = await api.get<DashboardKpis>('/v1/nomina/dashboard/kpis/')
    return res.data
  },
}
