export type BaseAplicacion = 'VALOR_CONTRATO' | 'VALOR_PAGO'

export type TipoRetencion = 'RENTA' | 'ICA' | 'IVA' | 'TIMBRE' | 'OTRO'

export interface ConfigRetencion {
  id: number
  nombre: string
  tipo: TipoRetencion
  tipo_display: string
  descripcion: string
  tasa: string           // Decimal como string: "2.5000", "0.5000"
  base_aplicacion: BaseAplicacion
  base_aplicacion_display: string
  cuenta_contable: number | null
  cuenta_codigo: string | null
  cuenta_nombre: string | null
  activa: boolean
  created_at: string
  updated_at: string
}

export interface ConfigRetencionPayload {
  nombre: string
  tipo: TipoRetencion
  descripcion?: string
  tasa: number
  base_aplicacion: BaseAplicacion
  cuenta_contable?: number | null
  activa?: boolean
}
