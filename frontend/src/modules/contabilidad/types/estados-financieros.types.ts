/**
 * Tipos para Estados Financieros
 */

import type { PeriodoContable } from './periodo-contable.types'
import type { PlanCuentas } from './plan-cuentas.types'

// Tipos de Estados Financieros
export const TipoEstadoFinanciero = {
  BALANCE_GENERAL: 'BALANCE_GENERAL',
  ESTADO_RESULTADOS: 'ESTADO_RESULTADOS',
  ESTADO_CAMBIOS_PATRIMONIO: 'ESTADO_CAMBIOS_PATRIMONIO',
  ESTADO_FLUJOS_EFECTIVO: 'ESTADO_FLUJOS_EFECTIVO',
  NOTAS_ESTADOS_FINANCIEROS: 'NOTAS_ESTADOS_FINANCIEROS'
} as const

export type TipoEstadoFinancieroType = typeof TipoEstadoFinanciero[keyof typeof TipoEstadoFinanciero]

// Formatos de presentación
export const FormatoPresentacion = {
  DETALLADO: 'DETALLADO',
  RESUMIDO: 'RESUMIDO',
  COMPARATIVO: 'COMPARATIVO',
  ANALITICO: 'ANALITICO'
} as const

export type FormatoPresentacionType = typeof FormatoPresentacion[keyof typeof FormatoPresentacion]

// Períodos de comparación
export const PeriodoComparacion = {
  PERIODO_ANTERIOR: 'PERIODO_ANTERIOR',
  MISMO_PERIODO_ANIO_ANTERIOR: 'MISMO_PERIODO_ANIO_ANTERIOR',
  ACUMULADO_ANIO: 'ACUMULADO_ANIO',
  PRESUPUESTO: 'PRESUPUESTO'
} as const

export type PeriodoComparacionType = typeof PeriodoComparacion[keyof typeof PeriodoComparacion]

// Interfaz base para Estados Financieros
export interface EstadoFinanciero {
  id: string
  tipo: TipoEstadoFinancieroType
  nombre: string
  descripcion?: string
  periodo: string | PeriodoContable
  periodo_comparacion?: string | PeriodoContable
  formato_presentacion: FormatoPresentacionType
  periodo_comparacion_tipo?: PeriodoComparacionType
  fecha_generacion: string
  generado_por: string
  moneda: string
  empresa: string
  version: number
  aprobado?: boolean
  fecha_aprobacion?: string
  aprobado_por?: string
}

// Balance General
export interface BalanceGeneral extends EstadoFinanciero {
  tipo: 'BALANCE_GENERAL'
  activo_corriente: SeccionBalance
  activo_no_corriente: SeccionBalance
  total_activo: number
  pasivo_corriente: SeccionBalance
  pasivo_no_corriente: SeccionBalance
  total_pasivo: number
  patrimonio: SeccionBalance
  total_pasivo_patrimonio: number
  cuadre: boolean
}

export interface SeccionBalance {
  nombre: string
  cuentas: CuentaEstadoFinanciero[]
  subtotal: number
}

// Estado de Resultados
export interface EstadoResultados extends EstadoFinanciero {
  tipo: 'ESTADO_RESULTADOS'
  ingresos_operacionales: SeccionResultados
  gastos_operacionales: SeccionResultados
  utilidad_operacional: number
  ingresos_no_operacionales: SeccionResultados
  gastos_no_operacionales: SeccionResultados
  utilidad_antes_impuestos: number
  impuestos: SeccionResultados
  utilidad_neta: number
  utilidad_por_accion?: number
}

export interface SeccionResultados {
  nombre: string
  cuentas: CuentaEstadoFinanciero[]
  subtotal: number
  porcentaje?: number
}

// Estado de Cambios en el Patrimonio
export interface EstadoCambiosPatrimonio extends EstadoFinanciero {
  tipo: 'ESTADO_CAMBIOS_PATRIMONIO'
  saldo_inicial_patrimonio: SeccionPatrimonio
  movimientos_periodo: MovimientoPatrimonio[]
  saldo_final_patrimonio: SeccionPatrimonio
}

export interface SeccionPatrimonio {
  capital_social: number
  reservas: number
  utilidades_retenidas: number
  utilidad_ejercicio: number
  total_patrimonio: number
}

export interface MovimientoPatrimonio {
  concepto: string
  capital_social: number
  reservas: number
  utilidades_retenidas: number
  utilidad_ejercicio: number
  total_movimiento: number
}

// Estado de Flujos de Efectivo
export interface EstadoFlujosEfectivo extends EstadoFinanciero {
  tipo: 'ESTADO_FLUJOS_EFECTIVO'
  actividades_operacion: SeccionFlujoEfectivo
  actividades_inversion: SeccionFlujoEfectivo
  actividades_financiacion: SeccionFlujoEfectivo
  aumento_neto_efectivo: number
  efectivo_inicial: number
  efectivo_final: number
  conciliacion_efectivo: ConciliacionEfectivo
}

export interface SeccionFlujoEfectivo {
  nombre: string
  flujos: FlujoEfectivo[]
  subtotal: number
}

export interface FlujoEfectivo {
  concepto: string
  monto: number
  tipo: 'entrada' | 'salida'
}

export interface ConciliacionEfectivo {
  efectivo_inicial_periodo: number
  aumento_neto_efectivo: number
  efectivo_final_periodo: number
  variacion_efectivo: number
}

// Notas a Estados Financieros
export interface NotasEstadosFinancieros extends EstadoFinanciero {
  tipo: 'NOTAS_ESTADOS_FINANCIEROS'
  notas: NotaEstadoFinanciero[]
}

export interface NotaEstadoFinanciero {
  numero: number
  titulo: string
  contenido: string
  cuenta_referencia?: string
  tabla_referencia?: string
}

// Cuenta en Estado Financiero
export interface CuentaEstadoFinanciero {
  cuenta: PlanCuentas
  nombre_mostrar: string
  codigo_mostrar: string
  saldo_actual: number
  saldo_anterior?: number
  variacion?: number
  porcentaje_variacion?: number
  nivel: number
  es_total: boolean
  tiene_detalle: boolean
  hijos?: CuentaEstadoFinanciero[]
}

// Filtros para Estados Financieros
export interface FiltrosEstadosFinancieros {
  tipo?: TipoEstadoFinancieroType
  periodo?: string
  periodo_comparacion?: string
  formato_presentacion?: FormatoPresentacionType
  aprobado?: boolean
  fecha_inicio?: string
  fecha_fin?: string
  ordering?: string
  page?: number
  page_size?: number
}

// Formulario para generar Estado Financiero
export interface FormularioEstadoFinanciero {
  tipo: TipoEstadoFinancieroType
  periodo: string
  periodo_comparacion?: string
  formato_presentacion: FormatoPresentacionType
  periodo_comparacion_tipo?: PeriodoComparacionType
  incluir_notas: boolean
  nivel_detalle: number
  moneda: string
  descripcion?: string
}

// Configuración de Estados Financieros
export interface ConfiguracionEstadoFinanciero {
  id: string
  tipo: TipoEstadoFinancieroType
  nombre_plantilla: string
  descripcion: string
  estructura: EstructuraEstadoFinanciero
  nivel_detalle_default: number
  formato_presentacion_default: FormatoPresentacionType
  incluir_comparacion_default: boolean
  activa: boolean
  empresa: string
}

export interface EstructuraEstadoFinanciero {
  secciones: EstructuraSeccion[]
  formulas: FormulaEstadoFinanciero[]
}

export interface EstructuraSeccion {
  id: string
  nombre: string
  tipo: 'ACTIVO' | 'PASIVO' | 'PATRIMONIO' | 'INGRESO' | 'GASTO' | 'FLUJO'
  nivel: number
  orden: number
  cuentas_incluidas: string[]
  subsecciones: EstructuraSeccion[]
  formula_calculo?: string
}

export interface FormulaEstadoFinanciero {
  id: string
  nombre: string
  descripcion: string
  formula: string
  variables: VariableFormula[]
}

export interface VariableFormula {
  nombre: string
  tipo: 'cuenta' | 'seccion' | 'constante'
  referencia: string
  descripcion: string
}

// Análisis de Estados Financieros
export interface AnalisisEstadosFinancieros {
  periodo_actual: PeriodoContable
  periodo_anterior?: PeriodoContable
  ratios_financieros: RatioFinanciero[]
  tendencias: TendenciaFinanciera[]
  comparacion_sector?: ComparacionSector
}

export interface RatioFinanciero {
  nombre: string
  formula: string
  valor_actual: number
  valor_anterior?: number
  variacion?: number
  interpretacion: string
  rango_ideal: {
    minimo: number
    maximo: number
  }
}

export interface TendenciaFinanciera {
  concepto: string
  valores: {
    periodo: string
    valor: number
  }[]
  tendencia: 'alcista' | 'bajista' | 'estable'
  variacion_porcentual: number
}

export interface ComparacionSector {
  industria: string
  promedio_sector: number
  posicion_empresa: number
  percentil: number
}

// Opciones de exportación de Estados Financieros
export interface OpcionesExportacionEstadosFinancieros {
  formato: 'excel' | 'pdf' | 'word'
  incluir_analisis_vertical: boolean
  incluir_analisis_horizontal: boolean
  incluir_ratios: boolean
  incluir_notas: boolean
  incluir_comparacion: boolean
  nivel_detalle: number
}

// Reporte de variaciones
export interface ReporteVariaciones {
  periodo_actual: PeriodoContable
  periodo_comparacion: PeriodoContable
  variaciones: VariacionCuenta[]
  resumen: {
    total_variacion_absoluta: number
    total_variacion_porcentual: number
    mayores_aumentos: VariacionCuenta[]
    mayores_disminuciones: VariacionCuenta[]
  }
}

export interface VariacionCuenta {
  cuenta: PlanCuentas
  valor_actual: number
  valor_anterior: number
  variacion_absoluta: number
  variacion_porcentual: number
  impacto_porcentual: number
}