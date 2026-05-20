// ── Tipos globales de dian-ui ───────────────────────────────────────────────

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
  correlation_id?: string
}

/** Permisos del módulo DIAN */
export type PermisoKey =
  | 'dian.ver'
  | 'dian.configurar'
  | 'dian.certificado.cargar'
  | 'dian.envios.reintentar'
  | 'dian.envios.anular'
  | 'dian.documentos.ver'
  | 'dian.documentos.enviar'
  | 'dian.notas.ver'
  | 'dian.notas.crear'
  | 'dian.notas.enviar'
  | 'dian.tracking.ver'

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

/** Estado de un documento DIAN */
export type EstadoDian =
  | 'PENDIENTE'
  | 'ENVIANDO'
  | 'EN_VALIDACION'
  | 'ACEPTADO'
  | 'RECHAZADO'
  | 'ANULADO'

/** Tipo de nota DIAN */
export type TipoNota = 'CREDITO' | 'DEBITO'

/** Tipo de documento DIAN */
export type TipoDocumentoDian = 'NOMINA_ELECTRONICA' | 'DOCUMENTO_SOPORTE' | 'NOTA_CREDITO' | 'NOTA_DEBITO'
