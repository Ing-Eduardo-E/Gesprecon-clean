/**
 * Mutations para proyecciones de ingresos
 */

import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { AjustarProyeccionDTO, IngresoProyectado } from '../types'
import { IngresoProyectadoService } from '../services'

export const useAjustarProyeccion = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, dto }: { id: number; dto: AjustarProyeccionDTO }) =>
      IngresoProyectadoService.ajustarProyeccion(id, dto),
    onSuccess: (data: IngresoProyectado) => {
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'proyectados'] })
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'proyectados', data.id] })
    },
  })
}
