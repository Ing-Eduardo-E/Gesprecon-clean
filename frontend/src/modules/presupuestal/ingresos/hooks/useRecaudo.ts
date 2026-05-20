/**
 * Hook para consultar detalle de un recaudo específico
 */

import { useQuery } from '@tanstack/react-query'
import { IngresoRecaudadoService } from '../services'

export const useRecaudo = (id: number) => {
  return useQuery({
    queryKey: ['ingresos', 'recaudados', id],
    queryFn: () => IngresoRecaudadoService.getRecaudoById(id),
    enabled: !!id,
  })
}
