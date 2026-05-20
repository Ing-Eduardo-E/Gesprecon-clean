import api from '@/services/api'
import type { ConfigRetencion, ConfigRetencionPayload } from '../types/retencion.types'

const BASE = '/configuracion/retenciones'

export const retencionService = {
  listar: () =>
    api.get<ConfigRetencion[]>(`${BASE}/`).then((r) => r.data),

  listarActivas: () =>
    api.get<ConfigRetencion[]>(`${BASE}/activas/`).then((r) => r.data),

  crear: (payload: ConfigRetencionPayload) =>
    api.post<ConfigRetencion>(`${BASE}/`, payload).then((r) => r.data),

  actualizar: (id: number, payload: Partial<ConfigRetencionPayload>) =>
    api.patch<ConfigRetencion>(`${BASE}/${id}/`, payload).then((r) => r.data),

  eliminar: (id: number) =>
    api.delete(`${BASE}/${id}/`).then((r) => r.data),

  toggle: (id: number) =>
    api.post<{ activa: boolean }>(`${BASE}/${id}/toggle/`).then((r) => r.data),
}
