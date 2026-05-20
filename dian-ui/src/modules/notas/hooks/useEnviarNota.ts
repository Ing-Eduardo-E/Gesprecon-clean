import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { ProblemDetails } from '@/types'
import { notasService } from '../services/notasService'
import { notasQueryKeys } from './queryKeys'
import type { NotaDian } from '../types'

export function useEnviarNota() {
  const qc = useQueryClient()

  return useMutation<NotaDian, ProblemDetails, string>({
    mutationFn: (id) => notasService.enviar(id),
    onSuccess: (_, id) => {
      void qc.invalidateQueries({ queryKey: notasQueryKeys.detail(id) })
      void qc.invalidateQueries({ queryKey: notasQueryKeys.lists() })
    },
  })
}

export function useReintentarNota() {
  const qc = useQueryClient()

  return useMutation<NotaDian, ProblemDetails, string>({
    mutationFn: (id) => notasService.reintentar(id),
    onSuccess: (_, id) => {
      void qc.invalidateQueries({ queryKey: notasQueryKeys.detail(id) })
      void qc.invalidateQueries({ queryKey: notasQueryKeys.lists() })
    },
  })
}
