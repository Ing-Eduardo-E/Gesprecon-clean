import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { cdpService } from '../services/cdp-service'
import { cdpQueryKeys } from './query-keys'
import type { ListarCDPsParams, CrearCDPDto, EditarCDPDto, AnularCDPDto } from '../types'
import type { ProblemDetails } from '@/types'

// ── Queries ───────────────────────────────────────────────────────────────────

export function useListarCDPs(params: ListarCDPsParams = {}) {
  return useQuery({
    queryKey: cdpQueryKeys.list(params),
    queryFn: () => cdpService.listar(params),
    placeholderData: (prev) => prev,
  })
}

export function useObtenerCDP(id: string) {
  return useQuery({
    queryKey: cdpQueryKeys.detail(id),
    queryFn: () => cdpService.obtener(id),
    enabled: Boolean(id),
  })
}

// ── Mutations ─────────────────────────────────────────────────────────────────

export function useCrearCDP() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (dto: CrearCDPDto) => cdpService.crear(dto),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: cdpQueryKeys.all })
      toast.success('CDP creado exitosamente')
    },
    onError: (err: ProblemDetails) => {
      toast.error(err.detail ?? 'Error al crear el CDP')
    },
  })
}

export function useEditarCDP(id: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (dto: EditarCDPDto) => cdpService.editar(id, dto),
    onSuccess: (cdp) => {
      qc.setQueryData(cdpQueryKeys.detail(id), cdp)
      qc.invalidateQueries({ queryKey: cdpQueryKeys.list({}) })
      toast.success('CDP actualizado')
    },
    onError: (err: ProblemDetails) => {
      toast.error(err.detail ?? 'Error al actualizar el CDP')
    },
  })
}

export function useCertificarCDP() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => cdpService.certificar(id),
    onSuccess: (cdp) => {
      qc.setQueryData(cdpQueryKeys.detail(cdp.id), cdp)
      qc.invalidateQueries({ queryKey: cdpQueryKeys.list({}) })
      toast.success(`CDP ${cdp.numero_cdp} certificado`)
    },
    onError: (err: ProblemDetails) => {
      toast.error(err.detail ?? 'Error al certificar el CDP')
    },
  })
}

export function useAnularCDP() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, dto }: { id: string; dto: AnularCDPDto }) => cdpService.anular(id, dto),
    onSuccess: (cdp) => {
      qc.setQueryData(cdpQueryKeys.detail(cdp.id), cdp)
      qc.invalidateQueries({ queryKey: cdpQueryKeys.list({}) })
      toast.success(`CDP ${cdp.numero_cdp} anulado`)
    },
    onError: (err: ProblemDetails) => {
      toast.error(err.detail ?? 'Error al anular el CDP')
    },
  })
}
