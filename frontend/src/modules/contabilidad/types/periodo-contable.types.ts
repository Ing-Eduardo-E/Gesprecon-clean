/**
 * Tipos para Períodos Contables
 */

import type { CamposAuditoria, EmpresaBase } from './contabilidad.types'

// Enumeraciones para Períodos Contables
export const EstadoPeriodo = {
  ABIERTO: 'ABIERTO',
  CERRADO: 'CERRADO',
  BLOQUEADO: 'BLOQUEADO',
  EN_AJUSTE: 'EN_AJUSTE'
} as const

export type EstadoPeriodoType = typeof EstadoPeriodo[keyof typeof EstadoPeriodo]

export const TipoPeriodo = {
  MENSUAL: 'MENSUAL',
  BIMESTRAL: 'BIMESTRAL',
  TRIMESTRAL: 'TRIMESTRAL',
  SEMESTRAL: 'SEMESTRAL',
  ANUAL: 'ANUAL',
  ESPECIAL: 'ESPECIAL'
} as const

export type TipoPeriodoType = typeof TipoPeriodo[keyof typeof TipoPeriodo]

// Interfaz principal para Período Contable
export interface PeriodoContable extends CamposAuditoria {
  nombre_periodo: string
  codigo_periodo: string
  anio_fiscal: number
  mes_inicio: number
  mes_fin: number
  fecha_inicio: string
  fecha_fin: string
  tipo_periodo: TipoPeriodoType
  estado: EstadoPeriodoType
  fecha_cierre?: string
  usuario_cierre?: string
  notas_cierre?: string
  permite_ajustes: boolean
  fecha_limite_ajustes?: string
  moneda_funcional: string
  tasa_cambio: number
  periodo_anterior?: string | PeriodoContable
  version: number
  es_periodo_actual: boolean
  empresa: string | EmpresaBase
}

// Propiedades calculadas para Período Contable
export interface PeriodoContableConPropiedades extends PeriodoContable {
  duracion_dias: number
  duracion_meses: number
  esta_abierto: boolean
  esta_cerrado: boolean
  esta_bloqueado: boolean
  permite_movimientos: boolean
  dias_restantes_cierre: number
  nombre_mes_inicio: string
  nombre_mes_fin: string
}

// Filtros para Períodos Contables
export interface FiltrosPeriodosContables {
  search?: string
  anio_fiscal?: number
  tipo_periodo?: TipoPeriodoType
  estado?: EstadoPeriodoType
  es_periodo_actual?: boolean
  fecha_inicio?: string
  fecha_fin?: string
  ordering?: string
  page?: number
  page_size?: number
}

// Formulario para crear/editar Período Contable
export interface FormularioPeriodoContable {
  nombre_periodo: string
  codigo_periodo?: string
  anio_fiscal: number
  mes_inicio: number
  mes_fin: number
  fecha_inicio: string
  fecha_fin: string
  tipo_periodo: TipoPeriodoType
  permite_ajustes: boolean
  fecha_limite_ajustes?: string
  moneda_funcional: string
  tasa_cambio: number
  periodo_anterior?: string
  es_periodo_actual: boolean
}

// Acciones sobre Períodos Contables
export interface AccionPeriodo {
  tipo: 'abrir' | 'cerrar' | 'bloquear' | 'desbloquear' | 'editar' | 'eliminar'
  periodo_id: string
  notas?: string
  motivo?: string
}

// Resultado de validación de cierre
export interface ResultadoValidacionCierre {
  puede_cerrarse: boolean
  mensaje: string
  advertencias: string[]
  movimientos_pendientes: number
  asientos_sin_contabilizar: number
}

// Resumen de períodos
export interface ResumenPeriodos {
  total_periodos: number
  periodos_abiertos: number
  periodos_cerrados: number
  periodos_bloqueados: number
  periodos_en_ajuste: number
  periodo_actual?: PeriodoContable
  proximo_periodo?: PeriodoContable
  ultimo_cierre?: PeriodoContable
}

// Métricas de períodos contables
export interface MetricasPeriodosContables {
  total_periodos: number
  periodos_anio_actual: number
  periodos_anio_anterior: number
  promedio_duracion: number
  dias_ultimo_cierre: number
  dias_proximo_cierre: number
  resumen_por_estado: {
    estado: EstadoPeriodoType
    cantidad: number
    porcentaje: number
  }[]
  resumen_por_tipo: {
    tipo: TipoPeriodoType
    cantidad: number
    porcentaje: number
  }[]
}

// Configuración de períodos automáticos
export interface ConfiguracionPeriodosAutomaticos {
  id: string
  nombre: string
  tipo_periodo: TipoPeriodoType
  mes_inicio: number
  duracion_meses: number
  automatico: boolean
  dias_aviso_cierre: number
  plantilla_cierre?: string
  activo: boolean
  empresa: string | EmpresaBase
}

// Calendario de períodos
export interface CalendarioPeriodos {
  anio: number
  periodos: CalendarioMesPeriodo[]
}

export interface CalendarioMesPeriodo {
  mes: number
  nombre_mes: string
  periodo?: PeriodoContable
  dias_habiles: number
  dias_transcurridos: number
  dias_restantes: number
  estado: 'sin_periodo' | 'futuro' | 'actual' | 'cerrado' | 'bloqueado'
}

// Reporte de evolución de períodos
export interface EvolucionPeriodos {
  periodos: EvolucionPeriodoItem[]
  totales: {
    total_debitos: number
    total_creditos: number
    total_asientos: number
  }
}

export interface EvolucionPeriodoItem {
  periodo: PeriodoContable
  total_debitos: number
  total_creditos: number
  total_asientos: number
  variacion_debitos: number
  variacion_creditos: number
  variacion_asientos: number
}

// Comparación de períodos
export interface ComparacionPeriodos {
  periodo_actual: PeriodoContable
  periodo_anterior?: PeriodoContable
  mismo_periodo_anio_anterior?: PeriodoContable
  metricas: {
    total_debitos: {
      actual: number
      anterior?: number
      variacion?: number
      porcentaje_variacion?: number
    }
    total_creditos: {
      actual: number
      anterior?: number
      variacion?: number
      porcentaje_variacion?: number
    }
    total_asientos: {
      actual: number
      anterior?: number
      variacion?: number
      porcentaje_variacion?: number
    }
  }
}