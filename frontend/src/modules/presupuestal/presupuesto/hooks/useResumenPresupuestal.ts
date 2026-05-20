/**
 * Hook reutilizable para manejar resumen presupuestal (vista CreacionPresupuestos)
 * Migrado a TanStack Query
 */

import { useQuery, useQueryClient } from '@tanstack/react-query'
import { rubrosService } from '../services/rubrosService'
import { TipoPresupuesto } from '../../shared/types/presupuestal.types'
import { logger } from '@/utils/logger'

export interface ResumenPresupuestal {
  totalIngresos: number
  totalGastos: number
  totalGastosDisponible: number
  cantidadRubrosIngresos: number
  cantidadRubrosGastos: number
  equilibrado: boolean
}

export const resumenPresupuestoQueryKeys = {
  all: ['presupuestal', 'resumen-presupuesto'] as const,
  detail: (vigencia: number | null) => [...resumenPresupuestoQueryKeys.all, vigencia] as const,
}

export const useResumenPresupuestal = (vigenciaActual: number | null) => {
  const queryClient = useQueryClient()

  const query = useQuery({
    queryKey: resumenPresupuestoQueryKeys.detail(vigenciaActual),
    queryFn: async (): Promise<ResumenPresupuestal> => {
      if (!vigenciaActual) throw new Error('Vigencia requerida')

      const [rubrosIngresos, rubrosGastos] = await Promise.all([
        rubrosService.obtenerRubros(TipoPresupuesto.INGRESO, vigenciaActual),
        rubrosService.obtenerRubros(TipoPresupuesto.GASTO, vigenciaActual)
      ])

      const totalIngresos = rubrosIngresos
        .filter(rubro => rubro.tipo === 'C')
        .reduce((sum, rubro) => sum + (Number(rubro.presupuesto_inicial) || 0), 0)
      const totalGastos = rubrosGastos
        .filter(rubro => rubro.tipo === 'C')
        .reduce((sum, rubro) => sum + (Number(rubro.presupuesto_inicial) || 0), 0)
      const cantidadRubrosIngresos = rubrosIngresos.filter(r => r.tipo === 'C').length
      const cantidadRubrosGastos = rubrosGastos.filter(r => r.tipo === 'C').length

      let totalGastosDisponible = totalGastos
      try {
        const resumenData = await rubrosService.obtenerResumenPresupuestal(vigenciaActual || 2025)
        if (Math.abs(totalGastos - resumenData.gastos.total) < 1) {
          totalGastosDisponible = resumenData.gastos.disponible || totalGastos
        }
      } catch {
        logger.warn('No se pudo validar con endpoint resumen')
      }

      return {
        totalIngresos,
        totalGastos,
        totalGastosDisponible,
        cantidadRubrosIngresos,
        cantidadRubrosGastos,
        equilibrado: totalIngresos === totalGastos
      }
    },
    enabled: !!vigenciaActual,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  return {
    resumen: query.data ?? {
      totalIngresos: 0,
      totalGastos: 0,
      totalGastosDisponible: 0,
      cantidadRubrosIngresos: 0,
      cantidadRubrosGastos: 0,
      equilibrado: true
    },
    cargandoResumen: query.isLoading,
    error: query.error ? (query.error instanceof Error ? query.error.message : 'Error al cargar resumen') : null,
    cargarResumen: () => { queryClient.invalidateQueries({ queryKey: resumenPresupuestoQueryKeys.detail(vigenciaActual) }) }
  }
}
