/**
 * Tipos para Plan de Cuentas
 */

import type { CamposAuditoria, EmpresaBase } from './contabilidad.types'

// Enumeraciones para Plan de Cuentas
export const ClaseCuenta = {
  ACTIVO: '1',
  PASIVO: '2',
  PATRIMONIO: '3',
  INGRESOS: '4',
  GASTOS: '5',
  CUENTAS_ORDEN: '6',
  RESULTADOS_EJERCICIOS_ANTERIORES: '7'
} as const

export type ClaseCuentaType = typeof ClaseCuenta[keyof typeof ClaseCuenta]

export const NaturalezaCuenta = {
  DEUDORA: 'DEUDORA',
  ACREEDORA: 'ACREEDORA',
  MIXTA: 'MIXTA'
} as const

export type NaturalezaCuentaType = typeof NaturalezaCuenta[keyof typeof NaturalezaCuenta]

export const TipoCuenta = {
  BALANCE: 'BALANCE',
  RESULTADO: 'RESULTADO',
  ORDEN: 'ORDEN'
} as const

export type TipoCuentaType = typeof TipoCuenta[keyof typeof TipoCuenta]

// Interfaz principal para Plan de Cuentas
export interface PlanCuentas extends CamposAuditoria {
  codigo: string
  codigo_completo: string
  nombre_cuenta: string
  nivel: number
  clase: ClaseCuentaType
  grupo?: string
  subgrupo?: string
  cuenta?: string
  subcuenta?: string
  auxiliar?: string
  cuenta_padre?: string | PlanCuentas
  naturaleza: NaturalezaCuentaType
  tipo_cuenta: TipoCuentaType
  exige_nit: boolean
  exige_centro_costo: boolean
  exige_documento_referencia: boolean
  permite_movimientos: boolean
  es_cuenta_consolidadora: boolean
  es_cuenta_ajuste: boolean
  nicsp_referencia?: string
  cgn_referencia?: string
  descripcion?: string
  moneda_funcional: string
  permite_auxiliares: boolean
  maximo_auxiliares?: number
  empresa: string | EmpresaBase
}

// Propiedades calculadas
export interface PlanCuentasConPropiedades extends PlanCuentas {
  codigo_formateado: string
  es_cuenta_mayor: boolean
  es_cuenta_detalle: boolean
  tiene_hijos: boolean
  ruta_completa: string
  cuentas_hijas?: PlanCuentas[]
}

// Catálogo maestro de cuentas
export interface CatalogoCuentasMaestro {
  id: string
  codigo_completo: string
  nombre_cuenta: string
  nivel: number
  clase: ClaseCuentaType
  naturaleza: NaturalezaCuentaType
  descripcion?: string
  nicsp_referencia?: string
  cgn_referencia?: string
  activo: boolean
}

// Filtros para Plan de Cuentas
export interface FiltrosPlanCuentas {
  search?: string
  clase?: ClaseCuentaType
  nivel?: number
  naturaleza?: NaturalezaCuentaType
  tipo_cuenta?: TipoCuentaType
  permite_movimientos?: boolean
  es_cuenta_consolidadora?: boolean
  cuenta_padre?: string
  ordering?: string
  page?: number
  page_size?: number
}

// Formulario para crear/editar Plan de Cuentas
export interface FormularioPlanCuentas {
  codigo: string
  nombre_cuenta: string
  nivel: number
  clase: ClaseCuentaType
  grupo?: string
  subgrupo?: string
  cuenta?: string
  subcuenta?: string
  auxiliar?: string
  cuenta_padre?: string
  naturaleza: NaturalezaCuentaType
  exige_nit: boolean
  exige_centro_costo: boolean
  exige_documento_referencia: boolean
  permite_movimientos: boolean
  es_cuenta_consolidadora: boolean
  es_cuenta_ajuste: boolean
  nicsp_referencia?: string
  cgn_referencia?: string
  descripcion?: string
  moneda_funcional: string
  permite_auxiliares: boolean
  maximo_auxiliares?: number
}

// Opciones de importación
export interface OpcionesImportacionPlanCuentas {
  archivo: File
  sobreescribir_existentes: boolean
  validar_estructura: boolean
  crear_cuentas_padre: boolean
}

// Resultado de validación de importación
export interface ResultadoValidacionImportacion {
  valido: boolean
  errores: string[]
  advertencias: string[]
  total_registros: number
  registros_validos: number
  registros_invalidos: number
  vista_previa?: PlanCuentas[]
}

// Estructura jerárquica para árbol de cuentas
export interface NodoArbolCuentas {
  id: string
  codigo: string
  nombre: string
  nivel: number
  clase: ClaseCuentaType
  naturaleza: NaturalezaCuentaType
  tipo: TipoCuentaType
  hijos: NodoArbolCuentas[]
  expandido?: boolean
  seleccionado?: boolean
}

// Resumen de cuentas por clase
export interface ResumenCuentasPorClase {
  clase: ClaseCuentaType
  nombre_clase: string
  total_cuentas: number
  cuentas_activas: number
  cuentas_inactivas: number
  saldo_total: number
}

// Métricas del Plan de Cuentas
export interface MetricasPlanCuentas {
  total_cuentas: number
  cuentas_activas: number
  cuentas_inactivas: number
  cuentas_nivel_1: number
  cuentas_nivel_2: number
  cuentas_nivel_3: number
  cuentas_nivel_4: number
  cuentas_nivel_5: number
  cuentas_nivel_6: number
  resumen_por_clase: ResumenCuentasPorClase[]
}