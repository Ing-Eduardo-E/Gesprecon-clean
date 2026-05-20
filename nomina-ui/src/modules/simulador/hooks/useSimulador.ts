import { useMutation } from '@tanstack/react-query'
import { simuladorService } from '../services/simuladorService'
import type { SimuladorParams } from '../services/simuladorService'

export function useSimulador() {
  return useMutation({
    mutationFn: (params: SimuladorParams) => simuladorService.calcular(params),
  })
}
