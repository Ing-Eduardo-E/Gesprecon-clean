/**
 * Hook para sincronizar rubros de ingresos aprobados con proyecciones
 * Crea automáticamente las proyecciones desde los rubros tipo C aprobados
 */

import { useMutation, useQueryClient } from '@tanstack/react-query'
import { IngresoProyectadoService } from '../services'
import type { SincronizarRubrosResponse } from '../services/ingresoProyectadoService'

export const useSincronizarRubros = () => {
  const queryClient = useQueryClient()

  return useMutation<SincronizarRubrosResponse, Error, number>({
    mutationFn: async (vigencia: number) => {
      return await IngresoProyectadoService.sincronizarRubros(vigencia)
    },
    onSuccess: () => {
      // Invalidar queries de proyecciones para refrescar datos
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'proyectados'] })
    },
  })
}
