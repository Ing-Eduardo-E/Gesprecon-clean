/**
 * Hook para consultar detalle de una proyección específica
 */

import { useQuery } from '@tanstack/react-query'
import { IngresoProyectadoService } from '../services'

export const useProyeccion = (id: number) => {
  return useQuery({
    queryKey: ['ingresos', 'proyectados', id],
    queryFn: () => IngresoProyectadoService.getProyeccionById(id),
    enabled: !!id,
  })
}
