/**
 * Hook para reconocer nuevo ingreso (crear documento REC-YYYY-NNNN)
 * Sincronizado con backend: POST /api/presupuestal/ingresos/reconocidos/
 */

import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { ReconocerIngresoDTO } from '../types'
import { IngresoReconocidoService } from '../services'

export const useReconocerIngreso = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (dto: ReconocerIngresoDTO) =>
      IngresoReconocidoService.reconocerIngreso(dto),
    onSuccess: () => {
      // Invalidar queries relacionadas
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'reconocidos'] })
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'proyectados'] })
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'cartera'] })
    },
  })
}
