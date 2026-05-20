import type { EstadoCDP } from '@/types'

// ── Entidades ─────────────────────────────────────────────────────────────────

export type RubroResumen = {
  id: string
  codigo: string
  nombre: string
  disponible: number
}

export type BeneficiarioResumen = {
  id: string
  nombre: string
  identificacion: string
}

export type DetalleCDP = {
  id: string
  rubro: RubroResumen
  valor: number
}

export type CDP = {
  id: string
  numero_cdp: string
  fecha_expedicion: string
  vigencia_id: string
  vigencia_anio: number
  detalles: DetalleCDP[]
  beneficiario: BeneficiarioResumen | null
  valor_total: number
  valor_comprometido: number
  valor_disponible: number
  estado: EstadoCDP
  motivo_anulacion: string | null
  observaciones: string | null
  expedido_por: string
  created_at: string
  updated_at: string
}

// ── DTOs ──────────────────────────────────────────────────────────────────────

export type DetalleCrearCDPDto = {
  rubro_id: string
  valor: number
}

export type CrearCDPDto = {
  fecha_expedicion: string
  vigencia_id: string
  beneficiario_id?: string
  observaciones?: string
  detalles: DetalleCrearCDPDto[]
}

export type EditarCDPDto = Partial<
  Pick<CrearCDPDto, 'fecha_expedicion' | 'beneficiario_id' | 'observaciones'>
>

export type AnularCDPDto = {
  motivo: string
}

// ── Parámetros de listado ─────────────────────────────────────────────────────

export type ListarCDPsParams = {
  search?: string
  estado?: EstadoCDP | ''
  vigencia_id?: string
  rubro_id?: string
  fecha_desde?: string
  fecha_hasta?: string
  ordering?: string
  page?: number
  page_size?: number
}
