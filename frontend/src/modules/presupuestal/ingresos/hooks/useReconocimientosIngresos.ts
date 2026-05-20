/**
 * Hook para consultar lista de reconocimientos de ingresos (REC-YYYY-NNNN)
 */

import { useQuery } from '@tanstack/react-query'
import type { FiltrosReconocimiento } from '../types'
import { IngresoReconocidoService } from '../services'

export const useReconocimientosIngresos = (filtros?: FiltrosReconocimiento) => {
  return useQuery({
    queryKey: ['ingresos', 'reconocidos', filtros],
    queryFn: () => IngresoReconocidoService.getReconocimientos(filtros),
    staleTime: 1000 * 60 * 2, // 2 minutos
  })
}
