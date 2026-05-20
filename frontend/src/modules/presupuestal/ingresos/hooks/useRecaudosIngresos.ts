/**
 * Hook para consultar lista de recaudos de ingresos (RCA-YYYY-NNNN)
 */

import { useQuery } from '@tanstack/react-query'
import type { FiltrosRecaudo } from '../types'
import { IngresoRecaudadoService } from '../services'

export const useRecaudosIngresos = (filtros?: FiltrosRecaudo) => {
  return useQuery({
    queryKey: ['ingresos', 'recaudados', filtros],
    queryFn: () => IngresoRecaudadoService.getRecaudos(filtros),
    staleTime: 1000 * 60 * 2, // 2 minutos
  })
}
