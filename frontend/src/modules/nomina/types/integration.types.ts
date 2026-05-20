/**
 * Tipos para integración del módulo de nómina con otros módulos del sistema
 * 
 * Este archivo define las interfaces y tipos necesarios para la integración con:
 * - Módulo de Beneficiarios
 * - Módulo Presupuestal
 * - Módulo Contable
 */

import type { Beneficiario } from '@/modules/beneficiarios/types/beneficiarios.types'
import type { RP, TipoPagoContraloria } from '@/modules/presupuestal/registros/types/rp.types'
import type { OP } from '@/modules/presupuestal/obligaciones/types/op.types'
import type { AsientoContable } from '@/modules/contabilidad/types/asiento-contable.types'
import type { Empleado } from './empleado.types'
import type { Novedad } from './novedad.types'

// ============================================================================
// INTEGRACIÓN CON BENEFICIARIOS
// ============================================================================

/**
 * Interfaz para convertir un beneficiario a empleado
 * Permite la migración de datos entre módulos
 */
export interface BeneficiarioToEmpleadoData {
  beneficiario: Beneficiario
  // Datos específicos de nómina que no están en beneficiarios
  tipo_contrato: string
  categoria: string
  salario_basico: number
  fecha_ingreso: string
  fecha_terminacion?: string
  tipo_jornada: string
  tipo_cuenta: string
  numero_cuenta: string
  banco: string
  // Información de seguridad social
  eps: string
  fondo_pension: string
  fondo_cesantias: string
  arl: string
  caja_compensacion: string
}

/**
 * Interfaz para sincronización de datos entre beneficiarios y empleados
 */
export interface SincronizacionBeneficiarioEmpleado {
  beneficiario_id: number
  empleado_id?: number
  tipo_sincronizacion: 'CREAR_EMPLEADO' | 'ACTUALIZAR_DATOS' | 'DESACTIVAR'
  campos_actualizados: string[]
  fecha_sincronizacion: string
  usuario_sincroniza: string
}

/**
 * Filtros para buscar beneficiarios que pueden convertirse en empleados
 */
export interface FiltrosBeneficiariosParaEmpleados {
  solo_tipo_empleado?: boolean
  solo_activos?: boolean
  search?: string
  exclude_empleado_ids?: number[]
}

// ============================================================================
// INTEGRACIÓN CON PRESUPUESTAL
// ============================================================================

/**
 * Interfaz para crear un RP (Registro Presupuestal) de nómina
 */
export interface CrearRPNominaData {
  // Datos básicos del RP
  vigencia_fiscal: number
  fecha_expedicion: string
  
  // Clasificación para nómina
  tipo_pago_contraloria: TipoPagoContraloria // TP1 para nómina
  fuente_financiacion: string
  
  // Información de la nómina
  periodo_nomina: {
    mes: number
    año: number
    tipo_quincena?: 'PRIMERA' | 'SEGUNDA'
  }
  
  // Detalle de empleados
  empleados: Array<{
    empleado_id: number
    beneficiario_id: number
    valor_devengado: number
    valor_descuentos: number
    valor_neto: number
  }>
  
  // Totales
  total_devengado: number
  total_descuentos: number
  total_neto: number
  
  // Información adicional
  observaciones?: string
  usuario_solicita: string
}

/**
 * Interfaz para validar disponibilidad presupuestal para nómina
 */
export interface ValidacionDisponibilidadNomina {
  vigencia_fiscal: number
  periodo_nomina: {
    mes: number
    año: number
  }
  valor_total_nomina: number
  rubros_presupuestales: Array<{
    rubro_id: number
    codigo: string
    nombre: string
    valor_disponible: number
    valor_requerido: number
    diferencia: number
  }>
  valida: boolean
  mensaje: string
}

/**
 * Interfaz para crear una OP (Obligación Presupuestal) de nómina
 */
export interface CrearOPNominaData {
  rp_id: number
  periodo_nomina: {
    mes: number
    año: number
    tipo_quincena?: 'PRIMERA' | 'SEGUNDA'
  }
  
  // Detalle de la obligación
  concepto_obligacion: string
  valor_bruto: number
  
  // Documentos soporte
  documentos_soporte: Array<{
    tipo: 'LIQUIDACION_NOMINA' | 'RELACION_EMPLEADOS' | 'OTRO'
    numero: string
    fecha: string
    descripcion: string
    valor: number
    archivo_url?: string
  }>
  
  // Información adicional
  observaciones?: string
  lugar_pago: string
}

// ============================================================================
// INTEGRACIÓN CON CONTABILIDAD
// ============================================================================

/**
 * Interfaz para generar asiento contable de nómina
 */
export interface GenerarAsientoNominaData {
  periodo_contable: string
  fecha_asiento: string
  descripcion: string
  
  // Origen del asiento
  origen: {
    tipo: 'LIQUIDACION_NOMINA' | 'PRESTACIONES_SOCIALES' | 'VALENCIA' | 'VACACIONES'
    documento_referencia: string
    periodo_nomina: {
      mes: number
      año: number
    }
  }
  
  // Detalles contables
  detalles: Array<{
    cuenta_contable: string
    nombre_cuenta: string
    nit_tercero?: string
    nombre_tercero?: string
    centro_costo?: string
    descripcion: string
    valor_debito: number
    valor_credito: number
  }>
  
  // Totales
  total_debito: number
  total_credito: number
  
  // Metadatos
  usuario_genera: string
  empresa: string
}

/**
 * Configuración para plantillas contables de nómina
 */
export interface PlantillaContableNomina {
  id: string
  nombre: string
  tipo: 'DEVENGADO' | 'DESCUENTO' | 'PRESTACIONES' | 'PARAFISCALES'
  activa: boolean
  
  // Detalles de la plantilla
  detalles: Array<{
    cuenta_contable: string
    nombre_cuenta: string
    naturaleza: 'DEBITO' | 'CREDITO'
    formula_calculo: string // Ej: "salario_basico", "ibc * 0.04", etc.
    centro_costo_fijo?: string
    exige_tercero: boolean
  }>
}

/**
 * Interfaz para conciliación entre nómina y contabilidad
 */
export interface ConciliacionNominaContable {
  periodo: {
    mes: number
    año: number
  }
  
  // Datos de nómina
  total_nomina: number
  total_devengado: number
  total_descuentos: number
  total_prestaciones: number
  
  // Datos contables
  asientos_generados: Array<{
    asiento_id: string
    numero_asiento: string
    fecha: string
    total_debito: number
    total_credito: number
    estado: string
  }>
  
  // Resultados de conciliación
  diferencia_devengado: number
  diferencia_descuentos: number
  diferencia_total: number
  conciliada: boolean
  
  // Observaciones
  observaciones?: string
  usuario_concilia: string
  fecha_conciliacion: string
}

// ============================================================================
// INTEGRACIÓN COMPLETA - FLUJO NOMINA
// ============================================================================

/**
 * Interfaz para el flujo completo de liquidación de nómina
 */
export interface FlujoLiquidacionNomina {
  // 1. Datos básicos
  periodo: {
    mes: number
    año: number
    tipo_quincena?: 'PRIMERA' | 'SEGUNDA' | 'COMPLETA'
  }
  
  // 2. Empleados y novedades
  empleados: Array<{
    empleado: Empleado
    novedades: Novedad[]
    calculos: {
      salario_basico: number
      devengos: Array<{
        concepto: string
        valor: number
        tipo: string
      }>
      descuentos: Array<{
        concepto: string
        valor: number
        tipo: string
      }>
      total_devengado: number
      total_descuentos: number
      neto_pagar: number
    }
  }>
  
  // 3. Resumen
  resumen: {
    total_empleados: number
    total_devengado: number
    total_descuentos: number
    total_neto: number
    total_prestaciones: number
    total_parafiscales: number
  }
  
  // 4. Documentos generados
  documentos: {
    rp?: RP
    op?: OP
    asiento_contable?: AsientoContable
    liquidacion_pdf?: string
  }
  
  // 5. Estado del proceso
  estado: 'PENDIENTE' | 'EN_PROCESO' | 'COMPLETADO' | 'ERROR'
  errores?: string[]
  
  // 6. Auditoría
  usuario_procesa: string
  fecha_proceso: string
}

// ============================================================================
// UTILIDADES Y HELPERS
// ============================================================================

/**
 * Opciones de configuración para integración
 */
export interface ConfiguracionIntegracionNomina {
  // Beneficiarios
  sincronizacion_automatica_beneficiarios: boolean
  crear_beneficiario_al_crear_empleado: boolean
  
  // Presupuestal
  validar_disponibilidad_al_liquidar: boolean
  generar_rp_automaticamente: boolean
  generar_op_automaticamente: boolean
  
  // Contable
  generar_asiento_automaticamente: boolean
  plantilla_contable_devengado: string
  plantilla_contable_descuentos: string
  plantilla_contable_prestaciones: string
  
  // General
  empresa_id: string
  vigencia_fiscal: number
}

/**
 * Resultado de una operación de integración
 */
export interface ResultadoIntegracion {
  exito: boolean
  mensaje: string
  datos?: Record<string, unknown>
  errores?: string[]
  advertencias?: string[]
}

/**
 * Tipos de eventos de integración para auditoría
 */
export const TipoEventoIntegracion = {
  EMPLEADO_CREADO_DESDE_BENEFICIARIO: 'EMPLEADO_CREADO_DESDE_BENEFICIARIO',
  EMPLEADO_ACTUALIZADO_DESDE_BENEFICIARIO: 'EMPLEADO_ACTUALIZADO_DESDE_BENEFICIARIO',
  RP_NOMINA_GENERADO: 'RP_NOMINA_GENERADO',
  OP_NOMINA_GENERADA: 'OP_NOMINA_GENERADA',
  ASIENTO_CONTABLE_NOMINA_GENERADO: 'ASIENTO_CONTABLE_NOMINA_GENERADO',
  LIQUIDACION_NOMINA_COMPLETADA: 'LIQUIDACION_NOMINA_COMPLETADA',
  CONCILIACION_NOMINA_CONTABLE: 'CONCILIACION_NOMINA_CONTABLE'
} as const

export type TipoEventoIntegracion = typeof TipoEventoIntegracion[keyof typeof TipoEventoIntegracion]

/**
 * Evento de auditoría para integración
 */
export interface EventoIntegracion {
  id: string
  tipo_evento: TipoEventoIntegracion
  descripcion: string
  datos_origen: Record<string, unknown>
  datos_destino: Record<string, unknown>
  usuario: string
  fecha: string
  ip_registro?: string
  exito: boolean
  errores?: string[]
}