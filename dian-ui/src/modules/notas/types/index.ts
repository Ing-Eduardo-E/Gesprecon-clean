import type { EstadoDian, TipoNota, ListParams, PaginatedResponse } from '@/types'

export type NotaDian = {
  id: string
  numero_nota: string
  tipo: TipoNota
  documento_origen_id: string
  documento_origen_numero: string
  valor: string
  motivo: string
  estado: EstadoDian
  codigo_cude: string | null
  descripcion_error: string | null
  intentos: number
  xml_url: string | null
  created_at: string
  updated_at: string
}

export type CrearNotaDto = {
  tipo: TipoNota
  documento_origen_id: string
  valor: string
  motivo: string
}

export type ActualizarNotaDto = Partial<CrearNotaDto>

export type ListarNotasParams = ListParams & {
  tipo?: TipoNota | ''
  estado?: EstadoDian | ''
  fecha_desde?: string
  fecha_hasta?: string
}

export type { PaginatedResponse }
