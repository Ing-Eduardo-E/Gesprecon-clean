/**
 * Tipos específicos para el módulo de presupuestos
 * Extraído del FormularioPresupuestoGastos.tsx para mejor organización
 */

export interface RubroPresupuestoGasto {
  id: string
  codigo_completo: string
  nombre_cuenta: string
  tipo: string
  nivel: number
  presupuesto_inicial: number
  presupuesto_actual: number
  ejecutado: number
  disponible: number
  valor_comprometido: number
  valor_cdps_elaborados: number
  valor_cdps_expedidos: number
  valor_cdps_anulados: number  // Campo para compatibilidad con TablaRubrosGastos
  total_cdps_activos: number
  cdps_elaborados: Array<{ id: number; numero_cdp: string; valor_solicitado: number; estado: string; fecha_elaboracion: string }>
  cdps_expedidos: Array<{ id: number; numero_cdp: string; valor_solicitado: number; estado: string; fecha_expedicion: string }>
  cdps_proximos_vencer: Array<{ id: number; numero_cdp: string; valor_solicitado: number; estado: string; fecha_vencimiento: string }>
  activo: boolean
  error?: string
}

export interface ResumenPresupuestal {
  presupuesto_total: number
  comprometido_total: number
  elaborado_total: number
  expedido_total: number
  disponible_total: number
  cdps_activos_total: number
  cdps_proximos_vencer_total: number
}
