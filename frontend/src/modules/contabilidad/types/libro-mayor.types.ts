/**
 * Tipos para Libro Mayor
 */

import type { CamposAuditoria, EmpresaBase } from './contabilidad.types'
import type { PlanCuentas } from './plan-cuentas.types'
import type { PeriodoContable } from './periodo-contable.types'

// Interfaz principal para Libro Mayor
export interface LibroMayor extends CamposAuditoria {
  cuenta: string | PlanCuentas
  periodo: string | PeriodoContable
  saldo_inicial_debito: number
  saldo_inicial_credito: number
  total_debitos_periodo: number
  total_creditos_periodo: number
  saldo_final_debito: number
  saldo_final_credito: number
  saldo_neto_deudor: number
  saldo_neto_acreedor: number
  ultimo_movimiento_fecha?: string
  ultimo_movimiento_numero?: string
  conciliado: boolean
  fecha_conciliacion?: string
  usuario_conciliacion?: string
  notas_conciliacion?: string
  empresa: string | EmpresaBase
}

// Propiedades calculadas para Libro Mayor
export interface LibroMayorConPropiedades extends LibroMayor {
  saldo_inicial_neto: number
  saldo_final_neto: number
  saldo_neto: number
  tiene_saldo_deudor: boolean
  tiene_saldo_acreedor: boolean
  esta_conciliado: boolean
  naturaleza_saldo: 'DEUDOR' | 'ACREEDOR' | 'CERO'
  movimiento_neto_periodo: number
}

// Filtros para Libro Mayor
export interface FiltrosLibroMayor {
  search?: string
  cuenta?: string
  periodo?: string
  clase_cuenta?: string
  naturaleza_cuenta?: string
  conciliado?: boolean
  saldo_cero?: boolean
  fecha_inicio?: string
  fecha_fin?: string
  ordering?: string
  page?: number
  page_size?: number
}

// Formulario para conciliación
export interface FormularioConciliacion {
  libro_mayor_id: string
  conciliado: boolean
  fecha_conciliacion?: string
  notas_conciliacion?: string
}

// Movimientos del período
export interface MovimientoPeriodo {
  id: string
  asiento: string
  fecha: string
  descripcion: string
  valor_debito: number
  valor_credito: number
  naturaleza_movimiento: 'DEBITO' | 'CREDITO'
  documento_referencia?: string
  nit_tercero?: string
  nombre_tercero?: string
  centro_costo?: string
}

// Resumen de movimientos
export interface ResumenMovimientos {
  numero_movimientos: number
  total_movimientos: number
  primer_movimiento?: MovimientoPeriodo
  ultimo_movimiento?: MovimientoPeriodo
  movimientos_por_tipo: {
    tipo_asiento: string
    count: number
    total: number
  }[]
}

// Cuentas bancarias para conciliación
export interface CuentaBancaria extends CamposAuditoria {
  numero_cuenta: string
  tipo_cuenta: 'AHORROS' | 'CORRIENTE' | 'DIGITAL'
  banco: string
  codigo_banco?: string
  nombre_titular: string
  identificacion_titular?: string
  moneda: string
  cuenta_contable: string | PlanCuentas
  activa: boolean
  fecha_apertura?: string
  fecha_cierre?: string
  empresa: string | EmpresaBase
}

// Propiedades calculadas para Cuenta Bancaria
export interface CuentaBancariaConPropiedades extends CuentaBancaria {
  esta_activa: boolean
  descripcion_completa: string
}

// Conciliación bancaria
export interface ConciliacionBancaria extends CamposAuditoria {
  cuenta_bancaria: string | CuentaBancaria
  periodo: string | PeriodoContable
  fecha_conciliacion: string
  fecha_corte_banco: string
  saldo_libros: number
  saldo_banco: number
  diferencia: number
  depositos_no_acreditados: number
  cheques_no_pagados: number
  notas_debito_no_registradas: number
  notas_credito_no_registradas: number
  comisiones_no_registradas: number
  estado: 'BORRADOR' | 'PROCESO' | 'CONCILIADO' | 'REVISADO' | 'APROBADO'
  usuario_aprobacion?: string
  fecha_aprobacion?: string
  observaciones?: string
  empresa: string | EmpresaBase
}

// Propiedades calculadas para Conciliación Bancaria
export interface ConciliacionBancariaConPropiedades extends ConciliacionBancaria {
  esta_conciliado: boolean
  diferencia_significativa: boolean
  saldo_conciliado: number
}

// Filtros para Conciliaciones Bancarias
export interface FiltrosConciliacionesBancarias {
  search?: string
  cuenta_bancaria?: string
  periodo?: string
  estado?: string
  fecha_inicio?: string
  fecha_fin?: string
  ordering?: string
  page?: number
  page_size?: number
}

// Formulario para Conciliación Bancaria
export interface FormularioConciliacionBancaria {
  cuenta_bancaria: string
  periodo: string
  fecha_conciliacion: string
  fecha_corte_banco: string
  saldo_libros: number
  saldo_banco: number
  depositos_no_acreditados: number
  cheques_no_pagados: number
  notas_debito_no_registradas: number
  notas_credito_no_registradas: number
  comisiones_no_registradas: number
  observaciones?: string
}

// Resumen de libro mayor
export interface ResumenLibroMayor {
  periodo: string
  total_cuentas: number
  cuentas_con_saldo: number
  cuentas_conciliadas: number
  saldo_total_deudor: number
  saldo_total_acreedor: number
  total_debitos_periodo: number
  total_creditos_periodo: number
  cuentas_por_conciliar: number
  diferencia_conciliacion: number
}

// Métricas de libro mayor
export interface MetricasLibroMayor {
  total_cuentas: number
  cuentas_activas: number
  cuentas_con_saldo: number
  cuentas_conciliadas: number
  saldo_total: number
  porcentaje_conciliacion: number
  total_movimientos_mes: number
  promedio_movimientos_diario: number
  cuentas_con_diferencias: number
  resumen_por_clase: {
    clase: string
    nombre_clase: string
    total_cuentas: number
    saldo_total: number
    porcentaje: number
  }[]
}

// Balance de comprobación
export interface BalanceComprobacion {
  periodo: string
  fecha_generacion: string
  cuentas: BalanceComprobacionCuenta[]
  totales: {
    total_saldos_iniciales_debito: number
    total_saldos_iniciales_credito: number
    total_movimientos_debito: number
    total_movimientos_credito: number
    total_saldos_finales_debito: number
    total_saldos_finales_credito: number
  }
  cuadra: boolean
  diferencia: number
}

export interface BalanceComprobacionCuenta {
  cuenta: PlanCuentas
  saldo_inicial_debito: number
  saldo_inicial_credito: number
  movimiento_debito: number
  movimiento_credito: number
  saldo_final_debito: number
  saldo_final_credito: number
  saldo_neto: number
}

// Mayor auxiliar
export interface MayorAuxiliar {
  cuenta: PlanCuentas
  periodo: PeriodoContable
  movimientos: MovimientoPeriodo[]
  resumen: {
    saldo_inicial: number
    total_debitos: number
    total_creditos: number
    saldo_final: number
    numero_movimientos: number
  }
}

// Opciones de exportación de libro mayor
export interface OpcionesExportacionLibroMayor {
  formato: 'excel' | 'pdf' | 'csv'
  periodo?: string
  cuenta?: string
  incluir_cuentas_saldo_cero: boolean
  incluir_movimientos: boolean
  nivel_detalle: 'resumido' | 'detallado'
  ordering?: string
}

// Reporte de conciliaciones
export interface ReporteConciliaciones {
  periodo: string
  fecha_generacion: string
  conciliaciones: ConciliacionBancaria[]
  resumen: {
    total_cuentas: number
    cuentas_conciliadas: number
    cuentas_pendientes: number
    saldo_total_libros: number
    saldo_total_banco: number
    diferencia_total: number
    porcentaje_conciliacion: number
  }
}