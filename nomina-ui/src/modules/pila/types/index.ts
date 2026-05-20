import type { ListParams } from '@/types'

export type EstadoPila = 'BORRADOR' | 'GENERADA' | 'TRANSMITIDA' | 'ACEPTADA' | 'RECHAZADA'

export type PilaPago = {
  id: number
  numero_planilla: string | null
  estado: EstadoPila
  periodo: number
  periodo_nombre: string
  fecha_generacion: string | null
  total_aporte_salud: string
  total_aporte_pension: string
  total_aporte_arl: string
  total_aporte_caja: string
  total_aporte_sena: string
  total_aporte_icbf: string
  total_pila: string
  empresa: number
  created_at: string
}

export type ListarPilaParams = ListParams & {
  search?: string
  estado?: string
  periodo?: number | ''
}
