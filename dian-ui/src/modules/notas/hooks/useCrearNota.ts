import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { ProblemDetails } from '@/types'
import { notasService } from '../services/notasService'
import { notasQueryKeys } from './queryKeys'
import type { CrearNotaDto, NotaDian } from '../types'

export function useCrearNota() {
  const qc = useQueryClient()

  return useMutation<NotaDian, ProblemDetails, CrearNotaDto>({
    mutationFn: (dto) => notasService.crear(dto),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: notasQueryKeys.lists() })
    },
  })
}
