import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { opService } from '../services/op-service'
import { opQueryKeys } from './query-keys'
import type { ListarOPsParams, CrearOPDto, AnularOPDto } from '../types'
import type { ProblemDetails } from '@/types'

export function useListarOPs(params: ListarOPsParams = {}) {
  return useQuery({
    queryKey: opQueryKeys.list(params),
    queryFn: () => opService.listar(params),
    placeholderData: (prev) => prev,
  })
}

export function useObtenerOP(id: string) {
  return useQuery({
    queryKey: opQueryKeys.detail(id),
    queryFn: () => opService.obtener(id),
    enabled: Boolean(id),
  })
}

export function useCrearOP() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (dto: CrearOPDto) => opService.crear(dto),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: opQueryKeys.all })
      toast.success('Obligación creada exitosamente')
    },
    onError: (err: ProblemDetails) => {
      toast.error(err.detail ?? 'Error al crear la obligación')
    },
  })
}

export function useCausarOP() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => opService.causar(id),
    onSuccess: (op) => {
      qc.setQueryData(opQueryKeys.detail(op.id), op)
      qc.invalidateQueries({ queryKey: opQueryKeys.list({}) })
      toast.success(`OP ${op.numero_op} causada`)
    },
    onError: (err: ProblemDetails) => {
      toast.error(err.detail ?? 'Error al causar la obligación')
    },
  })
}

export function useAnularOP() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, dto }: { id: string; dto: AnularOPDto }) => opService.anular(id, dto),
    onSuccess: (op) => {
      qc.setQueryData(opQueryKeys.detail(op.id), op)
      qc.invalidateQueries({ queryKey: opQueryKeys.list({}) })
      toast.success(`OP ${op.numero_op} anulada`)
    },
    onError: (err: ProblemDetails) => {
      toast.error(err.detail ?? 'Error al anular la obligación')
    },
  })
}
