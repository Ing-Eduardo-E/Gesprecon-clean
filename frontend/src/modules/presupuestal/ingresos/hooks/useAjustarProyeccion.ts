/**
 * Hook para ajustar proyección de ingresos (modificación presupuestal)
 * Sincronizado con backend: POST /api/presupuestal/ingresos/proyectados/{id}/ajustar/
 */

import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { AjustarProyeccionDTO } from '../types'
import { IngresoProyectadoService } from '../services'

export const useAjustarProyeccion = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, dto }: { id: number; dto: AjustarProyeccionDTO }) =>
      IngresoProyectadoService.ajustarProyeccion(id, dto),
    onSuccess: () => {
      // Invalidar queries relacionadas
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'proyectados'] })
    },
  })
}
