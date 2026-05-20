/**
 * Hook para manejo de estado y lógica de aprobaciones presupuestales
 * Migrado a TanStack Query
 */

import { useCallback } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import type {
  AprobacionPresupuestal,
  FormularioAprobacion,
  EstadoAprobacionResponse,
  EstadisticasAprobacion,
  TipoPresupuesto
} from '../../shared/types/aprobaciones.types'
import { AprobacionesPresupuestalesService } from '../services/aprobacionesService'

// Schema de validación
const aprobacionSchema = z.object({
  empresa_id: z.number().positive(),
  vigencia: z.number().min(2020).max(2030),
  tipo_presupuesto: z.enum(['INGRESO', 'GASTO']),
  usuario: z.string().optional(),
  observaciones: z.string().optional()
})

export const aprobacionesQueryKeys = {
  all: ['presupuestal', 'aprobaciones'] as const,
  list: () => [...aprobacionesQueryKeys.all, 'list'] as const,
  estadisticas: (vigencia: number | null) => [...aprobacionesQueryKeys.all, 'estadisticas', vigencia] as const,
  estados: (vigencia: number | null) => [...aprobacionesQueryKeys.all, 'estados', vigencia] as const,
  permisos: (vigencia: number | null) => [...aprobacionesQueryKeys.all, 'permisos', vigencia] as const,
}

export const useAprobaciones = (vigenciaActual: number | null) => {
  const queryClient = useQueryClient()

  const form = useForm<FormularioAprobacion>({
    resolver: zodResolver(aprobacionSchema),
    defaultValues: {
      empresa_id: 0,
      vigencia: vigenciaActual || 0,
      tipo_presupuesto: 'GASTO' as TipoPresupuesto,
      usuario: '',
      observaciones: ''
    }
  })

  // Query: aprobaciones
  const aprobacionesQuery = useQuery({
    queryKey: aprobacionesQueryKeys.list(),
    queryFn: async () => {
      const response = await AprobacionesPresupuestalesService.obtenerAprobaciones()
      return response.results as AprobacionPresupuestal[]
    },
    enabled: !!vigenciaActual,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  // Query: estadísticas
  const estadisticasQuery = useQuery({
    queryKey: aprobacionesQueryKeys.estadisticas(vigenciaActual),
    queryFn: () => AprobacionesPresupuestalesService.obtenerEstadisticas(vigenciaActual || undefined),
    enabled: !!vigenciaActual,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  // Query: estados actuales
  const estadosQuery = useQuery({
    queryKey: aprobacionesQueryKeys.estados(vigenciaActual),
    queryFn: async (): Promise<Record<string, EstadoAprobacionResponse>> => {
      if (!vigenciaActual) return {}
      try {
        const response = await AprobacionesPresupuestalesService.consultarEstado(vigenciaActual)

        const estadoIngresos: EstadoAprobacionResponse = {
          tipo_presupuesto: 'INGRESO' as TipoPresupuesto,
          vigencia_fiscal: vigenciaActual,
          aprobado: response.INGRESO?.aprobado || false,
          fecha_aprobacion: response.INGRESO?.fecha_aprobacion,
          aprobado_por: response.INGRESO?.aprobado_por,
          observaciones: response.INGRESO?.observaciones,
          fue_aprobado_alguna_vez: response.INGRESO?.fue_aprobado_alguna_vez || false
        }

        const estadoGastos: EstadoAprobacionResponse = {
          tipo_presupuesto: 'GASTO' as TipoPresupuesto,
          vigencia_fiscal: vigenciaActual,
          aprobado: response.GASTO?.aprobado || false,
          fecha_aprobacion: response.GASTO?.fecha_aprobacion,
          aprobado_por: response.GASTO?.aprobado_por,
          observaciones: response.GASTO?.observaciones,
          fue_aprobado_alguna_vez: response.GASTO?.fue_aprobado_alguna_vez || false
        }

        return {
          [`INGRESO_${vigenciaActual}`]: estadoIngresos,
          [`GASTO_${vigenciaActual}`]: estadoGastos
        }
      } catch {
        const estadoDefault = {
          vigencia_fiscal: vigenciaActual,
          aprobado: false,
          fue_aprobado_alguna_vez: false
        }
        return {
          [`INGRESO_${vigenciaActual}`]: { ...estadoDefault, tipo_presupuesto: 'INGRESO' as TipoPresupuesto },
          [`GASTO_${vigenciaActual}`]: { ...estadoDefault, tipo_presupuesto: 'GASTO' as TipoPresupuesto }
        }
      }
    },
    enabled: !!vigenciaActual,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  // Query: permisos
  const permisosQuery = useQuery({
    queryKey: aprobacionesQueryKeys.permisos(vigenciaActual),
    queryFn: async () => {
      try {
        return await AprobacionesPresupuestalesService.verificarPermisos()
      } catch {
        return { puede_aprobar: true, puede_desaprobar: true, limitaciones: [] as string[] }
      }
    },
    enabled: !!vigenciaActual,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  const invalidateAll = useCallback(() => {
    queryClient.invalidateQueries({ queryKey: aprobacionesQueryKeys.all })
  }, [queryClient])

  // Mutation: aprobar
  const aprobarMutation = useMutation({
    mutationFn: (data: FormularioAprobacion) => AprobacionesPresupuestalesService.aprobarPresupuesto(data),
    onSuccess: () => { invalidateAll() },
  })

  // Mutation: desaprobar
  const desaprobarMutation = useMutation({
    mutationFn: ({ empresaId, tipo, vigencia, observaciones }: {
      empresaId: number; tipo: TipoPresupuesto; vigencia: number; observaciones?: string
    }) => AprobacionesPresupuestalesService.desaprobarPresupuesto(empresaId, tipo, vigencia, observaciones),
    onSuccess: () => { invalidateAll() },
  })

  // Aprobar presupuesto
  const aprobarPresupuesto = async (data: FormularioAprobacion): Promise<boolean> => {
    await aprobarMutation.mutateAsync(data)
    return true
  }

  // Desaprobar presupuesto
  const desaprobarPresupuesto = async (
    empresaId: number,
    tipo: TipoPresupuesto,
    vigencia: number,
    observaciones?: string
  ): Promise<boolean> => {
    await desaprobarMutation.mutateAsync({ empresaId, tipo, vigencia, observaciones })
    return true
  }

  // Validar si una operación está permitida
  const validarOperacion = async (
    tipo: TipoPresupuesto,
    vigencia: number
  ): Promise<{ permitida: boolean; motivo?: string }> => {
    try {
      const validacion = await AprobacionesPresupuestalesService.validarOperacion(tipo, vigencia)
      return { permitida: validacion.permitida, motivo: validacion.motivo }
    } catch {
      return { permitida: false, motivo: 'Error de conexion' }
    }
  }

  const estadosActuales = estadosQuery.data ?? {}

  // Helpers
  const obtenerEstadoTipo = (tipo: TipoPresupuesto, vigencia: number): EstadoAprobacionResponse | null => {
    return estadosActuales[`${tipo}_${vigencia}`] || null
  }

  const estaAprobado = (tipo: TipoPresupuesto, vigencia: number): boolean => {
    const estado = obtenerEstadoTipo(tipo, vigencia)
    return estado?.aprobado || false
  }

  const fueAprobadoAlgunaVez = (tipo: TipoPresupuesto, vigencia: number): boolean => {
    const estado = obtenerEstadoTipo(tipo, vigencia)
    return Boolean((estado as { fue_aprobado_alguna_vez?: boolean } | null | undefined)?.fue_aprobado_alguna_vez)
  }

  const estaModoPostAprobacion = (tipo: TipoPresupuesto, vigencia: number): boolean => {
    const estado = obtenerEstadoTipo(tipo, vigencia)
    const aprobado = estado?.aprobado || false
    const fueAprobado = Boolean((estado as { fue_aprobado_alguna_vez?: boolean } | null | undefined)?.fue_aprobado_alguna_vez)
    return !aprobado && fueAprobado
  }

  return {
    // Estado
    cargando: aprobacionesQuery.isLoading || estadosQuery.isLoading || aprobarMutation.isPending || desaprobarMutation.isPending,
    aprobaciones: aprobacionesQuery.data ?? [],
    estadisticas: estadisticasQuery.data as EstadisticasAprobacion | null ?? null,
    estadosActuales,
    permisos: permisosQuery.data ?? null,

    // Form
    form,

    // Acciones
    cargarAprobaciones: () => { queryClient.invalidateQueries({ queryKey: aprobacionesQueryKeys.list() }) },
    cargarEstadosActuales: () => { queryClient.invalidateQueries({ queryKey: aprobacionesQueryKeys.estados(vigenciaActual) }) },
    aprobarPresupuesto,
    desaprobarPresupuesto,
    validarOperacion,

    // Helpers
    obtenerEstadoTipo,
    estaAprobado,
    fueAprobadoAlgunaVez,
    estaModoPostAprobacion
  }
}
