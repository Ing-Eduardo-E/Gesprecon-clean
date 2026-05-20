import type { EstadoPP } from '@/types'

export type PP = {
  id: string
  numero_pp: string
  fecha_pago: string
  vigencia_id: string
  vigencia_anio: number
  op: { id: string; numero_op: string }
  beneficiario: { id: string; nombre: string } | null
  forma_pago: 'TRANSFERENCIA' | 'CHEQUE' | 'EFECTIVO' | null
  banco: string | null
  cuenta: string | null
  valor_total: number
  estado: EstadoPP
  motivo_anulacion: string | null
  observaciones: string | null
  elaborado_por: string
  created_at: string
  updated_at: string
}

export type CrearPPDto = {
  fecha_pago: string
  vigencia_id: string
  op_id: string
  forma_pago?: 'TRANSFERENCIA' | 'CHEQUE' | 'EFECTIVO'
  banco?: string
  cuenta?: string
  observaciones?: string
}

export type AnularPPDto = {
  motivo: string
}

export type ListarPPsParams = {
  search?: string
  estado?: EstadoPP | ''
  vigencia_id?: string
  fecha_desde?: string
  fecha_hasta?: string
  ordering?: string
  page?: number
  page_size?: number
}
