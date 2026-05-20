/**
 * Hook personalizado para manejar el resumen presupuestal
 * Migrado a TanStack Query
 */

import { useQuery, useQueryClient } from '@tanstack/react-query'
import { rubrosService } from '../presupuesto/services/rubrosService'
import { toast } from 'sonner'

interface ResumenPresupuestalData {
  empresa: {
    id: string
    nombre: string
    tipo: string
  }
  ingresos: {
    total: number
    actual: number
    ejecutado: number
    disponible: number
    cantidad: number
  }
  gastos: {
    total: number
    actual: number
    ejecutado: number
    disponible: number
    cantidad: number
  }
  balance: {
    inicial: number
    actual: number
    disponible: number
  }
  equilibrio: {
    total_ingresos: number
    total_gastos: number
    diferencia: number
    estado_equilibrio: 'equilibrado' | 'superavit' | 'deficit'
    porcentaje_diferencia: number
  }
}

export const resumenPresupuestalQueryKeys = {
  all: ['presupuestal', 'resumen'] as const,
  detail: (vigencia: number) => [...resumenPresupuestalQueryKeys.all, vigencia] as const,
}

export function useResumenPresupuestal(vigencia?: number) {
  const queryClient = useQueryClient()
  const v = vigencia || 2025

  const query = useQuery({
    queryKey: resumenPresupuestalQueryKeys.detail(v),
    queryFn: () => rubrosService.obtenerResumenPresupuestal(v),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  // Show toast on error
  if (query.error && !query.isFetching) {
    const mensaje = query.error instanceof Error ? query.error.message : 'Error al cargar resumen presupuestal'
    toast.error(mensaje, { id: 'resumen-presupuestal-error' })
  }

  return {
    datos: (query.data as ResumenPresupuestalData | undefined) ?? null,
    cargando: query.isLoading,
    error: query.error ? (query.error instanceof Error ? query.error.message : 'Error al cargar resumen presupuestal') : null,
    actualizar: () => { queryClient.invalidateQueries({ queryKey: resumenPresupuestalQueryKeys.detail(v) }) },
    // Funciones de utilidad
    formatearValor: (valor: number): string => {
      return new Intl.NumberFormat('es-CO', {
        style: 'currency',
        currency: 'COP',
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      }).format(valor)
    },
    calcularEquilibrio: (datos: ResumenPresupuestalData) => {
      const { equilibrio } = datos

      return {
        diferencia: Math.abs(equilibrio.diferencia),
        porcentaje: equilibrio.porcentaje_diferencia,
        estado: equilibrio.estado_equilibrio,
        mensaje: equilibrio.estado_equilibrio === 'equilibrado'
          ? 'Presupuesto equilibrado'
          : equilibrio.estado_equilibrio === 'superavit'
          ? `Superavit: Ingresos superan gastos`
          : `Deficit: Gastos superan ingresos`
      }
    }
  }
}
