/**
 * Hooks TanStack Query para Reintegros de Ingresos (REI-YYYY-NNNN)
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import type {
  FiltrosReintegro,
  CrearReintegroData,
  AprobarReintegroData,
  PagarReintegroData,
  RechazarReintegroData,
} from '../types/reintegro.types'
import * as ReintegrosService from '../services/reintegrosService'

// --- Query Keys Factory ---
export const reintegroQueryKeys = {
  all: ['ingresos', 'reintegros'] as const,
  list: (filtros?: FiltrosReintegro) => [...reintegroQueryKeys.all, 'list', filtros] as const,
  detail: (id: number) => [...reintegroQueryKeys.all, 'detail', id] as const,
}

// --- Queries ---

export const useReintegros = (filtros?: FiltrosReintegro) => {
  return useQuery({
    queryKey: reintegroQueryKeys.list(filtros),
    queryFn: () => ReintegrosService.getReintegros(filtros),
    staleTime: 1000 * 60 * 2,
    refetchOnWindowFocus: false,
    placeholderData: (prev) => prev,
  })
}

export const useReintegro = (id: number) => {
  return useQuery({
    queryKey: reintegroQueryKeys.detail(id),
    queryFn: () => ReintegrosService.getReintegroById(id),
    enabled: !!id,
  })
}

// --- Mutations ---

export const useCrearReintegro = () => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: CrearReintegroData) => ReintegrosService.crearReintegro(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: reintegroQueryKeys.all })
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'recaudados'] })
    },
  })
}

export const useAprobarReintegro = () => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: AprobarReintegroData }) =>
      ReintegrosService.aprobarReintegro(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: reintegroQueryKeys.all })
    },
  })
}

export const usePagarReintegro = () => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: PagarReintegroData }) =>
      ReintegrosService.pagarReintegro(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: reintegroQueryKeys.all })
      queryClient.invalidateQueries({ queryKey: ['ingresos', 'recaudados'] })
    },
  })
}

export const useRechazarReintegro = () => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: RechazarReintegroData }) =>
      ReintegrosService.rechazarReintegro(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: reintegroQueryKeys.all })
    },
  })
}

export const useAnularReintegro = () => {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: RechazarReintegroData }) =>
      ReintegrosService.anularReintegro(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: reintegroQueryKeys.all })
    },
  })
}
