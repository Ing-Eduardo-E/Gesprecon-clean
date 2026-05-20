/**
 * Tipos para Comprobantes de Egreso de Nómina y Pago PILA
 */

import type { FiltrosBase, FiltrosFecha } from './contabilidad.types'

// ── Estados ──
export const EstadoEgresoNomina = {
  BORRADOR: 'BORRADOR',
  APROBADO: 'APROBADO',
  PAGADO: 'PAGADO',
  ANULADO: 'ANULADO',
} as const

export type EstadoEgresoNominaType = typeof EstadoEgresoNomina[keyof typeof EstadoEgresoNomina]

export const EstadoPILA = {
  BORRADOR: 'BORRADOR',
  LIQUIDADO: 'LIQUIDADO',
  PAGADO: 'PAGADO',
  ANULADO: 'ANULADO',
} as const

export type EstadoPILAType = typeof EstadoPILA[keyof typeof EstadoPILA]

// ── Comprobante Egreso Nómina ──
export interface DetalleEgresoNomina {
  id: number
  egreso: number
  nomina_empleado: number
  beneficiario: number
  beneficiario_nombre: string
  beneficiario_identificacion: string
  empleado_codigo: string
  tipo_concepto: 'DEVENGADO' | 'DEDUCCION' | 'APORTE_PATRONAL'
  tipo_concepto_display: string
  concepto: string
  valor: string
}

export interface ComprobanteEgresoNomina {
  id: number
  empresa: number
  periodo_nomina: number
  comprobante_contable: number | null
  pago_presupuestal: number | null
  numero: number
  fecha: string
  concepto: string
  estado: EstadoEgresoNominaType
  estado_display: string
  total_devengados: string
  total_deducciones: string
  total_neto: string
  creado_por: number | null
  created_at: string
  updated_at: string
  detalles: DetalleEgresoNomina[]
}

// ── Comprobante Pago PILA ──
export interface DetalleEmpleadoPILA {
  id: number
  comprobante: number
  nomina_empleado: number
  beneficiario: number
  beneficiario_nombre: string
  beneficiario_identificacion: string
  ibc_salud: string
  ibc_pension: string
  ibc_arl: string
  aporte_salud_empleado: string
  aporte_salud_patronal: string
  aporte_pension_empleado: string
  aporte_pension_patronal: string
  aporte_arl: string
  aporte_caja: string
  aporte_icbf: string
  aporte_sena: string
  aporte_esap: string
  aporte_men: string
  fondo_solidaridad: string
  fondo_subsistencia: string
  total_empleado: string
}

export interface ComprobantePagoPILA {
  id: number
  empresa: number
  periodo_nomina: number
  comprobante_contable: number | null
  pago_presupuestal: number | null
  numero: number
  fecha_liquidacion: string
  fecha_pago: string | null
  periodo_cotizacion: string
  numero_planilla: string
  estado: EstadoPILAType
  estado_display: string
  total_aportes_salud: string
  total_aportes_pension: string
  total_aportes_arl: string
  total_parafiscales: string
  total_general: string
  creado_por: number | null
  created_at: string
  updated_at: string
  detalles_empleado: DetalleEmpleadoPILA[]
}

// ── Filtros ──
export interface FiltrosEgresoNomina extends FiltrosBase, FiltrosFecha {
  estado?: EstadoEgresoNominaType
}

export interface FiltrosPILA extends FiltrosBase {
  estado?: EstadoPILAType
  periodo_cotizacion?: string
}

// ── Reporte por Empleado ──
export interface EgresoEmpleadoAgrupado {
  egreso_id: number
  egreso_numero: number
  egreso_fecha: string
  egreso_concepto: string
  egreso_estado: string
  detalles: DetalleEgresoNomina[]
}
