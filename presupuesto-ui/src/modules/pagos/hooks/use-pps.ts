import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { ppService } from '../services/pp-service'
import { ppQueryKeys } from './query-keys'
import type { ListarPPsParams, CrearPPDto, AnularPPDto } from '../types'
import type { ProblemDetails } from '@/types'

export function useListarPPs(params: ListarPPsParams = {}) {
  return useQuery({
    queryKey: ppQueryKeys.list(params),
    queryFn: () => ppService.listar(params),
    placeholderData: (prev) => prev,
  })
}

export function useObtenerPP(id: string) {
  return useQuery({
    queryKey: ppQueryKeys.detail(id),
    queryFn: () => ppService.obtener(id),
    enabled: Boolean(id),
  })
}

export function useCrearPP() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (dto: CrearPPDto) => ppService.crear(dto),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ppQueryKeys.all })
      toast.success('Pago creado exitosamente')
    },
    onError: (err: ProblemDetails) => {
      toast.error(err.detail ?? 'Error al crear el pago')
    },
  })
}

export function usePagarPP() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => ppService.pagar(id),
    onSuccess: (pp) => {
      qc.setQueryData(ppQueryKeys.detail(pp.id), pp)
      qc.invalidateQueries({ queryKey: ppQueryKeys.list({}) })
      toast.success(`PP ${pp.numero_pp} marcado como pagado`)
    },
    onError: (err: ProblemDetails) => {
      toast.error(err.detail ?? 'Error al pagar')
    },
  })
}

export function useAnularPP() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, dto }: { id: string; dto: AnularPPDto }) => ppService.anular(id, dto),
    onSuccess: (pp) => {
      qc.setQueryData(ppQueryKeys.detail(pp.id), pp)
      qc.invalidateQueries({ queryKey: ppQueryKeys.list({}) })
      toast.success(`PP ${pp.numero_pp} anulado`)
    },
    onError: (err: ProblemDetails) => {
      toast.error(err.detail ?? 'Error al anular el pago')
    },
  })
}
