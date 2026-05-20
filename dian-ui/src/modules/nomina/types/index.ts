import type { EstadoDian, ListParams, PaginatedResponse } from '@/types'

export type EnvioDian = {
  id: string
  numero_nomina: string
  periodo: string
  fecha_envio: string | null
  estado: EstadoDian
  codigo_cufe: string | null
  descripcion_error: string | null
  intentos: number
  empleado_nombre: string
  empleado_documento: string
  empresa_nombre: string
  xml_url: string | null
  created_at: string
  updated_at: string
}

export type ListarEnviosParams = ListParams & {
  estado?: EstadoDian | ''
  periodo?: string
  fecha_desde?: string
  fecha_hasta?: string
}

export type ReintentarEnvioResponse = {
  id: string
  estado: EstadoDian
  intentos: number
  mensaje: string
}

export type AnularEnvioResponse = {
  id: string
  estado: EstadoDian
  mensaje: string
}

export type { PaginatedResponse }
