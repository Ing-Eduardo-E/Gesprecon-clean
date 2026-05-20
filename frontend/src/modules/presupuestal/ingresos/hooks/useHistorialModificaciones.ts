/**
 * Hook para consultar historial de modificaciones de un reconocimiento
 * Sincronizado con backend: GET /api/presupuestal/ingresos/reconocidos/{id}/historial_modificaciones/
 */

import { useQuery } from '@tanstack/react-query'
import { IngresoReconocidoService } from '../services'

export const useHistorialModificaciones = (id: number, enabled: boolean = true) => {
  return useQuery({
    queryKey: ['ingresos', 'reconocidos', id, 'historial-modificaciones'],
    queryFn: () => IngresoReconocidoService.getHistorialModificaciones(id),
    enabled: enabled && id > 0,
    staleTime: 1000 * 60 * 5, // 5 minutos
  })
}
