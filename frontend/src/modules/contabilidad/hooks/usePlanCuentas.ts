/**
 * Hook personalizado para gestión de Plan de Cuentas
 * Migrado a TanStack Query
 */

import { useState, useCallback } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'

import PlanCuentasService from '../services/plan-cuentas.service'
import type {
  PlanCuentas,
  FiltrosPlanCuentas,
  FormularioPlanCuentas,
  MetricasPlanCuentas
} from '../types/plan-cuentas.types'

// ============================================================================
// QUERY KEYS
// ============================================================================

export const planCuentasQueryKeys = {
  all: ['contabilidad', 'plan-cuentas'] as const,
  lists: () => [...planCuentasQueryKeys.all, 'list'] as const,
  list: (filtros: FiltrosPlanCuentas) => [...planCuentasQueryKeys.lists(), filtros] as const,
  metricas: () => [...planCuentasQueryKeys.all, 'metricas'] as const,
}

// ============================================================================
// HOOK PRINCIPAL
// ============================================================================

interface UsePlanCuentasReturn {
  cuentas: PlanCuentas[]
  loading: boolean
  error: string | null
  metricas: MetricasPlanCuentas | null
  filtros: FiltrosPlanCuentas
  totalItems: number
  currentPage: number
  totalPages: number

  // Acciones
  obtenerCuentas: () => Promise<void>
  crearCuenta: (datos: FormularioPlanCuentas) => Promise<void>
  actualizarCuenta: (id: string, datos: Partial<FormularioPlanCuentas>) => Promise<void>
  eliminarCuenta: (id: string) => Promise<void>
  cambiarPagina: (page: number) => void
  actualizarFiltros: (filtros: Partial<FiltrosPlanCuentas>) => void
  refrescarDatos: () => Promise<void>
}

export const usePlanCuentas = (
  filtrosIniciales?: FiltrosPlanCuentas
): UsePlanCuentasReturn => {
  const queryClient = useQueryClient()
  const [filtros, setFiltros] = useState<FiltrosPlanCuentas>(
    filtrosIniciales || { page: 1, page_size: 20 }
  )

  // Query principal: listar cuentas
  const cuentasQuery = useQuery({
    queryKey: planCuentasQueryKeys.list(filtros),
    queryFn: () => PlanCuentasService.obtenerCuentas(filtros),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  // Query de métricas
  const metricasQuery = useQuery({
    queryKey: planCuentasQueryKeys.metricas(),
    queryFn: () => PlanCuentasService.obtenerMetricas(),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  // Mutation: crear cuenta
  const crearMutation = useMutation({
    mutationFn: (datos: FormularioPlanCuentas) => PlanCuentasService.crearCuenta(datos),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: planCuentasQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: planCuentasQueryKeys.metricas() })
    },
  })

  // Mutation: actualizar cuenta
  const actualizarMutation = useMutation({
    mutationFn: ({ id, datos }: { id: string; datos: Partial<FormularioPlanCuentas> }) =>
      PlanCuentasService.actualizarCuenta(id, datos),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: planCuentasQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: planCuentasQueryKeys.metricas() })
    },
  })

  // Mutation: eliminar cuenta
  const eliminarMutation = useMutation({
    mutationFn: (id: string) => PlanCuentasService.eliminarCuenta(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: planCuentasQueryKeys.lists() })
      queryClient.invalidateQueries({ queryKey: planCuentasQueryKeys.metricas() })
    },
  })

  // Derivar datos de la respuesta paginada
  const responseData = cuentasQuery.data
  const cuentas = responseData?.success ? responseData.data.results : []
  const totalItems = responseData?.success ? responseData.data.count : 0
  const currentPage = filtros.page || 1
  const totalPages = Math.ceil(totalItems / (filtros.page_size || 20))

  // Derivar métricas
  const metricas = metricasQuery.data?.success ? metricasQuery.data.data : null

  // Derivar error
  const queryError = cuentasQuery.error
    ? (cuentasQuery.error instanceof Error ? cuentasQuery.error.message : 'Error al obtener cuentas')
    : responseData && !responseData.success
      ? (responseData.message || 'Error al obtener cuentas')
      : crearMutation.error
        ? (crearMutation.error instanceof Error ? crearMutation.error.message : 'Error al crear cuenta')
        : actualizarMutation.error
          ? (actualizarMutation.error instanceof Error ? actualizarMutation.error.message : 'Error al actualizar cuenta')
          : eliminarMutation.error
            ? (eliminarMutation.error instanceof Error ? eliminarMutation.error.message : 'Error al eliminar cuenta')
            : null

  // Acciones
  const obtenerCuentas = useCallback(async () => {
    queryClient.invalidateQueries({ queryKey: planCuentasQueryKeys.lists() })
  }, [queryClient])

  const crearCuenta = useCallback(async (datos: FormularioPlanCuentas) => {
    const response = await crearMutation.mutateAsync(datos)
    if (!response.success) {
      throw new Error(response.message || 'Error al crear cuenta')
    }
  }, [crearMutation])

  const actualizarCuenta = useCallback(async (id: string, datos: Partial<FormularioPlanCuentas>) => {
    const response = await actualizarMutation.mutateAsync({ id, datos })
    if (!response.success) {
      throw new Error(response.message || 'Error al actualizar cuenta')
    }
  }, [actualizarMutation])

  const eliminarCuenta = useCallback(async (id: string) => {
    const response = await eliminarMutation.mutateAsync(id)
    if (!response.success) {
      throw new Error(response.message || 'Error al eliminar cuenta')
    }
  }, [eliminarMutation])

  const cambiarPagina = useCallback((page: number) => {
    setFiltros(prev => ({ ...prev, page }))
  }, [])

  const actualizarFiltros = useCallback((nuevosFiltros: Partial<FiltrosPlanCuentas>) => {
    setFiltros(prev => ({ ...prev, ...nuevosFiltros, page: 1 }))
  }, [])

  const refrescarDatos = useCallback(async () => {
    queryClient.invalidateQueries({ queryKey: planCuentasQueryKeys.lists() })
    queryClient.invalidateQueries({ queryKey: planCuentasQueryKeys.metricas() })
  }, [queryClient])

  const loading = cuentasQuery.isLoading || crearMutation.isPending || actualizarMutation.isPending || eliminarMutation.isPending

  return {
    cuentas,
    loading,
    error: queryError,
    metricas,
    filtros,
    totalItems,
    currentPage,
    totalPages,

    // Acciones
    obtenerCuentas,
    crearCuenta,
    actualizarCuenta,
    eliminarCuenta,
    cambiarPagina,
    actualizarFiltros,
    refrescarDatos
  }
}

export default usePlanCuentas
