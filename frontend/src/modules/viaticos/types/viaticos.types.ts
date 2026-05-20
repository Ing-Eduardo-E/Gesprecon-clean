/** Tipos del módulo de viáticos */

export type EstadoComision =
  | 'BORRADOR'
  | 'SOLICITADO'
  | 'APROBADO'
  | 'EN_COMISION'
  | 'PENDIENTE_LEGALIZACION'
  | 'LEGALIZADO'
  | 'ANULADO'

export type TipoDestino = 'DENTRO_DEPTO' | 'FUERA_DEPTO'

export type TipoTransporte = 'TERRESTRE' | 'AEREO' | 'OTRO'

export type TipoDocumentoViatico =
  | 'RESOLUCION_COMISION'
  | 'INFORME_EJECUTIVO'
  | 'COMPROBANTE_LEGALIZACION'

export type ComisionServicio = {
  id: number
  empresa: number
  vigencia: number
  numero: string
  empleado: number
  empleado_nombre: string
  cargo_empleado: string
  salario_base_empleado: string
  tipo_destino: TipoDestino
  municipio_destino: string
  departamento_destino: string
  objeto_comision: string
  fecha_inicio: string
  fecha_fin: string
  dias_comision: number
  pernocta: boolean
  valor_diario_viatico: string
  factor_pernoctacion: string
  subtotal_viaticos: string
  incluye_transporte: boolean
  tipo_transporte: TipoTransporte | ''
  valor_transporte: string
  valor_total: string
  estado: EstadoComision
  cdp_viatico: number | null
  rp_viatico: number | null
  op_viatico: number | null
  pp_viatico: number | null
  numero_resolucion: string
  fecha_resolucion: string | null
  fecha_retorno: string | null
  fecha_limite_legalizacion: string | null
  informe_ejecutivo: string
  legalizado_a_tiempo: boolean | null
  valor_reintegro: string
  solicitado_por: number
  aprobado_por: number | null
  fecha_creacion: string
  fecha_actualizacion: string
}

export type RangoEscalaViaticos = {
  id: number
  numero: number
  salario_desde: string
  salario_hasta: string | null
  valor_diario_dentro_depto: string
  valor_diario_fuera_depto: string
}

export type EscalaViaticos = {
  id: number
  empresa: number
  vigencia: number
  numero_resolucion: string
  fecha_resolucion: string
  activa: boolean
  rangos: RangoEscalaViaticos[]
}

export type ConfiguracionViaticos = {
  id: number
  empresa: number
  autoridad_comisionante: string
  cargo_autoridad: string
  dias_legalizacion: number
  departamento_sede: string
  municipio_sede: string
  rubro_viaticos: number | null
}

export type DocumentoViatico = {
  id: number
  comision: number
  tipo_documento: TipoDocumentoViatico
  numero_documento: string
  estado: 'BORRADOR' | 'EXPEDIDO' | 'ANULADO'
  version: number
  fecha_creacion: string
}

export type CalculoViaticosRequest = {
  empleado_id: number
  tipo_destino: TipoDestino
  dias_comision: number
  pernocta: boolean
  incluye_transporte: boolean
  valor_transporte?: number
}

export type CalculoViaticosResponse = {
  valor_diario: string
  factor_pernoctacion: string
  subtotal_viaticos: string
  valor_transporte: string
  valor_total: string
  rango_aplicado: RangoEscalaViaticos
}

export type ViaticosStats = {
  total_comisiones: number
  en_borrador: number
  solicitadas: number
  aprobadas: number
  en_comision: number
  pendientes_legalizacion: number
  legalizadas: number
  anuladas: number
  vencidas: number
  valor_total_aprobado: string
  valor_total_legalizado: string
}
