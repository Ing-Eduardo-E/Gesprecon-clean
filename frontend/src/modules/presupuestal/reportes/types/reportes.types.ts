/**
 * Tipos para Reportes Presupuestales
 * 
 * Nomenclatura de columnas:
 * - M.A. = Meses Anteriores (acumulado desde inicio del año hasta período anterior)
 * - E.M. = Este Mes/Período (modificaciones del período seleccionado)
 * - Total = M.A. + E.M.
 */

export interface RubroModificacion {
  id: number
  codigo: string
  nombre: string
  nivel: number
  tipo: 'A' | 'C'
  presupuesto_inicial: number
  adiciones: {
    ma: number  // Meses Anteriores
    em: number  // Este Mes/Período
    total: number
  }
  reducciones: {
    ma: number  // Meses Anteriores
    em: number  // Este Mes/Período
    total: number
  }
  // Traslados: Solo aplican para presupuesto de GASTOS
  traslados?: {
    creditos: {
      ma: number   // Créditos Meses Anteriores
      em: number   // Créditos Este Mes/Período
      total: number
    }
    contracreditos: {
      ma: number   // Contracréditos Meses Anteriores
      em: number   // Contracréditos Este Mes/Período
      total: number
    }
  }
  presupuesto_modificado: number
  // Apropiación Final = Presupuesto Modificado (alias para claridad)
  apropiacion_final?: number
}

/**
 * Rubro con datos de ejecución (para reporte de ejecución de ingresos)
 */
export interface RubroEjecucion {
  id: number
  codigo: string
  nombre: string
  nivel: number
  tipo: 'A' | 'C'
  presupuesto_inicial: number
  adiciones: {
    ma: number
    em: number
    total: number
  }
  reducciones: {
    ma: number
    em: number
    total: number
  }
  saldo_final: number  // Apropiación definitiva después de modificaciones
  ejecucion: {
    ma: number   // Recaudos Meses Anteriores
    em: number   // Recaudos Este Mes/Período
    total: number
  }
  presupuesto_por_ejecutar: number  // saldo_final - ejecucion.total
}

export interface TotalesReporte {
  presupuesto_inicial: number
  total_adiciones: number
  total_reducciones: number
  // Solo para gastos
  total_creditos?: number
  total_contracreditos?: number
  presupuesto_modificado: number
  apropiacion_final?: number
}

/**
 * Totales para reporte de ejecución de ingresos
 */
export interface TotalesEjecucionIngresos {
  presupuesto_inicial: number
  total_adiciones: number
  total_reducciones: number
  saldo_final: number
  ejecucion_ma: number
  ejecucion_em: number
  total_ejecutado: number
  presupuesto_por_ejecutar: number
}

export interface ReporteModificaciones {
  titulo: string
  subtitulo: string
  periodo: {
    fecha_inicio: string
    fecha_fin: string
    // Período separado M.A./E.M.
    meses_anteriores?: {
      inicio: string | null
      fin: string | null
    }
    este_mes?: {
      inicio: string
      fin: string
    }
  }
  vigencia: number
  totales: TotalesReporte
  rubros: RubroModificacion[]
}

/**
 * Reporte de Ejecución Presupuestal de Ingresos
 */
export interface ReporteEjecucionIngresos {
  titulo: string
  subtitulo: string
  periodo: {
    meses_anteriores?: {
      inicio: string | null
      fin: string | null
    }
    este_mes?: {
      inicio: string
      fin: string
    }
  }
  vigencia: number
  totales: TotalesEjecucionIngresos
  rubros: RubroEjecucion[]
}

export interface SaldoRubroActualizado {
  rubro_id: number
  codigo_completo: string
  nombre_cuenta: string
  tipo_presupuesto: 'INGRESO' | 'GASTO'
  presupuesto_inicial: number
  presupuesto_modificado: number
  ejecutado: number
  disponible: number
  modificaciones: {
    adiciones: number
    reducciones: number
    creditos: number
    contracreditos: number
  }
}

export interface VerificacionDisponibilidad {
  disponible: boolean
  saldo_actual: number
  monto_solicitado: number
  mensaje: string
}

/**
 * Rubro con datos de disponibilidad (apropiación vs CDPs certificados)
 */
export interface RubroDisponibilidad {
  id: number
  codigo: string
  nombre: string
  nivel: number
  tipo: 'A' | 'C'
  presupuesto_inicial: number
  adiciones: {
    ma: number
    em: number
    total: number
  }
  reducciones: {
    ma: number
    em: number
    total: number
  }
  // Traslados: Solo aplican para presupuesto de GASTOS
  traslados?: {
    creditos: number
    contracreditos: number
  }
  presupuesto_modificado: number  // Apropiación Final
  cdps_certificados: {
    ma: number   // CDPs certificados Meses Anteriores (histórico)
    em: number   // CDPs certificados Este Mes/Período (histórico)
    total: number // Total histórico de CDPs certificados
  }
  // Estado contable actual (incluye efecto de liberaciones)
  estado_contable: {
    ejecutado: number          // RPs expedidos (después de liberaciones)
    cdps_reservados: number    // CDPs reservados actualmente (después de liberaciones)
    disponible: number         // Saldo disponible real
  }
  saldo_disponible: number  // Saldo disponible real (refleja liberaciones)
}

/**
 * Totales para reporte de disponibilidad presupuestal
 */
export interface TotalesDisponibilidad {
  presupuesto_inicial: number
  total_adiciones: number
  total_reducciones: number
  total_creditos?: number
  total_contracreditos?: number
  presupuesto_modificado: number
  cdps_certificados_ma: number
  cdps_certificados_em: number
  total_cdps_certificados: number
  ejecutado: number           // Total ejecutado (después de liberaciones)
  cdps_reservados: number     // Total CDPs reservados (después de liberaciones)
  saldo_disponible: number    // Saldo disponible real (refleja liberaciones)
}

/**
 * Reporte de Disponibilidad Presupuestal
 */
export interface ReporteDisponibilidad {
  titulo: string
  subtitulo: string
  periodo: {
    meses_anteriores?: {
      inicio: string | null
      fin: string | null
    }
    este_mes?: {
      inicio: string
      fin: string
    }
  }
  vigencia: number
  totales: TotalesDisponibilidad
  rubros: RubroDisponibilidad[]
}

export type TipoReporte = 'ingresos' | 'gastos'

/**
 * Tipos para Reporte de Movimientos y Saldos Mensuales
 */

export interface MovimientoMensual {
  mes: number // 1-12
  nombre_mes: string // "Enero", "Febrero", etc.
  movimientos: number // Total de movimientos del mes (adiciones - reducciones)
  saldo_final: number // Saldo al final del mes
}

export interface RubroMovimientosMensuales {
  id: number
  codigo: string
  nombre: string
  nivel: number
  tipo: 'A' | 'C'
  saldo_inicial: number // Saldo al inicio del rango de fechas
  movimientos_por_mes: MovimientoMensual[]
  saldo_final_periodo: number // Saldo al final del rango completo
}

export interface TotalesMovimientosMensuales {
  saldo_inicial_total: number
  movimientos_por_mes: Array<{
    mes: number
    nombre_mes: string
    total_movimientos: number
    saldo_final: number
  }>
  saldo_final_total: number
}

export interface ReporteMovimientosMensuales {
  titulo: string
  subtitulo: string
  fecha_inicio: string
  fecha_fin: string
  vigencia: number
  rubros: RubroMovimientosMensuales[]
  totales: TotalesMovimientosMensuales
}

/**
 * Tipos para Reporte de CDPs por Rubro
 */

export interface CDPRubro {
  id: number
  numero_cdp: string
  fecha_elaboracion: string | null
  fecha_expedicion: string | null
  objeto: string
  valor_cdp: number // Valor total del CDP
  valor_rubro: number // Valor asignado a este rubro específico
  estado: 'ELABORADO' | 'CERTIFICADO' | 'ANULADO'
  elaborado_por: string | null
  es_multirrubro: boolean
  cantidad_rubros: number
  beneficiario: string | null
  beneficiario_nit: string | null
  observaciones: string | null
  motivo_anulacion: string | null
}

export interface RubroInfoCDPs {
  id: number
  codigo_completo: string
  nombre: string
  presupuesto_inicial: number
  presupuesto_actual: number
  ejecutado: number
  disponible: number
}

export interface EstadisticasCDPsRubro {
  cantidad_cdps: number
  valor_historico: number      // Valor ORIGINAL de los CDPs (inmutable)
  valor_real: number            // Valor DESPUÉS de liberaciones (ejecutado en RPs)
  liberaciones: number          // Diferencia liberada (valor_historico - valor_real)
  valor_total: number           // Mantener para compatibilidad (= valor_historico)
  valor_certificados: number
  valor_elaborados: number
  valor_anulados: number
}

export interface ReporteCDPsPorRubro {
  titulo: string
  rubro: RubroInfoCDPs
  vigencia: number
  periodo?: {
    fecha_desde: string | null
    fecha_hasta: string | null
  }
  filtros?: {
    estado: string
  }
  estadisticas: EstadisticasCDPsRubro
  cdps: CDPRubro[]
}

/**
 * Tipos para Reporte de RPs por Rubro
 */

export interface RPRubro {
  id: number
  numero_rp: string
  fecha_expedicion: string | null
  fecha_creacion: string | null
  objeto_contractual: string
  valor_total_rp: number // Valor total del RP
  valor_rubro: number // Valor asignado a este rubro específico
  estado: 'BORRADOR' | 'EXPEDIDO' | 'ANULADO' | 'EJECUTADO' | 'PARCIALMENTE_EJECUTADO'
  tipo_contrato: string
  modalidad_seleccion: string | null
  numero_contrato: string | null
  plazo_ejecucion: number | null
  cdp_numero: string | null
  cdp_fecha: string | null
  beneficiario_nombre: string | null
  beneficiario_documento: string | null
  numero_obligaciones?: number
  valor_obligado?: number
  saldo_por_obligar?: number
  es_multirrubro: boolean
  cantidad_rubros: number
  elaborado_por: string | null
  observaciones: string | null
  motivo_anulacion: string | null
}

export interface RubroInfoRPs {
  id: number
  codigo_completo: string
  nombre: string
  presupuesto_inicial: number
  presupuesto_actual: number
  comprometido_cdps: number // Total comprometido en CDPs
  comprometido_rps: number // Total comprometido en RPs
  disponible_cdps: number // Disponible para nuevos CDPs
  disponible_rps: number // Disponible para nuevos RPs (CDPs - RPs)
}

export interface EstadisticasRPsRubro {
  cantidad_rps: number
  valor_total: number
  valor_expedidos: number
  valor_borradores: number
  valor_anulados: number
  valor_ejecutados: number
  valor_parcialmente_ejecutados: number
  cantidad_contratos: number
  valor_obligado_total: number
  saldo_por_obligar_total: number
}

export interface ReporteRPsPorRubro {
  titulo: string
  rubro: RubroInfoRPs
  vigencia: number
  periodo?: {
    fecha_desde: string | null
    fecha_hasta: string | null
  }
  filtros?: {
    estado: string
    tipo_contrato: string
  }
  estadisticas: EstadisticasRPsRubro
  rps: RPRubro[]
}

/**
 * Tipos para Reporte de Ejecución Presupuestal de Gastos
 */

export interface RubroEjecucionGastos {
  id: number
  codigo: string
  nombre: string
  nivel: number
  tipo: 'A' | 'C'
  presupuesto_inicial: number
  adiciones: {
    ma: number
    em: number
    total: number
  }
  reducciones: {
    ma: number
    em: number
    total: number
  }
  // Traslados: Solo aplican para presupuesto de GASTOS
  traslados?: {
    creditos: {
      ma: number
      em: number
      total: number
    }
    contracreditos: {
      ma: number
      em: number
      total: number
    }
  }
  presupuesto_modificado: number  // Apropiación Final
  // Compromisos (RPs expedidos)
  compromisos: {
    ma: number   // Compromisos Meses Anteriores
    em: number   // Compromisos Este Mes/Período
    total: number
  }
  // Pagos (PPs pagados)
  pagos: {
    ma: number   // Pagos Meses Anteriores
    em: number   // Pagos Este Mes/Período
    total: number
  }
  saldo_por_pagar: number  // compromisos.total - pagos.total
  // Campos legacy para compatibilidad
  rps_expedidos?: {
    ma: number
    em: number
    total: number
  }
  saldo_por_ejecutar?: number
}

export interface TotalesEjecucionGastos {
  presupuesto_inicial: number
  total_adiciones: number
  total_reducciones: number
  total_creditos?: number
  total_contracreditos?: number
  presupuesto_modificado: number
  // Compromisos (RPs)
  compromisos_ma: number
  compromisos_em: number
  total_compromisos: number
  // Pagos (PPs)
  pagos_ma: number
  pagos_em: number
  total_pagos: number
  // Saldo por pagar
  saldo_por_pagar: number
  // Campos legacy para compatibilidad
  rps_expedidos_ma?: number
  rps_expedidos_em?: number
  total_rps_expedidos?: number
  saldo_por_ejecutar?: number
}

export interface ReporteEjecucionGastos {
  titulo: string
  subtitulo: string
  periodo: {
    meses_anteriores?: {
      inicio: string | null
      fin: string | null
    }
    este_mes?: {
      inicio: string
      fin: string
    }
  }
  vigencia: number
  totales: TotalesEjecucionGastos
  rubros: RubroEjecucionGastos[]
}

