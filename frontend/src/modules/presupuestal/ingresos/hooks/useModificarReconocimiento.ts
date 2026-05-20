/**
 * Hook para modificar valor de un reconocimiento de ingreso
 * Sincronizado con backend: POST /api/presupuestal/ingresos/reconocidos/{id}/modificar/
 */

import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { ModificarReconocimientoDTO } from '../types'
import { IngresoReconocidoService } from '../services'

interface ModificarReconocimientoParams {
  id: number
  dto: ModificarReconocimientoDTO
}

export const useModificarReconocimiento = () => {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, dto }: ModificarReconocimientoParams) =>
      IngresoReconocidoService.modificarReconocimiento(id, dto),
    onSuccess: (_data, variables) => {
      // Invalidar queries relacionadas
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'reconocidos'] })
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'reconocidos', variables.id] })
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'proyectados'] })
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'cartera'] })
      // Invalidar historial de modificaciones
      queryClient.invalidateQueries({ 
        queryKey: ['ingresos', 'reconocidos', variables.id, 'historial-modificaciones'] 
      })
    },
  })
}
