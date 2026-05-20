import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { ProblemDetails } from '@/types'
import { documentosSoporteService } from '../services/documentosSoporteService'
import { documentosSoporteQueryKeys } from './queryKeys'
import type { EnviarDocumentoResponse } from '../types'

export function useEnviarDocumento() {
  const qc = useQueryClient()

  return useMutation<EnviarDocumentoResponse, ProblemDetails, string>({
    mutationFn: (id) => documentosSoporteService.enviar(id),
    onSuccess: (_, id) => {
      void qc.invalidateQueries({ queryKey: documentosSoporteQueryKeys.detail(id) })
      void qc.invalidateQueries({ queryKey: documentosSoporteQueryKeys.lists() })
    },
  })
}

export function useReintentarDocumento() {
  const qc = useQueryClient()

  return useMutation<EnviarDocumentoResponse, ProblemDetails, string>({
    mutationFn: (id) => documentosSoporteService.reintentar(id),
    onSuccess: (_, id) => {
      void qc.invalidateQueries({ queryKey: documentosSoporteQueryKeys.detail(id) })
      void qc.invalidateQueries({ queryKey: documentosSoporteQueryKeys.lists() })
    },
  })
}
