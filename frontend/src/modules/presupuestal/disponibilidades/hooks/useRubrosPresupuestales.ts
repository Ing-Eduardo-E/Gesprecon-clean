/**
 * Hook para gestión de rubros presupuestales
 * ✅ MEJORADO: Soporta rubros de GASTO e INGRESO
 * Conecta con la API real de rubros presupuestales
 */

import { useState, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { RubrosPresupuestalesService } from '../services/rubrosPresupuestalesService'
import type { RubroPresupuestal } from '../types/cdp.types'
import { logger } from '@/utils/logger'

export const useRubrosPresupuestales = (params?: {
  search?: string
  enabled?: boolean
  tipoPresupuesto?: 'INGRESO' | 'GASTO' // ✅ NUEVO
}) => {
  return useQuery({
    queryKey: ['rubros-presupuestales', params?.tipoPresupuesto || 'GASTO', params?.search],
    queryFn: () => RubrosPresupuestalesService.obtenerRubrosGastos({
      search: params?.search,
      page_size: 50,
      tipo_presupuesto: params?.tipoPresupuesto || 'GASTO' // ✅ NUEVO
    }),
    enabled: params?.enabled !== false,
    staleTime: 5 * 60 * 1000, // 5 minutos
    refetchOnWindowFocus: false
  })
}

export const useRubroPresupuestalById = (id?: number) => {
  return useQuery({
    queryKey: ['rubro-presupuestal', id],
    queryFn: () => id ? RubrosPresupuestalesService.obtenerRubroById(id) : null,
    enabled: !!id,
    staleTime: 10 * 60 * 1000, // 10 minutos
    refetchOnWindowFocus: false
  })
}

export const useRubrosConSaldo = (saldoMinimo: number = 0) => {
  return useQuery({
    queryKey: ['rubros-con-saldo', saldoMinimo],
    queryFn: () => RubrosPresupuestalesService.obtenerRubrosConSaldo(saldoMinimo),
    staleTime: 2 * 60 * 1000, // 2 minutos (más frecuente por saldos cambiantes)
    refetchOnWindowFocus: false
  })
}

/**
 * Hook para búsqueda de rubros con debounce
 * ✅ MEJORADO: Soporta rubros de GASTO e INGRESO
 * Optimizado para autocompletado en tiempo real
 */
export const useBuscarRubros = (tipoPresupuesto: 'INGRESO' | 'GASTO' = 'GASTO') => {
  const [query, setQuery] = useState('')
  const [debouncedQuery, setDebouncedQuery] = useState('')
  const [rubros, setRubros] = useState<RubroPresupuestal[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Debounce de la búsqueda
  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedQuery(query)
    }, 300)

    return () => clearTimeout(timer)
  }, [query])

  // Ejecutar búsqueda cuando cambia el query debounced
  useEffect(() => {
    const buscarRubros = async () => {
      if (!debouncedQuery.trim()) {
        setRubros([])
        setError(null)
        return
      }

      if (debouncedQuery.trim().length < 2) {
        return
      }

      setLoading(true)
      setError(null)

      try {
        const resultados = await RubrosPresupuestalesService.buscarRubrosGastos(
          debouncedQuery,
          tipoPresupuesto // ✅ NUEVO: Pasar tipo
        )
        setRubros(resultados)
      } catch (err) {
        setError('Error al buscar rubros presupuestales')
        setRubros([])
        logger.error('Error en búsqueda de rubros:', err)
      } finally {
        setLoading(false)
      }
    }

    buscarRubros()
  }, [debouncedQuery, tipoPresupuesto]) // ✅ NUEVO: Agregar tipoPresupuesto como dependencia

  return {
    query,
    setQuery,
    rubros,
    loading,
    error,
    clearResults: () => {
      setQuery('')
      setRubros([])
      setError(null)
    }
  }
}

/**
 * Hook para cargar TODAS las rubros iniciales tipo C
 * ✅ MEJORADO: Soporta rubros de GASTO e INGRESO
 * ✅ Incluye cuentas con y sin disponibilidad presupuestal
 * Útil para mostrar la estructura presupuestal completa en selectores
 */
export const useRubrosIniciales = (tipoPresupuesto: 'INGRESO' | 'GASTO' = 'GASTO') => {
  return useQuery({
    queryKey: ['rubros-todas-cuentas-tipo-c', tipoPresupuesto], // ✅ NUEVO: Incluir tipo en key
    queryFn: () => RubrosPresupuestalesService.obtenerTodasLasCuentasC(tipoPresupuesto), // ✅ NUEVO: Pasar tipo
    staleTime: 10 * 60 * 1000, // 10 minutos
    refetchOnWindowFocus: false
  })
}
