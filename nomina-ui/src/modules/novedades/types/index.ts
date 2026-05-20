import type { ListParams } from '@/types'

export type TipoNovedad =
  | 'INCAPACIDAD'
  | 'LICENCIA'
  | 'VACACIONES'
  | 'HORA_EXTRA'
  | 'RECARGO'
  | 'DESCUENTO'
  | 'EMBARGO'
  | 'BONIFICACION'
  | 'AUXILIO'
  | 'OTRO'

export type EstadoNovedad = 'PENDIENTE' | 'APROBADA' | 'RECHAZADA' | 'APLICADA'

export type Novedad = {
  id: number
  tipo_novedad: TipoNovedad
  estado: EstadoNovedad
  empleado: number
  empleado_nombre: string
  periodo: number | null
  periodo_nombre: string | null
  fecha_inicio: string
  fecha_fin: string | null
  valor: string | null
  dias: number | null
  descripcion: string
  observaciones: string | null
  empresa: number
  created_at: string
  updated_at: string
}

export type ListarNovedadesParams = ListParams & {
  search?: string
  tipo_novedad?: string
  estado?: string
  empleado_id?: number | ''
  periodo_id?: number | ''
}
