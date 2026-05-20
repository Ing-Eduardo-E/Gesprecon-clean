// ── Tipos globales de nomina-ui ───────────────────────────────────────────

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

/** Permisos del módulo de nómina */
export type PermisoKey =
  | 'nomina.ver'
  | 'nomina.empleados.ver'
  | 'nomina.empleados.crear'
  | 'nomina.empleados.editar'
  | 'nomina.empleados.inactivar'
  | 'nomina.periodos.ver'
  | 'nomina.periodos.calcular'
  | 'nomina.periodos.revisar'
  | 'nomina.periodos.aprobar'
  | 'nomina.periodos.pagar'
  | 'nomina.periodos.cerrar'
  | 'nomina.periodos.reabrir'
  | 'nomina.novedades.ver'
  | 'nomina.novedades.crear'
  | 'nomina.novedades.editar'
  | 'nomina.novedades.aplicar'
  | 'nomina.novedades.anular'
  | 'nomina.prestaciones.ver'
  | 'nomina.prestaciones.liquidar'
  | 'nomina.prestaciones.pagar'
  | 'nomina.prestaciones.anular'
  | 'nomina.retroactivos.ver'
  | 'nomina.retroactivos.calcular'
  | 'nomina.retroactivos.aplicar'
  | 'nomina.pila.ver'
  | 'nomina.pila.generar'
  | 'nomina.pila.exportar'
  | 'nomina.configuracion.ver'
  | 'nomina.configuracion.editar'
  | 'nomina.simulador.usar'
  | 'nomina.reportes.ver'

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
