import type { ListParams } from '@/types'

export type EstadoRetroactivo = 'PENDIENTE' | 'CALCULADO' | 'APROBADO' | 'PAGADO' | 'ANULADO'

export type Retroactivo = {
  id: number
  descripcion: string
  estado: EstadoRetroactivo
  empleado: number
  empleado_nombre: string
  fecha_inicio_afectado: string
  fecha_fin_afectado: string
  periodo_pago: number | null
  periodo_pago_nombre: string | null
  total_diferencia: string
  empresa: number
  created_at: string
}

export type ListarRetroactivosParams = ListParams & {
  search?: string
  estado?: string
  empleado_id?: number | ''
}
