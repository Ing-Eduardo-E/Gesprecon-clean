import type { ListParams } from '@/types'

export type TipoPrestacion =
  | 'PRIMA'
  | 'CESANTIAS'
  | 'INTERESES_CESANTIAS'
  | 'VACACIONES'
  | 'DOTACION'

export type EstadoPrestacion = 'PENDIENTE' | 'CALCULADA' | 'PAGADA' | 'ANULADA'

export type Prestacion = {
  id: number
  tipo: TipoPrestacion
  estado: EstadoPrestacion
  empleado: number
  empleado_nombre: string
  periodo: number | null
  periodo_nombre: string | null
  fecha_inicio: string
  fecha_fin: string
  dias: number
  base_calculo: string
  valor: string
  empresa: number
  created_at: string
}

export type ListarPrestacionesParams = ListParams & {
  search?: string
  tipo?: string
  estado?: string
  empleado_id?: number | ''
}
