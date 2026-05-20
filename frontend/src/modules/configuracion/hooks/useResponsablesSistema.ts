/**
 * Hooks TanStack Query para ResponsableSistema (Etapa E4 frontend).
 */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { responsablesSistemaService } from '../services/responsablesSistemaService'
import type {
  ResponsableSistemaPayload,
  TipoDocumentoFirmable,
} from '../types/responsablesSistema.types'

export const responsablesSistemaKeys = {
  all: ['responsables-sistema'] as const,
  list: () => [...responsablesSistemaKeys.all, 'list'] as const,
  detail: (id: number) => [...responsablesSistemaKeys.all, 'detail', id] as const,
  activos: (tipoDocumento?: TipoDocumentoFirmable) =>
    [...responsablesSistemaKeys.all, 'activos', tipoDocumento ?? 'all'] as const,
  firmantes: (tipoDocumento?: TipoDocumentoFirmable, max = 3) =>
    [...responsablesSistemaKeys.all, 'firmantes', tipoDocumento ?? 'all', max] as const,
  opciones: () => [...responsablesSistemaKeys.all, 'opciones'] as const,
}

const STALE_5MIN = 5 * 60 * 1000
const STALE_30MIN = 30 * 60 * 1000

export function useResponsablesSistema() {
  return useQuery({
    queryKey: responsablesSistemaKeys.list(),
    queryFn: responsablesSistemaService.listar,
    staleTime: STALE_5MIN,
  })
}

export function useResponsableSistema(id: number | null | undefined) {
  return useQuery({
    queryKey: responsablesSistemaKeys.detail(id ?? 0),
    queryFn: () => responsablesSistemaService.obtener(id as number),
    enabled: !!id,
    staleTime: STALE_5MIN,
  })
}

export function useResponsablesSistemaActivos(tipoDocumento?: TipoDocumentoFirmable) {
  return useQuery({
    queryKey: responsablesSistemaKeys.activos(tipoDocumento),
    queryFn: () => responsablesSistemaService.listarActivos(tipoDocumento),
    staleTime: STALE_5MIN,
  })
}

export function useFirmantesPreview(tipoDocumento?: TipoDocumentoFirmable, max = 3) {
  return useQuery({
    queryKey: responsablesSistemaKeys.firmantes(tipoDocumento, max),
    queryFn: () => responsablesSistemaService.previewFirmantes(tipoDocumento, max),
    staleTime: STALE_5MIN,
  })
}

export function useOpcionesResponsables() {
  return useQuery({
    queryKey: responsablesSistemaKeys.opciones(),
    queryFn: responsablesSistemaService.opciones,
    // Catálogos casi inmutables — caché larga
    staleTime: STALE_30MIN,
    gcTime: STALE_30MIN * 2,
  })
}

export function useCrearResponsableSistema() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (payload: ResponsableSistemaPayload) =>
      responsablesSistemaService.crear(payload),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: responsablesSistemaKeys.all })
    },
  })
}

export function useActualizarResponsableSistema() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, payload }: { id: number; payload: Partial<ResponsableSistemaPayload> }) =>
      responsablesSistemaService.actualizar(id, payload),
    onSuccess: (_data, vars) => {
      qc.invalidateQueries({ queryKey: responsablesSistemaKeys.all })
      qc.invalidateQueries({ queryKey: responsablesSistemaKeys.detail(vars.id) })
    },
  })
}

export function useEliminarResponsableSistema() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => responsablesSistemaService.eliminar(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: responsablesSistemaKeys.all })
    },
  })
}
