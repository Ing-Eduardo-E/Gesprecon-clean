/**
 * Servicio para los nuevos endpoints del Dashboard Presupuestal
 */
import api from '@/services/api'

// ── Tipos ────────────────────────────────────────────────────

export type ResumenGastos = {
  presupuesto_inicial: number
  modificaciones: number
  presupuesto_definitivo: number
  cdps_expedidos: number
  rps_expedidos: number
  obligaciones_causadas: number
  pagos_realizados: number
  disponible: number
  porcentaje_ejecucion_compromisos: number
  porcentaje_ejecucion_obligaciones: number
  porcentaje_ejecucion_pagos: number
}

export type ResumenIngresos = {
  presupuesto_inicial: number
  modificaciones: number
  presupuesto_definitivo: number
  reconocidos: number
  recaudados: number
  porcentaje_reconocimiento: number
  porcentaje_recaudo: number
}

export type ResumenReservas = {
  total_reservas: number
  total_cuentas_por_pagar: number
  ejecutadas: number
  pendientes: number
}

export type CierreVigenciaResumen = {
  estado: 'ABIERTA' | 'CERRADA' | 'FUTURA' | 'DESCONOCIDA'
  fecha_cierre: string | null
  tiene_reservas: boolean
  tiene_cuentas_pagar: boolean
}

export type ContableResumen = {
  total_comprobantes: number
  total_valor_debito: number
  total_valor_credito: number
  obligaciones_causadas_contabilizadas: number
  pagos_contabilizados: number
}

export type ResumenPresupuestalResponse = {
  vigencia: number
  gastos: ResumenGastos
  ingresos: ResumenIngresos
  reservas: ResumenReservas
  cierre_vigencia: CierreVigenciaResumen
  contable: ContableResumen
}

export type TipoGastoData = {
  tipo: string
  apropiacion: number
  comprometido: number
  obligado: number
  pagado: number
  disponible: number
  porcentaje: number
}

export type EjecucionPorTipoResponse = {
  por_tipo: TipoGastoData[]
}

export type TopRubroData = {
  codigo: string
  nombre: string
  apropiacion: number
  ejecutado: number
  disponible: number
  porcentaje: number
}

export type TopRubrosResponse = {
  top_rubros: TopRubroData[]
}

export type AlertaPresupuestal = {
  tipo: string
  nivel: 'critico' | 'advertencia' | 'info'
  mensaje: string
  cantidad?: number
  rubro_id?: number
  porcentaje?: number
}

export type AlertasResponse = {
  alertas: AlertaPresupuestal[]
}

export type EjecucionMensualData = {
  month: string
  cdp: number
  rp: number
  op: number
}

// ── Servicio ─────────────────────────────────────────────────

export const dashboardService = {
  async obtenerResumen(vigencia?: number): Promise<ResumenPresupuestalResponse> {
    const params = vigencia ? { vigencia } : {}
    const { data } = await api.get<ResumenPresupuestalResponse>(
      'presupuestal/dashboard/resumen/',
      { params },
    )
    return data
  },

  async obtenerEjecucionPorTipo(vigencia?: number): Promise<EjecucionPorTipoResponse> {
    const params = vigencia ? { vigencia } : {}
    const { data } = await api.get<EjecucionPorTipoResponse>(
      'presupuestal/dashboard/ejecucion-tipo-gasto/',
      { params },
    )
    return data
  },

  async obtenerTopRubros(vigencia?: number, limit = 10): Promise<TopRubrosResponse> {
    const params: Record<string, number> = {}
    if (vigencia) params.vigencia = vigencia
    if (limit) params.limit = limit
    const { data } = await api.get<TopRubrosResponse>(
      'presupuestal/dashboard/top-rubros/',
      { params },
    )
    return data
  },

  async obtenerAlertas(vigencia?: number): Promise<AlertasResponse> {
    const params = vigencia ? { vigencia } : {}
    const { data } = await api.get<AlertasResponse>(
      'presupuestal/dashboard/alertas/',
      { params },
    )
    return data
  },

  async obtenerEjecucionMensual(vigencia?: number): Promise<EjecucionMensualData[]> {
    const params = vigencia ? { vigencia } : {}
    const { data } = await api.get<EjecucionMensualData[]>(
      'presupuestal/dashboard/ejecucion-mensual/',
      { params },
    )
    return data
  },
}
