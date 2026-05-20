import type { EstadoOP } from '@/types'

export type DetalleOP = {
  id: string
  rp_id: string
  rp_numero: string
  valor: number
  concepto: string | null
}

export type CronogramaOP = {
  id: string
  numero_cuota: number
  fecha_vencimiento: string
  valor: number
  pagado: boolean
}

export type OP = {
  id: string
  numero_op: string
  fecha_causacion: string
  vigencia_id: string
  vigencia_anio: number
  beneficiario: { id: string; nombre: string } | null
  concepto: string | null
  valor_total: number
  valor_pagado: number
  valor_pendiente: number
  detalles: DetalleOP[]
  cronograma: CronogramaOP[]
  estado: EstadoOP
  motivo_anulacion: string | null
  observaciones: string | null
  elaborado_por: string
  created_at: string
  updated_at: string
}

export type DetalleCrearOPDto = {
  rp_id: string
  valor: number
  concepto?: string
}

export type CrearOPDto = {
  fecha_causacion: string
  vigencia_id: string
  beneficiario_id?: string
  concepto?: string
  observaciones?: string
  detalles: DetalleCrearOPDto[]
}

export type AnularOPDto = {
  motivo: string
}

export type ListarOPsParams = {
  search?: string
  estado?: EstadoOP | ''
  vigencia_id?: string
  beneficiario_id?: string
  fecha_desde?: string
  fecha_hasta?: string
  ordering?: string
  page?: number
  page_size?: number
}
