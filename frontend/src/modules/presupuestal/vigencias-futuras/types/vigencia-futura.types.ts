/**
 * Tipos TypeScript para el módulo de Vigencias Futuras Presupuestales
 * Ley 819 de 2003 (Art. 10-12) y Decreto 111 de 1996 (Art. 23-24)
 *
 * ORDINARIA: No exceden período de gobierno, aprueba CONFIS/Consejo de Gobierno
 * EXCEPCIONAL: Exceden período de gobierno, requieren aprobación adicional
 */

// ─── Tipo de Vigencia Futura ───────────────────────────────────────────────

export const TipoVigenciaFutura = {
  ORDINARIA: 'ORDINARIA',
  EXCEPCIONAL: 'EXCEPCIONAL',
} as const

export type TipoVigenciaFutura = typeof TipoVigenciaFutura[keyof typeof TipoVigenciaFutura]

export const LABELS_TIPO_VF: Record<TipoVigenciaFutura, string> = {
  [TipoVigenciaFutura.ORDINARIA]: 'Ordinaria',
  [TipoVigenciaFutura.EXCEPCIONAL]: 'Excepcional',
}

// ─── Estado de la Autorización ─────────────────────────────────────────────

export const EstadoVigenciaFutura = {
  SOLICITADA: 'SOLICITADA',
  APROBADA: 'APROBADA',
  COMPROMETIDA: 'COMPROMETIDA',
  EJECUTADA: 'EJECUTADA',
  ANULADA: 'ANULADA',
  CADUCADA: 'CADUCADA',
} as const

export type EstadoVigenciaFutura = typeof EstadoVigenciaFutura[keyof typeof EstadoVigenciaFutura]

export const LABELS_ESTADO_VF: Record<EstadoVigenciaFutura, string> = {
  [EstadoVigenciaFutura.SOLICITADA]: 'Solicitada',
  [EstadoVigenciaFutura.APROBADA]: 'Aprobada',
  [EstadoVigenciaFutura.COMPROMETIDA]: 'Comprometida',
  [EstadoVigenciaFutura.EJECUTADA]: 'Ejecutada',
  [EstadoVigenciaFutura.ANULADA]: 'Anulada',
  [EstadoVigenciaFutura.CADUCADA]: 'Caducada',
}

// ─── Organismo Aprobador ───────────────────────────────────────────────────

export const OrganismoAprobador = {
  CONFIS: 'CONFIS',
  CONSEJO_GOBIERNO: 'CONSEJO_GOBIERNO',
  JUNTA_DIRECTIVA: 'JUNTA_DIRECTIVA',
  CONCEJO_MUNICIPAL: 'CONCEJO_MUNICIPAL',
  ASAMBLEA_DEPARTAMENTAL: 'ASAMBLEA_DEPARTAMENTAL',
} as const

export type OrganismoAprobador = typeof OrganismoAprobador[keyof typeof OrganismoAprobador]

export const LABELS_ORGANISMO: Record<OrganismoAprobador, string> = {
  [OrganismoAprobador.CONFIS]: 'CONFIS',
  [OrganismoAprobador.CONSEJO_GOBIERNO]: 'Consejo de Gobierno',
  [OrganismoAprobador.JUNTA_DIRECTIVA]: 'Junta Directiva',
  [OrganismoAprobador.CONCEJO_MUNICIPAL]: 'Concejo Municipal',
  [OrganismoAprobador.ASAMBLEA_DEPARTAMENTAL]: 'Asamblea Departamental',
}

// ─── Interfaces ────────────────────────────────────────────────────────────

export interface DetalleVigenciaFutura {
  id: number
  anio: number
  valor: number
  valor_ejecutado: number
  observaciones: string | null
}

export interface AutorizacionVigenciaFutura {
  id: number
  numero_autorizacion: string
  tipo: TipoVigenciaFutura
  tipo_display: string
  estado: EstadoVigenciaFutura
  estado_display: string
  organismo_aprobador: OrganismoAprobador
  organismo_aprobador_display: string
  vigencia_solicitud: number
  objeto: string
  justificacion: string
  valor_total: number
  valor_vigencia_actual: number
  valor_ejecutado: number
  rubro_codigo: string
  rubro_nombre: string
  fecha_solicitud: string
  fecha_aprobacion: string | null
  numero_acto_aprobacion: string | null
}

export interface AutorizacionVigenciaFuturaDetalle extends AutorizacionVigenciaFutura {
  empresa: number
  vigencia_solicitud_id: number
  rubro: number
  rubro_info: { id: number; codigo: string; nombre: string; tipo_presupuesto: string }
  detalles: DetalleVigenciaFutura[]
  cdp_vinculado: {
    id: number
    numero: string
    estado: string
    valor: number
  } | null
  rp_vinculado: {
    id: number
    numero: string
    estado: string
    valor: number
  } | null
  observaciones: string | null
  created_at: string
  updated_at: string
  created_by: number
  created_by_nombre: string
  aprobado_por: number | null
  aprobado_por_nombre: string | null
  anulado_por: number | null
  anulado_por_nombre: string | null
  fecha_anulacion: string | null
  justificacion_anulacion: string | null
}

// ─── Request/Response Types ────────────────────────────────────────────────

export interface VigenciasFuturasListResponse {
  count: number
  next: string | null
  previous: string | null
  results: AutorizacionVigenciaFutura[]
}

export interface FiltrosVigenciasFuturas {
  tipo?: TipoVigenciaFutura
  estado?: EstadoVigenciaFutura
  vigencia_solicitud?: number
  search?: string
  page?: number
  page_size?: number
}

export interface CrearVigenciaFuturaData {
  tipo: TipoVigenciaFutura
  organismo_aprobador: OrganismoAprobador
  vigencia_solicitud: number
  objeto: string
  justificacion: string
  valor_total: number
  valor_vigencia_actual: number
  rubro: number
  detalles: { anio: number; valor: number }[]
}

export interface AprobarVigenciaFuturaData {
  numero_acto_aprobacion: string
  observaciones?: string
}

export interface AnularVigenciaFuturaData {
  justificacion: string
}

export interface ResumenVigenciasFuturas {
  total_autorizaciones: number
  total_valor: number
  por_estado: Record<EstadoVigenciaFutura, number>
  por_tipo: Record<TipoVigenciaFutura, number>
}
