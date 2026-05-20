import type { EstadoDian, ListParams, PaginatedResponse } from '@/types'

export type DocumentoSoporte = {
  id: string
  numero_documento: string
  proveedor_nombre: string
  proveedor_nit: string
  fecha_documento: string
  valor_total: string
  estado: EstadoDian
  codigo_cuds: string | null
  descripcion_error: string | null
  intentos: number
  xml_url: string | null
  created_at: string
  updated_at: string
}

export type ListarDocumentosParams = ListParams & {
  estado?: EstadoDian | ''
  fecha_desde?: string
  fecha_hasta?: string
  proveedor?: string
}

export type EnviarDocumentoResponse = {
  id: string
  estado: EstadoDian
  mensaje: string
}

export type { PaginatedResponse }
