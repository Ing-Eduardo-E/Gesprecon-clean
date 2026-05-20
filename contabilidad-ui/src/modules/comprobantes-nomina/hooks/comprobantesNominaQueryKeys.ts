import type { ListarComprobantesNominaParams } from '../services/comprobantesNominaService'

export const comprobantesNominaQueryKeys = {
  all: ['comprobantes-nomina'] as const,
  list: (filters: ListarComprobantesNominaParams = {}) =>
    [...comprobantesNominaQueryKeys.all, 'list', filters] as const,
}
