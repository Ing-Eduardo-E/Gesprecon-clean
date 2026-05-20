/**
 * Hook personalizado para gestión de Asientos Contables
 * Migrado a TanStack Query
 */

import { useState, useCallback } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'

import AsientoContableService from '../services/asiento-contable.service'
import type {
  AsientoContable,
  AsientoContableConPropiedades,
  FiltrosAsientosContables,
  FormularioAsientoContable,
  MetricasAsientosContables
} from '../types/asiento-contable.types'

// ============================================================================
// QUERY KEYS
// ============================================================================

export const asientosContablesQueryKeys = {
  all: ['contabilidad', 'asientos-contables'] as const,
  lists: () => [...asientosContablesQueryKeys.all, 'list'] as const,
  list: (filtros: FiltrosAsientosContables) => [...asientosContablesQueryKeys.lists(), filtros] as const,
  metricas: () => [...asientosContablesQueryKeys.all, 'metricas'] as const,
}

// ============================================================================
// HOOK PRINCIPAL
// ============================================================================

interface UseAsientosContablesReturn {
  asientos: AsientoContable[]
  asientoSeleccionado: AsientoContableConPropiedades | null
  loading: boolean
  error: string | null
  metricas: MetricasAsientosContables | null
  filtros: FiltrosAsientosContables
  totalItems: number
  currentPage: number
  totalPages: number

  // Acciones
  obtenerAsientos: () => Promise<void>
  crearAsiento: (datos: FormularioAsientoContable) => Promise<void>
  actualizarAsiento: (id: string, datos: Partial<FormularioAsientoContable>) => Promise<void>
  aprobarAsiento: (id: string, comentarios?: string) => Promise<void>
  contabilizarAsiento: (id: string) => Promise<void>
  anularAsiento: (id: string, motivo: string) => Promise<void>
  eliminarAsiento: (id: string) => Promise<void>
  seleccionarAsiento: (asiento: AsientoContableConPropiedades | null) => void
  cambiarPagina: (page: number) => void
  actualizarFiltros: (filtros: Partial<FiltrosAsientosContables>) => void
  refrescarDatos: () => Promise<void>
}

export const useAsientosContables = (
  filtrosIniciales?: FiltrosAsientosContables
): UseAsientosContablesReturn => {
  const queryClient = useQueryClient()
  const [filtros, setFiltros] = useState<FiltrosAsientosContables>(
    filtrosIniciales || { page: 1, page_size: 20 }
  )
  const [asientoSeleccionado, setAsientoSeleccionado] = useState<AsientoContableConPropiedades | null>(null)

  const invalidateAll = useCallback(() => {
    queryClient.invalidateQueries({ queryKey: asientosContablesQueryKeys.lists() })
    queryClient.invalidateQueries({ queryKey: asientosContablesQueryKeys.metricas() })
  }, [queryClient])

  // Query principal: listar asientos
  const asientosQuery = useQuery({
    queryKey: asientosContablesQueryKeys.list(filtros),
    queryFn: () => AsientoContableService.obtenerAsientos(filtros),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  // Query de métricas
  const metricasQuery = useQuery({
    queryKey: asientosContablesQueryKeys.metricas(),
    queryFn: () => AsientoContableService.obtenerMetricas(),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  // Mutation helpers
  const makeMutation = <TArgs, TResult>(
    mutationFn: (args: TArgs) => Promise<TResult>,
    successMsg: string,
    errorMsg: string,
    onSuccessExtra?: (args: TArgs) => void
  ) =>
    useMutation({
      mutationFn,
      onSuccess: (_data, variables) => {
        toast.success(successMsg)
        invalidateAll()
        onSuccessExtra?.(variables)
      },
      onError: (err) => {
        const msg = AsientoContableService.handleApiError(err)
        toast.error(msg)
      },
    })

  const crearMutation = makeMutation(
    (datos: FormularioAsientoContable) => AsientoContableService.crearAsiento(datos),
    'Asiento contable creado exitosamente',
    'Error al crear asiento'
  )

  const actualizarMutation = makeMutation(
    ({ id, datos }: { id: string; datos: Partial<FormularioAsientoContable> }) =>
      AsientoContableService.actualizarAsiento(id, datos),
    'Asiento contable actualizado exitosamente',
    'Error al actualizar asiento'
  )

  const aprobarMutation = makeMutation(
    ({ id, comentarios }: { id: string; comentarios?: string }) =>
      AsientoContableService.aprobarAsiento(id, comentarios),
    'Asiento contable aprobado exitosamente',
    'Error al aprobar asiento'
  )

  const contabilizarMutation = makeMutation(
    (id: string) => AsientoContableService.contabilizarAsiento(id),
    'Asiento contable contabilizado exitosamente',
    'Error al contabilizar asiento'
  )

  const anularMutation = makeMutation(
    ({ id, motivo }: { id: string; motivo: string }) =>
      AsientoContableService.anularAsiento(id, motivo),
    'Asiento contable anulado exitosamente',
    'Error al anular asiento',
    ({ id }) => {
      if (asientoSeleccionado?.id === id) setAsientoSeleccionado(null)
    }
  )

  const eliminarMutation = makeMutation(
    (id: string) => AsientoContableService.eliminarAsiento(id),
    'Asiento contable eliminado exitosamente',
    'Error al eliminar asiento',
    (id) => {
      if (asientoSeleccionado?.id === id) setAsientoSeleccionado(null)
    }
  )

  // Derivar datos
  const responseData = asientosQuery.data
  const asientos = responseData?.success ? responseData.data.results : []
  const totalItems = responseData?.success ? responseData.data.count : 0
  const currentPage = filtros.page || 1
  const totalPages = Math.ceil(totalItems / (filtros.page_size || 20))
  const metricas = metricasQuery.data?.success ? metricasQuery.data.data : null

  // Derivar error
  const queryError = asientosQuery.error
    ? AsientoContableService.handleApiError(asientosQuery.error)
    : responseData && !responseData.success
      ? (responseData.message || 'Error al obtener asientos')
      : null

  // Acciones
  const obtenerAsientos = useCallback(async () => {
    queryClient.invalidateQueries({ queryKey: asientosContablesQueryKeys.lists() })
  }, [queryClient])

  const crearAsiento = useCallback(async (datos: FormularioAsientoContable) => {
    const response = await crearMutation.mutateAsync(datos)
    if (!response.success) {
      toast.error(response.message || 'Error al crear asiento')
    }
  }, [crearMutation])

  const actualizarAsiento = useCallback(async (id: string, datos: Partial<FormularioAsientoContable>) => {
    const response = await actualizarMutation.mutateAsync({ id, datos })
    if (!response.success) {
      toast.error(response.message || 'Error al actualizar asiento')
    }
  }, [actualizarMutation])

  const aprobarAsiento = useCallback(async (id: string, comentarios?: string) => {
    const response = await aprobarMutation.mutateAsync({ id, comentarios })
    if (!response.success) {
      toast.error(response.message || 'Error al aprobar asiento')
    }
  }, [aprobarMutation])

  const contabilizarAsiento = useCallback(async (id: string) => {
    const response = await contabilizarMutation.mutateAsync(id)
    if (!response.success) {
      toast.error(response.message || 'Error al contabilizar asiento')
    }
  }, [contabilizarMutation])

  const anularAsiento = useCallback(async (id: string, motivo: string) => {
    const response = await anularMutation.mutateAsync({ id, motivo })
    if (!response.success) {
      toast.error(response.message || 'Error al anular asiento')
    }
  }, [anularMutation])

  const eliminarAsiento = useCallback(async (id: string) => {
    const response = await eliminarMutation.mutateAsync(id)
    if (!response.success) {
      toast.error(response.message || 'Error al eliminar asiento')
    }
  }, [eliminarMutation])

  const seleccionarAsiento = useCallback((asiento: AsientoContableConPropiedades | null) => {
    setAsientoSeleccionado(asiento)
  }, [])

  const cambiarPagina = useCallback((page: number) => {
    setFiltros(prev => ({ ...prev, page }))
  }, [])

  const actualizarFiltros = useCallback((nuevosFiltros: Partial<FiltrosAsientosContables>) => {
    setFiltros(prev => ({ ...prev, ...nuevosFiltros, page: 1 }))
  }, [])

  const refrescarDatos = useCallback(async () => {
    invalidateAll()
  }, [invalidateAll])

  const loading = asientosQuery.isLoading ||
    crearMutation.isPending || actualizarMutation.isPending ||
    aprobarMutation.isPending || contabilizarMutation.isPending ||
    anularMutation.isPending || eliminarMutation.isPending

  return {
    asientos,
    asientoSeleccionado,
    loading,
    error: queryError,
    metricas,
    filtros,
    totalItems,
    currentPage,
    totalPages,

    // Acciones
    obtenerAsientos,
    crearAsiento,
    actualizarAsiento,
    aprobarAsiento,
    contabilizarAsiento,
    anularAsiento,
    eliminarAsiento,
    seleccionarAsiento,
    cambiarPagina,
    actualizarFiltros,
    refrescarDatos
  }
}

export default useAsientosContables
