// ── Tipos globales de contabilidad-ui ────────────────────────────────────────

/** Respuesta paginada estándar del backend */
export type PaginatedResponse<T> = {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

/** Problem Details (RFC 7807) — respuesta de error del backend */
export type ProblemDetails = {
  type?: string
  title?: string
  status?: number
  detail?: string
  instance?: string
  errors?: Record<string, string[]>
}

/** Permisos del módulo de contabilidad */
export type PermisoKey =
  | 'contabilidad.ver'
  | 'contabilidad.asientos.crear'
  | 'contabilidad.asientos.aprobar'
  | 'contabilidad.asientos.anular'
  | 'contabilidad.periodos.cerrar'
  | 'contabilidad.periodos.abrir'
  | 'contabilidad.homologacion.configurar'

/** Usuario autenticado */
export type AuthUser = {
  id: number
  nombre: string
  email: string
  permisos: PermisoKey[]
  rol: string
}

/** Tenant / empresa */
export type Tenant = {
  id: number
  nombre: string
  nit: string
  logoUrl?: string
}

/** Vigencia fiscal */
export type Vigencia = {
  id: number
  anio: number
  estado: 'ABIERTA' | 'CERRADA'
}

/** Opciones comunes de filtro para listados */
export type ListParams = {
  page?: number
  page_size?: number
  search?: string
  ordering?: string
}

/** Estado de un asiento contable */
export type EstadoAsiento = 'BORRADOR' | 'APROBADO' | 'ANULADO'

/** Tipo de asiento contable */
export type TipoAsiento =
  | 'MANUAL'
  | 'NOMINA'
  | 'PILA'
  | 'CDP'
  | 'RP'
  | 'OP'
  | 'PP'
  | 'AJUSTE'
  | 'CIERRE'

/** Estado de un período contable */
export type EstadoPeriodo = 'ABIERTO' | 'CERRADO'

/** Tipo de cuenta contable */
export type NaturalezaCuenta = 'DEBITO' | 'CREDITO'

/** Clase de cuenta contable */
export type ClaseCuenta = 'ACTIVO' | 'PASIVO' | 'PATRIMONIO' | 'INGRESO' | 'GASTO' | 'COSTO'
