/**
 * Hook para conciliar recaudo con extracto bancario
 * Sincronizado con backend: POST /api/presupuestal/ingresos/recaudados/{id}/conciliar/
 */

import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { ConciliarRecaudoDTO } from '../types'
import { IngresoRecaudadoService } from '../services'

export const useConciliarRecaudo = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, dto }: { id: number; dto: ConciliarRecaudoDTO }) =>
      IngresoRecaudadoService.conciliarRecaudo(id, dto),
    onSuccess: () => {
      // Invalidar queries relacionadas
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'recaudados'] })
    },
  })
}
