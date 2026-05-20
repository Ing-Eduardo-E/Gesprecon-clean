import type { ObtenerEstadoParams } from '../services/estadosService'

export const estadosQueryKeys = {
  all: ['estados-financieros'] as const,
  estado: (params: ObtenerEstadoParams) =>
    [...estadosQueryKeys.all, params] as const,
}
