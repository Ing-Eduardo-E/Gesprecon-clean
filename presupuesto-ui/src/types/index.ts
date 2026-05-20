// ── Tipos globales de presupuesto-ui ──────────────────────────────────────

/** Respuesta paginada estándar del backend Gesprecon */
export type PaginatedResponse<T> = {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

/** RFC 7807 — Problem Details para errores HTTP */
export type ProblemDetails = {
  type: string
  title: string
  status: number
  detail?: string
  instance?: string
  errors?: Record<string, string[]>
  correlation_id?: string
}

/** Valor monetario en pesos colombianos */
export type Money = {
  amount: number
  currency: 'COP'
}

/** Claves de permiso del módulo presupuestal (§3.5.I F-Frontend) */
export type PermisoKey =
  | 'presupuesto.ver'
  | 'presupuesto.rubros.ver'
  | 'presupuesto.rubros.crear'
  | 'presupuesto.rubros.editar'
  | 'presupuesto.rubros.anular'
  | 'presupuesto.cdp.ver'
  | 'presupuesto.cdp.crear'
  | 'presupuesto.cdp.certificar'
  | 'presupuesto.cdp.anular'
  | 'presupuesto.rp.ver'
  | 'presupuesto.rp.expedir'
  | 'presupuesto.rp.anular'
  | 'presupuesto.op.ver'
  | 'presupuesto.op.causar'
  | 'presupuesto.op.anular'
  | 'presupuesto.pp.ver'
  | 'presupuesto.pp.pagar'
  | 'presupuesto.pp.anular'
  | 'presupuesto.modificaciones.ver'
  | 'presupuesto.modificaciones.crear'
  | 'presupuesto.modificaciones.aprobar'
  | 'presupuesto.modificaciones.anular'
  | 'presupuesto.vigencias.ver'
  | 'presupuesto.vigencias.abrir'
  | 'presupuesto.vigencias.cerrar'
  | 'presupuesto.reportes.ver'

/** Información mínima del tenant activo */
export type Tenant = {
  id: string
  nombre: string
  logoUrl?: string
  primaryColor?: string
}

/** Información mínima del usuario autenticado */
export type AuthUser = {
  id: string
  nombre: string
  email: string
  permisos: PermisoKey[]
}

/** Vigencia fiscal */
export type Vigencia = {
  id: string
  anio: number
  estado: 'ABIERTA' | 'CERRADA' | 'EN_CIERRE'
}

/** Estado estándar de documentos presupuestales */
export type EstadoCDP = 'ELABORADO' | 'CERTIFICADO' | 'ANULADO' | 'EXPIRADO'
export type EstadoRP = 'BORRADOR' | 'EXPEDIDO' | 'EJECUTADO' | 'ANULADO'
export type EstadoOP = 'ELABORADA' | 'CAUSADA' | 'PAGADA' | 'ANULADA'
export type EstadoPP = 'BORRADOR' | 'PAGADA' | 'ANULADA'
