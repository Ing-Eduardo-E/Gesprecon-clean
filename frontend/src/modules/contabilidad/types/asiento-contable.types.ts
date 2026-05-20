/**
 * Tipos para Asientos Contables
 */

import type { CamposAuditoria, EmpresaBase } from './contabilidad.types'
import type { PlanCuentas } from './plan-cuentas.types'
import type { PeriodoContable } from './periodo-contable.types'

// Enumeraciones para Asientos Contables
export const EstadoAsiento = {
  BORRADOR: 'BORRADOR',
  PENDIENTE: 'PENDIENTE',
  APROBADO: 'APROBADO',
  CONTABILIZADO: 'CONTABILIZADO',
  ANULADO: 'ANULADO'
} as const

export type EstadoAsientoType = typeof EstadoAsiento[keyof typeof EstadoAsiento]

export const TipoAsiento = {
  MANUAL: 'MANUAL',
  AUTOMATICO: 'AUTOMATICO',
  CIERRE: 'CIERRE',
  APERTURA: 'APERTURA',
  AJUSTE: 'AJUSTE',
  RECLASIFICACION: 'RECLASIFICACION',
  PRESUPUESTAL: 'PRESUPUESTAL',
  BENEFICIARIOS: 'BENEFICIARIOS'
} as const

export type TipoAsientoType = typeof TipoAsiento[keyof typeof TipoAsiento]

// Interfaz principal para Asiento Contable
export interface AsientoContable extends CamposAuditoria {
  numero: string
  tipo_asiento: TipoAsientoType
  descripcion: string
  descripcion_resumida: string
  fecha: string
  fecha_contabilizacion?: string
  estado: EstadoAsientoType
  usuario_aprobacion?: string
  fecha_aprobacion?: string
  comentarios_aprobacion?: string
  periodo: string | PeriodoContable
  documento_referencia?: string
  tipo_documento_referencia?: string
  origen_registro?: string
  id_origen?: string
  moneda: string
  tasa_cambio: number
  total_debito: number
  total_credito: number
  diferencia: number
  anulado: boolean
  fecha_anulacion?: string
  usuario_anulacion?: string
  motivo_anulacion?: string
  ip_registro?: string
  user_agent?: string
  empresa: string | EmpresaBase
  detalles?: DetalleAsiento[]
}

// Propiedades calculadas para Asiento Contable
export interface AsientoContableConPropiedades extends AsientoContable {
  esta_borrador: boolean
  esta_pendiente: boolean
  esta_aprobado: boolean
  esta_contabilizado: boolean
  esta_anulado: boolean
  puede_editarse: boolean
  puede_aprobarse: boolean
  puede_contabilizarse: boolean
  puede_anularse: boolean
  cuadra: boolean
  tiene_detalles: boolean
  numero_detalles: number
}

// Interfaz para Detalle de Asiento
export interface DetalleAsiento extends CamposAuditoria {
  asiento: string | AsientoContable
  cuenta: string | PlanCuentas
  descripcion: string
  valor_debito: number
  valor_credito: number
  nit_tercero?: string
  nombre_tercero?: string
  centro_costo?: string
  documento_referencia?: string
  origen_registro?: string
  id_origen?: string
  empresa: string | EmpresaBase
}

// Propiedades calculadas para Detalle de Asiento
export interface DetalleAsientoConPropiedades extends DetalleAsiento {
  valor_total: number
  naturaleza_movimiento: 'DEBITO' | 'CREDITO' | 'SIN_VALOR'
  tiene_valores: boolean
}

// Filtros para Asientos Contables
export interface FiltrosAsientosContables {
  search?: string
  numero?: string
  tipo_asiento?: TipoAsientoType
  estado?: EstadoAsientoType
  fecha_inicio?: string
  fecha_fin?: string
  periodo?: string
  cuenta?: string
  nit_tercero?: string
  centro_costo?: string
  documento_referencia?: string
  origen_registro?: string
  anulado?: boolean
  ordering?: string
  page?: number
  page_size?: number
}

// Formulario para crear/editar Asiento Contable
export interface FormularioAsientoContable {
  numero?: string
  tipo_asiento: TipoAsientoType
  descripcion: string
  descripcion_resumida?: string
  fecha: string
  periodo: string
  documento_referencia?: string
  tipo_documento_referencia?: string
  origen_registro?: string
  id_origen?: string
  moneda: string
  tasa_cambio: number
  detalles: FormularioDetalleAsiento[]
}

// Formulario para Detalle de Asiento
export interface FormularioDetalleAsiento {
  id?: string
  cuenta: string
  descripcion: string
  valor_debito: number
  valor_credito: number
  nit_tercero?: string
  nombre_tercero?: string
  centro_costo?: string
  documento_referencia?: string
  origen_registro?: string
  id_origen?: string
}

// Acciones sobre Asientos Contables
export interface AccionAsiento {
  tipo: 'aprobar' | 'contabilizar' | 'anular' | 'editar' | 'eliminar'
  asiento_id: string
  comentarios?: string
  motivo?: string
}

// Resultado de validación de asiento
export interface ResultadoValidacionAsiento {
  valido: boolean
  cuadra: boolean
  diferencia: number
  errores: string[]
  advertencias: string[]
  detalles_validos: number
  detalles_invalidos: number
}

// Resumen de asientos por período
export interface ResumenAsientosPeriodo {
  periodo: string
  total_asientos: number
  asientos_borrador: number
  asientos_pendientes: number
  asientos_aprobados: number
  asientos_contabilizados: number
  asientos_anulados: number
  total_debitos: number
  total_creditos: number
  diferencia: number
}

// Métricas de asientos contables
export interface MetricasAsientosContables {
  total_asientos: number
  asientos_hoy: number
  asientos_semana: number
  asientos_mes: number
  asientos_pendientes_aprobacion: number
  asientos_pendientes_contabilizacion: number
  promedio_diario: number
  tendencia_semanal: {
    dias: string[]
    cantidades: number[]
  }
  resumen_por_tipo: {
    tipo: TipoAsientoType
    cantidad: number
    total: number
  }[]
  resumen_por_estado: {
    estado: EstadoAsientoType
    cantidad: number
    porcentaje: number
  }[]
}

// Opciones de exportación de asientos
export interface OpcionesExportacionAsientos {
  formato: 'excel' | 'pdf' | 'csv'
  periodo?: string
  fecha_inicio?: string
  fecha_fin?: string
  tipo_asiento?: TipoAsientoType
  estado?: EstadoAsientoType
  incluir_detalles: boolean
  incluir_anulados: boolean
  ordering?: string
}

// Configuración de plantillas de asientos
export interface PlantillaAsiento {
  id: string
  nombre: string
  descripcion: string
  tipo_asiento: TipoAsientoType
  detalles_plantilla: DetallePlantillaAsiento[]
  activo: boolean
  empresa: string | EmpresaBase
}

export interface DetallePlantillaAsiento {
  cuenta: string | PlanCuentas
  descripcion: string
  porcentaje: number
  centro_costo?: string
  exige_nit: boolean
}

// Asiento automático generado
export interface AsientoAutomatico {
  id: string
  nombre_configuracion: string
  tipo_asiento: TipoAsientoType
  descripcion: string
  condiciones: CondicionAsientoAutomatico[]
  detalles: DetalleAsientoAutomatico[]
  activo: boolean
}

export interface CondicionAsientoAutomatico {
  campo: string
  operador: 'igual' | 'mayor' | 'menor' | 'contiene'
  valor: string | number
}

export interface DetalleAsientoAutomatico {
  cuenta: string | PlanCuentas
  descripcion: string
  formula_calculo: string
  centro_costo?: string
}