/**
 * Hook para consultar detalle de un reconocimiento específico
 */

import { useQuery } from '@tanstack/react-query'
import { IngresoReconocidoService } from '../services'

export const useReconocimiento = (id: number) => {
  return useQuery({
    queryKey: ['ingresos', 'reconocidos', id],
    queryFn: () => IngresoReconocidoService.getReconocimientoById(id),
    enabled: !!id,
  })
}
