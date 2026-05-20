/**
 * Hook específico para gestión de cuentas finales en TablaRubrosGastos
 * Migrado a TanStack Query
 */

import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { rubrosService } from '../services/rubrosService'
import { DisponibilidadService } from '../../disponibilidades/services/disponibilidadService'
import { TipoPresupuesto } from '../../shared/types/presupuestal.types'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import type { RubroPresupuestoGasto } from '../types/presupuesto.types'
import { logger } from '@/utils/logger'

export const cuentasFinalesGastosQueryKeys = {
  all: ['presupuestal', 'cuentas-finales-gastos'] as const,
  list: (vigencia: unknown) => [...cuentasFinalesGastosQueryKeys.all, 'list', vigencia] as const,
}

async function fetchCuentasFinalesConDisponibilidad(): Promise<RubroPresupuestoGasto[]> {
  const cuentasFinales = await rubrosService.obtenerCuentasFinales(TipoPresupuesto.GASTO)
  const rubrosConDisponibilidad: RubroPresupuestoGasto[] = []

  for (const rubro of cuentasFinales) {
    try {
      if (!rubro.id) continue

      const saldoDisponibilidadReal = await DisponibilidadService.consultarSaldoDisponibleReal(parseInt(rubro.id))

      const cdpsElaborados = saldoDisponibilidadReal.cdps_activos.elaborados.detalle || []
      const cdpsExpedidos = saldoDisponibilidadReal.cdps_activos.expedidos.detalle || []
      const saldoDisponible = saldoDisponibilidadReal.saldo_disponible.valor || 0
      const valorComprometido = saldoDisponibilidadReal.cdps_activos.expedidos.valor_total || 0
      const valorCdpsElaborados = saldoDisponibilidadReal.cdps_activos.elaborados.valor_total || 0
      const valorCdpsExpedidos = cdpsExpedidos.reduce((sum: number, cdp: { valor?: number }) =>
        sum + (cdp.valor || 0), 0)

      rubrosConDisponibilidad.push({
        id: rubro.id,
        codigo_completo: rubro.codigo_completo || '',
        nombre_cuenta: rubro.nombre_cuenta || '',
        tipo: rubro.tipo || 'C',
        nivel: rubro.nivel || 1,
        presupuesto_inicial: rubro.presupuesto_inicial || 0,
        presupuesto_actual: rubro.presupuesto_actual || 0,
        ejecutado: rubro.ejecutado || 0,
        disponible: saldoDisponible,
        valor_comprometido: valorComprometido,
        valor_cdps_elaborados: valorCdpsElaborados,
        valor_cdps_expedidos: valorCdpsExpedidos,
        valor_cdps_anulados: 0,
        total_cdps_activos: valorCdpsElaborados + valorCdpsExpedidos,
        cdps_elaborados: cdpsElaborados,
        cdps_expedidos: cdpsExpedidos,
        cdps_proximos_vencer: [],
        activo: rubro.activo || true
      })
    } catch (error) {
      logger.error('Error al obtener disponibilidad para rubro:', rubro.id, error)
      rubrosConDisponibilidad.push({
        id: rubro.id,
        codigo_completo: rubro.codigo_completo || '',
        nombre_cuenta: rubro.nombre_cuenta || '',
        tipo: rubro.tipo || 'C',
        nivel: rubro.nivel || 1,
        presupuesto_inicial: rubro.presupuesto_inicial || 0,
        presupuesto_actual: rubro.presupuesto_actual || 0,
        ejecutado: 0,
        disponible: 0,
        valor_comprometido: 0,
        valor_cdps_elaborados: 0,
        valor_cdps_expedidos: 0,
        valor_cdps_anulados: 0,
        total_cdps_activos: 0,
        cdps_elaborados: [],
        cdps_expedidos: [],
        cdps_proximos_vencer: [],
        activo: rubro.activo || true,
        error: 'Error al cargar disponibilidad'
      })
    }
  }

  return rubrosConDisponibilidad
}

export const useCuentasFinalesGastos = () => {
  const { vigenciaActual } = useVigenciaContext()
  const queryClient = useQueryClient()
  const [filtroTexto, setFiltroTexto] = useState('')

  const query = useQuery({
    queryKey: cuentasFinalesGastosQueryKeys.list(vigenciaActual),
    queryFn: fetchCuentasFinalesConDisponibilidad,
    enabled: !!vigenciaActual,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  return {
    rubros: query.data ?? [],
    loading: query.isLoading,
    error: query.error ? (query.error instanceof Error ? query.error.message : 'Error al cargar datos de cuentas finales') : null,
    filtroTexto,
    setFiltroTexto,
    recargarDatos: () => { queryClient.invalidateQueries({ queryKey: cuentasFinalesGastosQueryKeys.all }) }
  }
}
