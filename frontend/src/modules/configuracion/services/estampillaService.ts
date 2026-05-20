import api from '@/services/api'
import type { ConfigEstampilla, ConfigEstampillaPayload } from '../types/estampilla.types'

const BASE = '/configuracion/estampillas'

export const estampillaService = {
  listar: () =>
    api.get<ConfigEstampilla[]>(`${BASE}/`).then((r) => r.data),

  listarActivas: () =>
    api.get<ConfigEstampilla[]>(`${BASE}/activas/`).then((r) => r.data),

  crear: (payload: ConfigEstampillaPayload) =>
    api.post<ConfigEstampilla>(`${BASE}/`, payload).then((r) => r.data),

  actualizar: (id: number, payload: Partial<ConfigEstampillaPayload>) =>
    api.patch<ConfigEstampilla>(`${BASE}/${id}/`, payload).then((r) => r.data),

  eliminar: (id: number) =>
    api.delete(`${BASE}/${id}/`).then((r) => r.data),

  toggle: (id: number) =>
    api.post<{ activa: boolean }>(`${BASE}/${id}/toggle/`).then((r) => r.data),
}
