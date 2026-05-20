/**
 * Hook para anular reconocimiento de ingreso
 * Sincronizado con backend: POST /api/presupuestal/ingresos/reconocidos/{id}/anular/
 */

import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { AnularReconocimientoDTO } from '../types'
import { IngresoReconocidoService } from '../services'

export const useAnularReconocimiento = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, dto }: { id: number; dto: AnularReconocimientoDTO }) =>
      IngresoReconocidoService.anularReconocimiento(id, dto),
    onSuccess: () => {
      // Invalidar queries relacionadas
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'reconocidos'] })
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'proyectados'] })
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'cartera'] })
    },
  })
}
