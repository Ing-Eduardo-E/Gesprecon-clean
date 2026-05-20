/**
 * Hook para anular recaudo de ingreso
 * Sincronizado con backend: POST /api/presupuestal/ingresos/recaudados/{id}/anular/
 */

import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { AnularRecaudoDTO } from '../types'
import { IngresoRecaudadoService } from '../services'

export const useAnularRecaudo = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, dto }: { id: number; dto: AnularRecaudoDTO }) =>
      IngresoRecaudadoService.anularRecaudo(id, dto),
    onSuccess: () => {
      // Invalidar queries relacionadas
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'recaudados'] })
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'reconocidos'] })
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'proyectados'] })
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'cartera'] })
    },
  })
}
