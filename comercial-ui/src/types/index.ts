// ── Tipos globales de comercial-ui ─────────────────────────────────────────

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

/** Claves de permiso del módulo comercial (§3.2 F-Frontend) */
export type PermisoKey =
  | 'comercial.ver'
  | 'comercial.clientes.crear'
  | 'comercial.facturas.crear'
  | 'comercial.facturas.anular'
  | 'comercial.recaudos.aplicar'
  | 'comercial.reportes.ver'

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

/** Vigencia fiscal activa */
export type Vigencia = {
  id: string
  anio: number
  estado: 'ABIERTA' | 'CERRADA' | 'EN_CIERRE'
}
