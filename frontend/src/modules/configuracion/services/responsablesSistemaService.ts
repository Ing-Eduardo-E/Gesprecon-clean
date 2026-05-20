/**
 * Cliente HTTP para `/api/configuracion/responsables-sistema/` (Etapa E4 frontend).
 */
import api from '@/services/api'
import type {
  FirmantesPreviewResponse,
  OpcionesResponsablesResponse,
  ResponsableSistemaDetail,
  ResponsableSistemaListItem,
  ResponsableSistemaPayload,
  TipoDocumentoFirmable,
} from '../types/responsablesSistema.types'

const BASE = '/configuracion/responsables-sistema'

// El backend usa pagination configurable; aceptamos ambas formas.
type Paginated<T> = { results: T[]; count: number; next?: string | null; previous?: string | null }

function unwrap<T>(data: T[] | Paginated<T>): T[] {
  if (Array.isArray(data)) return data
  return data?.results ?? []
}

export const responsablesSistemaService = {
  listar: () =>
    api.get<ResponsableSistemaListItem[] | Paginated<ResponsableSistemaListItem>>(`${BASE}/`)
      .then((r) => unwrap(r.data)),

  obtener: (id: number) =>
    api.get<ResponsableSistemaDetail>(`${BASE}/${id}/`).then((r) => r.data),

  crear: (payload: ResponsableSistemaPayload) =>
    api.post<ResponsableSistemaDetail>(`${BASE}/`, payload).then((r) => r.data),

  actualizar: (id: number, payload: Partial<ResponsableSistemaPayload>) =>
    api.patch<ResponsableSistemaDetail>(`${BASE}/${id}/`, payload).then((r) => r.data),

  eliminar: (id: number) =>
    api.delete(`${BASE}/${id}/`).then((r) => r.data),

  /** Sólo activos. Filtrable por tipo de documento (devuelve los que firman ese tipo). */
  listarActivos: (tipoDocumento?: TipoDocumentoFirmable) => {
    const params = tipoDocumento ? { tipo_documento: tipoDocumento } : undefined
    return api
      .get<ResponsableSistemaListItem[]>(`${BASE}/activos/`, { params })
      .then((r) => r.data)
  },

  /** Preview de firmantes tal como aparecerán en el PDF (incluye fallback). */
  previewFirmantes: (tipoDocumento?: TipoDocumentoFirmable, max = 3) => {
    const params: Record<string, string | number> = { max }
    if (tipoDocumento) params.tipo_documento = tipoDocumento
    return api
      .get<FirmantesPreviewResponse>(`${BASE}/firmantes/`, { params })
      .then((r) => r.data)
  },

  /** Catálogos (TextChoices) para llenar dropdowns. */
  opciones: () =>
    api.get<OpcionesResponsablesResponse>(`${BASE}/opciones/`).then((r) => r.data),
}
