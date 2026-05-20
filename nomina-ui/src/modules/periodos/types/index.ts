import type { ListParams } from '@/types'

export type TipoPeriodo =
  | 'MENSUAL'
  | 'QUINCENAL'
  | 'PRIMA'
  | 'CESANTIAS'
  | 'LIQUIDACION'
  | 'VACACIONES'

export type EstadoPeriodo =
  | 'BORRADOR'
  | 'EN_CALCULO'
  | 'CALCULADO'
  | 'APROBADO'
  | 'PAGADO'
  | 'CERRADO'
  | 'ANULADO'

export type PeriodoNomina = {
  id: number
  nombre: string
  tipo_periodo: TipoPeriodo
  estado: EstadoPeriodo
  fecha_inicio: string
  fecha_fin: string
  fecha_pago: string | null
  total_empleados: number
  total_devengado: string
  total_deducciones: string
  total_neto: string
  vigencia_fiscal: number
  elaborado_por: number | null
  empresa: number
  created_at: string
  updated_at: string
}

export type ListarPeriodosParams = ListParams & {
  search?: string
  estado?: string
  tipo_periodo?: string
  anio?: number | ''
}
