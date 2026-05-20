import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { ProblemDetails } from '@/types'
import { nominaElectronicaService } from '../services/nominaElectronicaService'
import { enviosDianQueryKeys } from './queryKeys'
import type { AnularEnvioResponse, ReintentarEnvioResponse } from '../types'

export function useReintentarEnvio() {
  const qc = useQueryClient()

  return useMutation<ReintentarEnvioResponse, ProblemDetails, string>({
    mutationFn: (id) => nominaElectronicaService.reintentar(id),
    onSuccess: (_, id) => {
      void qc.invalidateQueries({ queryKey: enviosDianQueryKeys.detail(id) })
      void qc.invalidateQueries({ queryKey: enviosDianQueryKeys.lists() })
    },
  })
}

export function useAnularEnvio() {
  const qc = useQueryClient()

  return useMutation<AnularEnvioResponse, ProblemDetails, string>({
    mutationFn: (id) => nominaElectronicaService.anular(id),
    onSuccess: (_, id) => {
      void qc.invalidateQueries({ queryKey: enviosDianQueryKeys.detail(id) })
      void qc.invalidateQueries({ queryKey: enviosDianQueryKeys.lists() })
    },
  })
}
