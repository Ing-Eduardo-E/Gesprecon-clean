import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { rpService } from '../services/rp-service'
import { rpQueryKeys } from './query-keys'
import type { ListarRPsParams, CrearRPDto, EditarRPDto, AnularRPDto } from '../types'
import type { ProblemDetails } from '@/types'

export function useListarRPs(params: ListarRPsParams = {}) {
  return useQuery({
    queryKey: rpQueryKeys.list(params),
    queryFn: () => rpService.listar(params),
    placeholderData: (prev) => prev,
  })
}

export function useObtenerRP(id: string) {
  return useQuery({
    queryKey: rpQueryKeys.detail(id),
    queryFn: () => rpService.obtener(id),
    enabled: Boolean(id),
  })
}

export function useCrearRP() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (dto: CrearRPDto) => rpService.crear(dto),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: rpQueryKeys.all })
      toast.success('RP creado exitosamente')
    },
    onError: (err: ProblemDetails) => {
      toast.error(err.detail ?? 'Error al crear el RP')
    },
  })
}

export function useEditarRP(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (dto: EditarRPDto) => rpService.editar(id, dto),
    onSuccess: (rp) => {
      qc.setQueryData(rpQueryKeys.detail(id), rp)
      qc.invalidateQueries({ queryKey: rpQueryKeys.list({}) })
      toast.success('RP actualizado')
    },
    onError: (err: ProblemDetails) => {
      toast.error(err.detail ?? 'Error al actualizar el RP')
    },
  })
}

export function useExpedirRP() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => rpService.expedir(id),
    onSuccess: (rp) => {
      qc.setQueryData(rpQueryKeys.detail(rp.id), rp)
      qc.invalidateQueries({ queryKey: rpQueryKeys.list({}) })
      toast.success(`RP ${rp.numero_rp} expedido`)
    },
    onError: (err: ProblemDetails) => {
      toast.error(err.detail ?? 'Error al expedir el RP')
    },
  })
}

export function useAnularRP() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, dto }: { id: string; dto: AnularRPDto }) => rpService.anular(id, dto),
    onSuccess: (rp) => {
      qc.setQueryData(rpQueryKeys.detail(rp.id), rp)
      qc.invalidateQueries({ queryKey: rpQueryKeys.list({}) })
      toast.success(`RP ${rp.numero_rp} anulado`)
    },
    onError: (err: ProblemDetails) => {
      toast.error(err.detail ?? 'Error al anular el RP')
    },
  })
}
