/**
 * Hook para registrar nuevo recaudo (crear documento RCA-YYYY-NNNN)
 * Sincronizado con backend: POST /api/presupuestal/ingresos/recaudados/
 */

import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { RegistrarRecaudoDTO } from '../types'
import { IngresoRecaudadoService } from '../services'

export const useRegistrarRecaudo = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (dto: RegistrarRecaudoDTO) =>
      IngresoRecaudadoService.registrarRecaudo(dto),
    onSuccess: () => {
      // Invalidar queries relacionadas
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'recaudados'] })
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'reconocidos'] })
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'proyectados'] })
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'cartera'] })
    },
  })
}
