/**
 * Hook para consultar cartera con análisis de antigüedad (aging)
 * Sincronizado con backend: GET /api/presupuestal/ingresos/reconocidos/cartera/
 */

import { useQuery } from '@tanstack/react-query'
import type { ConsultarCarteraDTO } from '../types'
import { IngresoReconocidoService } from '../services'

export const useCarteraIngresos = (dto?: ConsultarCarteraDTO) => {
  return useQuery({
    queryKey: ['ingresos', 'cartera', dto],
    queryFn: () => IngresoReconocidoService.getCartera(dto),
    staleTime: 1000 * 60 * 5, // 5 minutos - datos más estables
  })
}
