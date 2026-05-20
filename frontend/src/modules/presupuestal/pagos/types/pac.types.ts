/** Valores de fuentes de financiación del PAC */
export const FUENTES_FINANCIACION_PAC = [
    'FF01',  // Recursos Propios
    'FF02',  // Aportes de la Nación
    'FF03',  // Recursos de Capital
    'FF04',  // Rentas Parafiscales
    'FF05',  // Fondos Especiales
    'FF06',  // Sistema General de Participaciones
    'FF07',  // Sistema General de Regalías
    'FF08',  // Recursos de Crédito Interno
    'FF09',  // Recursos de Crédito Externo
    'FF10',  // Donaciones
    'FF11',  // Otros Recursos
] as const

/** Fuentes de financiación del PAC */
export type FuenteFinanciacionPAC = typeof FUENTES_FINANCIACION_PAC[number]

export interface PAC {
    id: number
    empresa: number
    vigencia_fiscal: number
    mes: number
    nombre_mes: string
    fuente_financiacion: FuenteFinanciacionPAC
    nombre_fuente: string
    cupo_aprobado: number
    cupo_inicial: number
    cupo_disponible: number
    total_anticipos: number
    total_aplazamientos: number
    porcentaje_ejecucion: number
    activo: boolean
    bloqueado: boolean
    aprobado_por?: number
    fecha_aprobacion?: string
    observaciones?: string
}

export interface InicializarPACParams {
    vigencia: number
    empresa_id?: number
}

export interface DetalleAnticipoParams {
    vigencia: number
    mes_origen: number
    mes_destino: number
    fuente: FuenteFinanciacionPAC
    monto: number
}
