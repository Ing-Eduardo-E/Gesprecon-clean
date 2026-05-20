/**
 * Hook para consultar lista de proyecciones de ingresos
 * Sincronizado con backend: GET /api/presupuestal/ingresos/proyectados/
 */

import { useQuery } from '@tanstack/react-query'
import type { FiltrosProyeccion } from '../types'
import { IngresoProyectadoService } from '../services'

export const useProyeccionesIngresos = (filtros?: FiltrosProyeccion) => {
  return useQuery({
    queryKey: ['ingresos', 'proyectados', filtros],
    queryFn: () => IngresoProyectadoService.getProyecciones(filtros),
    staleTime: 1000 * 60 * 5, // 5 minutos
  })
}
