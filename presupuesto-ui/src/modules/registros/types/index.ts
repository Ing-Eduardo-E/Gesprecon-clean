import type { EstadoRP } from '@/types'

export type RubroRPResumen = {
  id: string
  codigo: string
  nombre: string
}

export type DetalleRP = {
  id: string
  rubro: RubroRPResumen
  valor: number
  cdp_id: string
  cdp_numero: string
}

export type RP = {
  id: string
  numero_rp: string
  fecha_expedicion: string
  vigencia_id: string
  vigencia_anio: number
  beneficiario: { id: string; nombre: string; identificacion: string } | null
  objeto_contrato: string | null
  valor_total: number
  valor_ejecutado: number
  valor_disponible: number
  detalles: DetalleRP[]
  estado: EstadoRP
  motivo_anulacion: string | null
  observaciones: string | null
  expedido_por: string
  created_at: string
  updated_at: string
}

export type DetalleCrearRPDto = {
  cdp_id: string
  rubro_id: string
  valor: number
}

export type CrearRPDto = {
  fecha_expedicion: string
  vigencia_id: string
  beneficiario_id?: string
  objeto_contrato?: string
  observaciones?: string
  detalles: DetalleCrearRPDto[]
}

export type EditarRPDto = Partial<
  Pick<CrearRPDto, 'fecha_expedicion' | 'beneficiario_id' | 'objeto_contrato' | 'observaciones'>
>

export type AnularRPDto = {
  motivo: string
}

export type ListarRPsParams = {
  search?: string
  estado?: EstadoRP | ''
  vigencia_id?: string
  beneficiario_id?: string
  fecha_desde?: string
  fecha_hasta?: string
  ordering?: string
  page?: number
  page_size?: number
}
